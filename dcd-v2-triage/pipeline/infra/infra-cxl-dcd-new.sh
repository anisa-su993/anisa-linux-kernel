#!/bin/bash
# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024 Intel Corporation. All rights reserved.

. "$(dirname "$0")/common"

rc=77
set -ex

trap 'err $LINENO' ERR

check_prereq "jq"

rc=1

dev_path="/sys/bus/platform/devices"
cxl_path="/sys/bus/cxl/devices"

# test extent tags (UUIDs).  pre_ext_tag matches the second pre-injected
# extent tag in the kernel mock (tools/testing/cxl/test/mem.c).
pre_ext_tag="deadbeef-cafe-baad-f00d-fedcba987654"
test_tag_a="11111111-1111-1111-1111-111111111111"
test_tag_b="22222222-2222-2222-2222-222222222222"
unknown_tag="33333333-3333-3333-3333-333333333333"

#
# The test devices have 2G of non DC capacity.  A single DC reagion of 1G is
# added beyond that.
#
# The testing centers around 3 extents.  Two are "pre-existing" on test load
# called pre-ext and pre2-ext.  The other is created within this script alone
# called base.

#
# | 2G non- |      DC region (1G)                                   |
# |  DC cap |                                                       |
# |  ...    |-------------------------------------------------------|
# |         |--------|       |----------|      |----------|         |
# |         | (base) |       |(pre-ext) |      |(pre2-ext)|         |

dra_size=""

base_dpa=0x80000000

# base extent at dpa 2G - 64M long
base_ext_offset=0x0
base_ext_dpa=$(($base_dpa + $base_ext_offset))
base_ext_length=0x4000000

# pre existing extent base + 128M, 64M length
# 0x00000088000000-0x0000008bffffff
pre_ext_offset=0x8000000
pre_ext_dpa=$(($base_dpa + $pre_ext_offset))
pre_ext_length=0x4000000

# pre2 existing extent base + 256M, 64M length
# 0x00000090000000-0x00000093ffffff
pre2_ext_offset=0x10000000
pre2_ext_dpa=$(($base_dpa + $pre2_ext_offset))
pre2_ext_length=0x4000000

mem=""
bus=""
device=""
decoder=""

# ========================================================================
# Support functions
# ========================================================================

create_dcd_region()
{
	local mem="$1"
	local decoder="$2"
	local reg_size_string=""
	local region
	if [ "$3" != "" ]; then
		reg_size_string="-s $3"
	fi

	# create region
	region=$($CXL create-region -t dynamic_ram -d "$decoder" -m "$mem" ${reg_size_string} | jq -r ".region")

	if [[ ! $region ]]; then
		echo "create-region failed for $decoder / $mem"
		err "$LINENO"
	fi

	echo ${region}
}

check_region()
{
	local search=$1
	local region_size=$2
	local result

	result=$($CXL list -r "$search" | jq -r ".[].region")
	if [ "$result" != "$search" ]; then
		echo "check region failed to find $search"
		err "$LINENO"
	fi

	result=$($CXL list -r "$search" | jq -r ".[].size")
	if [ "$result" != "$region_size" ]; then
		echo "check region failed invalid size $result != $region_size"
		err "$LINENO"
	fi
}

check_not_region()
{
	local search=$1
	local result

	result=$($CXL list -r "$search" | jq -r ".[].region")
	if [ "$result" == "$search" ]; then
		echo "check not region failed; $search found"
		err "$LINENO"
	fi
}

destroy_region()
{
	local region=$1
	$CXL disable-region $region
	$CXL destroy-region $region
}

inject_extent()
{
	local device="$1"
	local dpa="$2"
	local length="$3"
	local tag="$4"
	local seq="$6"
	local more="0"
	local cmd

	if [ "$5" != "" ]; then
		more="1"
	fi

	cmd="${dpa}:${length}:${tag}:${more}"
	if [ -n "$seq" ]; then
		cmd="${cmd}:${seq}"
	fi
	echo ${cmd} > "${dev_path}/${device}/dc_inject_extent"
}

# Shared-extent inject targets a *shareable* DC partition.  The mock
# stamps the sentinel serial onto a single cxl_mem instance, and the
# script routes shared-extent tests to that memdev via $shareable_device.
inject_shared_extent()
{
	local device="$1"
	local dpa="$2"
	local length="$3"
	local tag="$4"
	local seq="$6"
	local more="0"
	local cmd

	if [ "$5" != "" ]; then
		more="1"
	fi

	cmd="${dpa}:${length}:${tag}:${more}"
	if [ -n "$seq" ]; then
		cmd="${cmd}:${seq}"
	fi
	echo ${cmd} > "${dev_path}/${device}/dc_inject_shared_extent"
}

# remove_extent <device> <dpa> <length> <tag> [more] [seq]
#
# A tag group is released as a whole, so releasing a multi-extent group
# takes a More-chain: every record but the last with "more" set.  On the
# shareable memdev the release record must also carry the extent's seq.
remove_extent()
{
	local device="$1"
	local dpa="$2"
	local length="$3"
	local tag="$4"
	local more="0"
	local cmd

	if [ "$5" != "" ]; then
		more="1"
	fi
	cmd="${dpa}:${length}:${tag}:${more}"
	if [ "$6" != "" ]; then
		cmd="${cmd}:$6"
	fi

	echo ${cmd} > "${dev_path}/${device}/dc_del_extent"
}

create_dax_dev()
{
	local reg="$1"
	local dax_dev

	dax_dev=$($DAXCTL create-device -r $reg | jq -er '.[].chardev')

	echo ${dax_dev}
}

create_dax_dev_with_uuid()
{
	local reg="$1"
	local uuid="$2"
	local dax_dev

	dax_dev=$($DAXCTL create-device -r $reg --uuid "$uuid" \
			| jq -er '.[].chardev')

	echo ${dax_dev}
}

fail_create_dax_dev_with_uuid()
{
	local reg="$1"
	local uuid="$2"
	local create_rc

	set +e
	$DAXCTL create-device -r $reg --uuid "$uuid"
	create_rc=$?
	set -e
	if [ $create_rc -eq 0 ]; then
		echo "FAIL create-device with uuid $uuid unexpectedly succeeded"
		err "$LINENO"
	fi
}

fail_create_dax_dev()
{
	local reg="$1"
	local result

	set +e
	result=$($DAXCTL create-device -r $reg)
	set -e
	if [ "$result" == "0" ]; then
		echo "FAIL device created"
		err "$LINENO"
	fi
}

# Try to resize a DC dax device via reconfigure -s; must fail because
# the kernel rejects any non-zero size_store on a dynamic dax region with
# -EOPNOTSUPP (drivers/dax/bus.c:dev_dax_resize).  The only valid resize is
# to size 0, which is the path `daxctl destroy-device` takes.
fail_resize_dax_dev()
{
	local dev="$1"
	local new_size="$2"
	local resize_rc

	$DAXCTL disable-device $dev
	set +e
	$DAXCTL reconfigure-device $dev -s $new_size
	resize_rc=$?
	set -e
	# Re-enable regardless so subsequent checks/cleanup work.
	$DAXCTL enable-device $dev
	if [ $resize_rc -eq 0 ]; then
		echo "FAIL resize of $dev to $new_size unexpectedly succeeded"
		err "$LINENO"
	fi
}

# Read /sys/bus/dax/devices/<dax>/uuid and compare to $expected.  "0" is
# shorthand for the null UUID, which the kernel emits (as the full
# 00000000-0000-0000-0000-000000000000 form) when the resource is empty,
# untagged, or non-DCD.
check_dax_uuid()
{
	local dax_dev="$1"
	local expected="$2"
	local uuid_path got want
	local null_uuid="00000000-0000-0000-0000-000000000000"

	uuid_path="/sys/bus/dax/devices/${dax_dev}/uuid"
	if [ ! -e "$uuid_path" ]; then
		echo "FAIL no uuid attribute at $uuid_path"
		err "$LINENO"
	fi
	if [ "$expected" = "0" ]; then
		expected="$null_uuid"
	fi
	got=$(cat "$uuid_path" | tr -d '[:space:]')
	want=$(echo "$expected" | tr -d '[:space:]')
	if [ "$got" != "$want" ]; then
		echo "FAIL uuid show on $dax_dev: got '$got' want '$want'"
		err "$LINENO"
	fi
}

destroy_dax_dev()
{
	local dev="$1"

	$DAXCTL disable-device $dev
	$DAXCTL destroy-device $dev
}

check_dax_dev()
{
	local search="$1"
	local size=$(($2))
	local result

	result=$($DAXCTL list -d $search | jq -er '.[].chardev')
	if [ "$result" != "$search" ]; then
		echo "check dax device failed to find $search"
		err "$LINENO"
	fi
	result=$($DAXCTL list -d $search | jq -er '.[].size')
	if [ "$result" -ne "$size" ]; then
		echo "check dax device failed incorrect size $result; exp $size"
		err "$LINENO"
	fi
}

# check that the dax device is not there.
check_not_dax_dev()
{
	local reg="$1"
	local search="$2"
	local result
	result=$($DAXCTL list -r $reg -D | jq -r '.[].chardev')
	if [ "$result" == "$search" ]; then
		echo "FAIL found $search"
		err "$LINENO"
	fi
}

# wait for dax_cxl to bind the region's dax_region device
wait_dax_region_probe()
{
	local drv="/sys/bus/cxl/devices/dax_region${1#region}/driver"
	local i

	for i in $(seq 100); do
		[ -e "$drv" ] && return 0
		sleep 0.1
	done
	echo "FAIL dax_region${1#region} did not probe"
	err "$LINENO"
}

check_extent()
{
	local region=$1
	local offset=$(($2))
	local length=$(($3))
	local result

	result=$($CXL list -r "$region" -N | jq -r ".[].extents[] | select(.offset == ${offset}) | .length")
	if [[ $result != $length ]]; then
		echo "FAIL region $1 could not find extent @ $offset ($length)"
		err "$LINENO"
	fi
}

force_remove_extent()
{
	local device="$1"
	local dpa="$2"
	local length="$3"
	local tag="$4"

	echo "${dpa}:${length}:${tag}" > "${dev_path}/${device}/dc_force_del_extent"
}

check_extent_cnt()
{
	local region=$1
	local count=$(($2))
	local result

	result=$($CXL list -r $region -N | jq -r '.[].extents[].offset' | wc -l)
	if [[ $result != $count ]]; then
		echo "FAIL region $1: found wrong number of extents $result; expect $count"
		err "$LINENO"
	fi
}


# dmesg_count <pattern>: occurrences of <pattern> in the kernel log, taken
# before an action so check_dmesg_logged can tell that the action logged it.
dmesg_count()
{
	dmesg | grep -c -- "$1" || true
}

# check_dmesg_logged <pattern> <count before the action>
check_dmesg_logged()
{
	local pattern="$1"
	local before=$2
	local now

	now=$(dmesg_count "$pattern")
	if [ "$now" -le "$before" ]; then
		echo "FAIL kernel did not log '$pattern'"
		err "$LINENO"
	fi
}


# ========================================================================
# Tests
# ========================================================================

# testing pre existing extents must be called first as the extents were created
# by cxl-test being loaded.  The mock fixture is one untagged extent at
# pre_ext_dpa and one tagged (pre_ext_tag) extent at pre2_ext_dpa, so the
# untagged extent is claimed via --uuid "0" and the tagged one via its UUID.
test_pre_existing_extents()
{
	echo ""
	echo "Test: pre-existing extents (untagged + tagged)"
	echo ""
	region=$(create_dcd_region ${mem} ${decoder})

	# | 2G non- |      DC region                                        |
	# |  DC cap |                                                       |
	# |  ...    |-------------------------------------------------------|
	# |         |                   |----------|         |----------|   |
	# |         |                   |(pre-ext) |         |(pre2-ext)|   |
	# |         |                   | untagged |         | tagged   |   |
	check_region ${region} ${dra_size}
	check_extent ${region} ${pre_ext_offset} ${pre_ext_length}
	check_extent ${region} ${pre2_ext_offset} ${pre2_ext_length}

	# Untagged claim picks up the untagged pre-extent only
	dax_dev_u=$(create_dax_dev_with_uuid ${region} "0")
	check_dax_dev ${dax_dev_u} $pre_ext_length

	# Tagged claim picks up the tagged pre2-extent
	dax_dev_t=$(create_dax_dev_with_uuid ${region} "$pre_ext_tag")
	check_dax_dev ${dax_dev_t} $pre2_ext_length

	destroy_dax_dev ${dax_dev_u}
	destroy_dax_dev ${dax_dev_t}

	# Release events must carry the tag identity so cxl_rm_extent's
	# uuid_equal lookup matches the right region_extent.
	remove_extent ${device} $pre_ext_dpa $pre_ext_length ""
	remove_extent ${device} $pre2_ext_dpa $pre2_ext_length "$pre_ext_tag"
	check_extent_cnt ${region} 0
	destroy_region ${region}
	check_not_region ${region}
}

test_remove_extent_under_dax_device()
{
	# Remove the pre-created test extent out from under dax device
	# stack should hold ref until dax device deleted
	echo ""
	echo "Test: Remove extent from under DAX dev"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}
	# | 2G non- |      DC region                                        |
	# |  DC cap |                                                       |
	# |  ...    |-------------------------------------------------------|
	# |         |                                                       |
	# |         |                                                       |

	
	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""
	# |         |                   |----------|                        |
	# |         |                   |(pre-ext) |                        |
	check_extent ${region} ${pre_ext_offset} ${pre_ext_length}

	# DC dax seed starts at size 0; --uuid "0" is the only sizing path.
	dax_dev=$(create_dax_dev_with_uuid ${region} "0")
	# |         |                   |----------|                        |
	# |         |                   |(pre-ext) |                        |
	# |         |                   | daxX.1   |                        |
	check_extent_cnt ${region} 1
	remove_extent ${device} $pre_ext_dpa $pre_ext_length ""
	# In-use extents are not released (dax-layer EBUSY defers release).
	check_dax_dev ${dax_dev} $pre_ext_length

	check_extent_cnt ${region} 1
	destroy_dax_dev ${dax_dev}
	# |         |                   |----------|                        |
	# |         |                   |(pre-ext) |                        |
	check_not_dax_dev ${region} ${dax_dev}

	check_extent_cnt ${region} 1
	# Re-issuing the release after the dax device dropped its hold
	# completes the deferred release.
	remove_extent ${device} $pre_ext_dpa $pre_ext_length ""
	# |         |                                                       |
	# |         |                                                       |
	check_extent_cnt ${region} 0
	destroy_region ${region}
	check_not_region ${region}
}

test_remove_extents_in_use()
{
	echo ""
	echo "Test: Remove extents under DC dax device"
	echo ""
	# The group is released as one More-chain.  The first record only
	# stages; the closing record validates the chain, but the dax device
	# pins the tag group so the release is deferred: count stays at 2.
	remove_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	check_extent_cnt ${region} 2
	remove_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 2
}

test_create_dax_dev_spanning_two_extents()
{
	echo ""
	echo "Test: Create dax device spanning 2 extents in a tagged group"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}
	# | 2G non- |      DC region                                        |
	# |  DC cap |                                                       |
	# |  ...    |-------------------------------------------------------|
	#
	# A single dax device spanning two extents is only possible when
	# both extents belong to the same tagged More-chain.  Cross-event
	# tagged adds are rejected by the cross-More uniqueness gate;
	# untagged adds become independent dax_resources and only one is
	# claimed per --uuid "0".  Drive both extents in one More-chain:
	inject_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a" 1
	check_extent_cnt ${region} 0   # held off until More=0 closes chain
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	check_extent ${region} ${pre_ext_offset} ${pre_ext_length}
	check_extent ${region} ${base_ext_offset} ${base_ext_length}
	# |         |--------|          |----------|                        |
	# |         | (base) |          |(pre-ext) |     tag_a              |

	check_extent_cnt ${region} 2
	dax_dev=$(create_dax_dev_with_uuid ${region} "$test_tag_a")
	# |         |--------|          |----------|                        |
	# |         | (base) |          |(pre-ext) |                        |
	# |         | daxX.1 |          | daxX.1   |                        |

	echo "Checking if dev dax is spanning DC extents"
	ext_sum_length="$(($base_ext_length + $pre_ext_length))"
	check_dax_dev ${dax_dev} $ext_sum_length

	test_remove_extents_in_use

	destroy_dax_dev ${dax_dev}
	check_not_dax_dev ${region} ${dax_dev}

	# In-use extents were not released.  Check they can be removed after
	# the dax device is removed.
	check_extent_cnt ${region} 2
	remove_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	remove_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 0
	destroy_region ${region}
	check_not_region ${region}
}

test_inject_tag_support()
{
	echo ""
	echo "Test: inject untagged + tagged extents, claim each via --uuid"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}

	# untagged extent
	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""
	check_extent ${region} ${pre_ext_offset} ${pre_ext_length}
	# tagged extent (different DPA so both can land)
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"

	# both extents should be accepted
	check_extent_cnt ${region} 2

	# claim the tagged extent into one dax device
	dax_dev_a=$(create_dax_dev_with_uuid ${region} "$test_tag_a")
	check_dax_dev ${dax_dev_a} $base_ext_length

	# claim the untagged extent into a second dax device via "0"
	dax_dev_0=$(create_dax_dev_with_uuid ${region} "0")
	check_dax_dev ${dax_dev_0} $pre_ext_length

	destroy_dax_dev ${dax_dev_a}
	destroy_dax_dev ${dax_dev_0}
	remove_extent ${device} $pre_ext_dpa $pre_ext_length ""
	remove_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	check_extent_cnt ${region} 0

	destroy_region ${region}
	check_not_region ${region}
}

test_untagged_extents_not_grouped()
{
	echo ""
	echo "Test: untagged extents in one More-chain are independent, not one group"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}

	# Two untagged extents delivered in a single More-chain.  A null tag
	# carries no allocation identity, so each is an independent extent and
	# must NOT be coalesced into one tag group.  (Regression guard:
	# extract_tag_group used to uuid_equal-match every untagged extent into
	# one group.)  Leave them unclaimed so a release is immediate, not
	# deferred by a dax-device hold.
	inject_extent ${device} $base_ext_dpa $base_ext_length "" 1
	check_extent_cnt ${region} 0   # held until More=0 closes the chain
	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""
	check_extent_cnt ${region} 2

	# Release ONLY the base extent.  With per-extent groups the pre extent
	# survives (count 1).  If the two were wrongly grouped, the release
	# would tear down the whole containing tag group atomically (count 0) --
	# this is the observable bit that distinguishes the fix.
	remove_extent ${device} $base_ext_dpa $base_ext_length ""
	check_extent_cnt ${region} 1

	# The surviving untagged extent is independently removable.
	remove_extent ${device} $pre_ext_dpa $pre_ext_length ""
	check_extent_cnt ${region} 0

	destroy_region ${region}
	check_not_region ${region}
}

test_uuid_no_match()
{
	echo ""
	echo "Test: daxctl create-device --uuid with no matching extent fails"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}

	# inject only one tagged extent; ask daxctl to claim a different uuid
	inject_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 1

	fail_create_dax_dev_with_uuid ${region} "$unknown_tag"

	# the extent should still be claimable via its real tag
	dax_dev=$(create_dax_dev_with_uuid ${region} "$test_tag_a")
	check_dax_dev ${dax_dev} $pre_ext_length
	destroy_dax_dev ${dax_dev}

	remove_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 0
	destroy_region ${region}
	check_not_region ${region}
}

test_uuid_aggregation()
{
	echo ""
	echo "Test: multiple extents in a single More-chain aggregate under one tag"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}

	# Both extents must arrive in the same More-chain to land in the
	# same tag group.  Re-using a tag across More-chains hits the
	# cross-More uniqueness gate and the second event would be dropped.
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	check_extent_cnt ${region} 0
	inject_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 2

	# a single --uuid claim should pick up both extents
	dax_dev=$(create_dax_dev_with_uuid ${region} "$test_tag_a")
	expected=$(($base_ext_length + $pre_ext_length))
	check_dax_dev ${dax_dev} $expected

	destroy_dax_dev ${dax_dev}
	remove_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	remove_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	destroy_region ${region}
	check_not_region ${region}
}


test_partial_extent_remove ()
{
	echo ""
	echo "Test: partial extent remove"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}

	# | 2G non- |      DC region                                        |
	# |  DC cap |                                                       |
	# |  ...    |-------------------------------------------------------|

	inject_extent ${device} $base_ext_dpa $base_ext_length ""
	# |  ...    |-------------------------------------------------------|
	# |         |--------|                                              |
	# |         | (base) |                                              |

	dax_dev=$(create_dax_dev_with_uuid ${region} "0")

	# |  ...    |-------------------------------------------------------|
	# |         |--------|                                              |
	# |         | (base) |                                              |
	# |         | daxX.1 |                                              |

	partial_ext_dpa="$(($base_ext_dpa + ($base_ext_length / 2)))"
	partial_ext_length="$(($base_ext_length / 2))"
	echo "Removing Partial : $partial_ext_dpa $partial_ext_length"

	# |         |    |---|                                              |
	#                  Partial

	remove_extent ${device} $partial_ext_dpa $partial_ext_length ""
	# In-use extents are not released.
	check_extent_cnt ${region} 1

	# |  ...    |-------------------------------------------------------|
	# |         |--------|                                              |
	# |         | (base) |                                              |
	# |         | daxX.1 |                                              |

	destroy_dax_dev ${dax_dev}
	check_not_dax_dev ${region} ${dax_dev}

	# |  ...    |-------------------------------------------------------|
	# |         |--------|                                              |
	# |         | (base) |                                              |

	# Partial release event re-targets the whole containing region_extent.
	check_extent_cnt ${region} 1
	remove_extent ${device} $partial_ext_dpa $partial_ext_length ""
	# |         |    |---|                                              |
	#                  Partial
	check_extent_cnt ${region} 0

	# |  ...    |-------------------------------------------------------|
	destroy_region ${region}
	check_not_region ${region}
}

test_multiple_extent_remove ()
{
	# Per-tag-group release: a release event whose DPA range straddles
	# multiple region_extents in the same tag group should target them
	# atomically.  Set up two extents in one tagged More-chain.
	echo ""
	echo "Test: per-group release event covering two extents"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}

	# | 2G non- |      DC region                                        |
	# |  DC cap |                                                       |
	# |  ...    |-------------------------------------------------------|

	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	inject_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	# |  ...    |-------------------------------------------------------|
	# |         |--------|          |-------------------|               |
	# |         | (base) |          | (pre)-existing    |   tag_a       |

	check_extent_cnt ${region} 2
	dax_dev=$(create_dax_dev_with_uuid ${region} "$test_tag_a")

	# |         | daxX.1 |          | daxX.1            |   tag_a       |

	# A release naming only one extent of a two-extent group is refused:
	# a release must name the whole group.  Nothing is torn down.
	echo "Issuing single-extent release at $base_ext_dpa"
	remove_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	check_extent_cnt ${region} 2

	# The whole group in one More-chain is accepted but deferred while
	# the dax device holds it (dax-layer EBUSY).
	remove_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	remove_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 2

	destroy_dax_dev ${dax_dev}
	check_not_dax_dev ${region} ${dax_dev}

	# |  ...    |-------------------------------------------------------|
	# |         |--------|          |-------------------|               |
	# |         | (base) |          | (pre)-existing    |               |

	# Now that the dax dev is gone, re-issue the release as a chain
	# naming the whole group.
	remove_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	remove_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 0

	destroy_region ${region}
	check_not_region ${region}
}

test_destroy_region_without_extent_removal ()
{
	echo ""
	echo "Test: Destroy region without extent removal"
	echo ""
	
	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}
	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""
	inject_extent ${device} $base_ext_dpa $base_ext_length ""
	check_extent_cnt ${region} 2
	destroy_region ${region}
	check_not_region ${region}
}

test_destroy_with_extent_and_dax ()
{
	echo ""
	echo "Test: Destroy region with extents and dax devices"
	echo ""
	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}
	check_extent_cnt ${region} 0
	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""
	
	# | 2G non- |      DC region                                        |
	# |  DC cap |                                                       |
	# |  ...    |-------------------------------------------------------|
	# |         |                   |----------|                        |
	# |         |                   |(pre-ext) |                        |

	check_extent_cnt ${region} 1
	dax_dev=$(create_dax_dev_with_uuid ${region} "0")
	# |         |                   |<dax_dev> |                        |
	check_dax_dev ${dax_dev} ${pre_ext_length}
	destroy_region ${region}
	check_not_region ${region}

	# | 2G non- |      DC region                                        |
	# |  DC cap |                                                       |
	# |  ...    |-------------------------------------------------------|
	# |         |                                                       |

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}
	check_extent_cnt ${region} 0
	destroy_region ${region}
	check_not_region ${region}
}

test_dax_device_ops ()
{
	echo ""
	echo "Test: Fail DC dax dev creation without space"
	echo ""
	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}
	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""

	# | 2G non- |      DC region                                        |
	# |  DC cap |                                                       |
	# |  ...    |-------------------------------------------------------|
	# |         |                   |-------------------|               |
	# |         |                   | (pre)-existing    |               |

	check_extent_cnt ${region} 1

	# |         |                   | daxX.1            |               |

	dax_dev=$(create_dax_dev_with_uuid ${region} "0")
	check_dax_dev ${dax_dev} $pre_ext_length
	# No more untagged dax_resource avail: untagged claim returns -ENOENT
	fail_create_dax_dev_with_uuid ${region} "0"
	# Plain create-device on DC dax: size grow is -EOPNOTSUPP
	fail_create_dax_dev ${region}

	# DC dax devices cannot be resized to a non-zero size.  The
	# kernel rejects any size_store with -EOPNOTSUPP unless size == 0,
	# in which case dev_dax_shrink releases every range -- the same path
	# `daxctl destroy-device` takes.
	echo ""
	echo "Test: Resize of DC dax device to non-zero is rejected"
	echo ""
	half=$(($pre_ext_length / 2))
	fail_resize_dax_dev ${dax_dev} $half
	check_dax_dev ${dax_dev} $pre_ext_length

	# Destroy (size=0) is the only valid resize.  After it the
	# dax_resource has avail again, so --uuid "0" can claim it back
	# into a new dax device.
	# |         |                   | daxX.2            |               |
	echo ""
	echo "Test: Destroy (size=0) of DC dax device releases the resource"
	echo ""
	destroy_dax_dev ${dax_dev}
	check_not_dax_dev ${region} ${dax_dev}
	dax_dev2=$(create_dax_dev_with_uuid ${region} "0")
	check_dax_dev ${dax_dev2} $pre_ext_length

	destroy_region ${region}
	check_not_region ${region}

	# Multi-extent device must come from a single tagged group; cross-
	# event untagged adds land in independent dax_resources and cannot
	# be claimed as one dax device.  The no-resize rule applies equally
	# across the tagged group.
	echo ""
	echo "Test: Resize of tagged multi-extent dax device is rejected"
	echo ""
	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}
	inject_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a" 1
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"

	# | 2G non- |      DC region                                        |
	# |  DC cap |                                                       |
	# |  ...    |-------------------------------------------------------|
	# |         |--------|          |-------------------|               |
	# |         | (base) |          | (pre)-existing    |    tag_a      |

	check_extent_cnt ${region} 2
	dax_dev=$(create_dax_dev_with_uuid ${region} "$test_tag_a")
	ext_sum_length="$(($base_ext_length + $pre_ext_length))"
	check_dax_dev ${dax_dev} $ext_sum_length

	# Any non-zero resize (here a shrink to 32M, which would sit inside
	# the first extent of the group) is rejected.
	fail_resize_dax_dev ${dax_dev} 33554432 # 32MB
	check_dax_dev ${dax_dev} $ext_sum_length

	# Only size=0 / destroy is valid for the tagged group too.
	destroy_dax_dev ${dax_dev}
	check_not_dax_dev ${region} ${dax_dev}

	destroy_region ${region}
	check_not_region ${region}
}

test_reject_overlapping ()
{
	echo ""
	echo "Test: Rejecting overlapping extents"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}
	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""

	# | 2G non- |      DC region                                        |
	# |  DC cap |                                                       |
	# |  ...    |-------------------------------------------------------|
	# |         |                   |-------------------|               |
	# |         |                   | (pre)-existing    |               |

	check_extent_cnt ${region} 1

	# Attempt overlapping extent: start halfway through pre_ext, same
	# length so it straddles the end of pre_ext.
	#
	# |         |                   |---------|---------|               |
	# |         |                   |(pre-ext)| overlap |               |

	partial_ext_dpa="$(($pre_ext_dpa + ($pre_ext_length / 2)))"
	partial_ext_length=$pre_ext_length
	inject_extent ${device} $partial_ext_dpa $partial_ext_length ""

	# Should only see the original ext
	check_extent_cnt ${region} 1
	destroy_region ${region}
	check_not_region ${region}
}

# A tag group is one allocation: an extent that fails a per-extent gate
# (here, overlap with accepted capacity) drops its whole group, not just
# itself.  CXL r4.0 8.2.10.9.9.3 requires all-or-none for shareable
# capacity; the host applies the same rule to every tagged group.
# A chain that re-offers capacity the host already accepted is dropped
# whole: CXL r4.0 8.2.10.9.9.3 makes an Add response naming a DPA range
# already added Invalid Physical Address, and a tag group is one
# allocation.
test_reject_duplicate()
{
	echo ""
	echo "Test: re-offered accepted capacity drops the group"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}
	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""
	check_extent_cnt ${region} 1

	# A range inside pre-ext.  The mock refuses a repeated start DPA, so
	# re-offer its second quarter.
	#
	# |         |                   |----|----|---------|               |
	# |         |                   |(pre-ext)| dup     |               |
	dup_dpa=$(($pre_ext_dpa + ($pre_ext_length / 4)))
	dup_length=$(($pre_ext_length / 4))

	# Untagged: its single-extent group is dropped.
	inject_extent ${device} $dup_dpa $dup_length ""
	check_extent_cnt ${region} 1

	# A tagged More-chain mixing a new extent with the re-offer: nothing
	# from the chain is accepted and the tag is never committed.
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	inject_extent ${device} $dup_dpa $dup_length "$test_tag_a"
	check_extent_cnt ${region} 1
	fail_create_dax_dev_with_uuid ${region} "$test_tag_a"

	# The good extent alone is still accepted under the tag.
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	check_extent_cnt ${region} 2
	check_extent ${region} ${base_ext_offset} ${base_ext_length}

	destroy_region ${region}
	check_not_region ${region}
}

# Two extents of one More-chain that repeat or overlap each other.  The
# device refuses an Add response naming both (CXL r4.0 8.2.10.9.9.3), so the
# host must catch the repeat against the chain's own groups, not only
# against capacity already online.
test_reject_chain_duplicate()
{
	echo ""
	echo "Test: duplicate extents inside one More-chain drop their group"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}

	# The mock refuses a repeated start DPA, so the repeat is the second
	# quarter of base, offered in the same chain as base itself.
	#
	# |         |----|----|----|----|                                   |
	# |         |        (base)     |                                   |
	# |         |    |dup |                                             |
	dup_dpa=$(($base_ext_dpa + ($base_ext_length / 4)))
	dup_length=$(($base_ext_length / 4))

	# Same tag: the repeat is caught against the group under
	# construction and the whole group is dropped by the host, before
	# the Add response.  (The mock, like a real device, refuses a
	# response naming the range twice; the host must not rely on that.)
	dup_msgs=$(dmesg_count "already accepted; dropping group")
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	inject_extent ${device} $dup_dpa $dup_length "$test_tag_a"
	check_extent_cnt ${region} 0
	check_dmesg_logged "already accepted; dropping group" $dup_msgs
	fail_create_dax_dev_with_uuid ${region} "$test_tag_a"

	# Two tags in one chain, the second only overlapping the first:
	#
	# |         |----|----|----|----|                                   |
	# |         |        (base)     |                                   |
	# |         |         |     overlap       |                         |
	#
	# The first group is accepted, the second dropped (silently: only
	# a re-offer of accepted capacity is logged).  Were both reported,
	# the device would refuse the response and the host would lose the
	# first group too.
	ovl_dpa=$(($base_ext_dpa + ($base_ext_length / 2)))
	ovl_length=$base_ext_length
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	inject_extent ${device} $ovl_dpa $ovl_length "$test_tag_b"
	check_extent_cnt ${region} 1
	check_extent ${region} ${base_ext_offset} ${base_ext_length}
	fail_create_dax_dev_with_uuid ${region} "$test_tag_b"
	dax_dev=$(create_dax_dev_with_uuid ${region} "$test_tag_a")
	check_dax_dev ${dax_dev} $base_ext_length
	destroy_dax_dev ${dax_dev}

	destroy_region ${region}
	check_not_region ${region}
}

# A release record of length 0 names no capacity.  It must be refused and
# held for the device to retry, neither releasing the extent at its start
# nor being acknowledged back to the device as capacity the host does not
# own.
test_zero_length_release()
{
	echo ""
	echo "Test: zero-length release record is refused"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	check_extent_cnt ${region} 1

	# A zero-length record at the extent's own start overlaps nothing and
	# is acknowledged as untracked; one strictly inside the extent is the
	# dangerous shape: [start, start - 1] lies within the extent's range.
	zero_dpa=$(($base_ext_dpa + ($base_ext_length / 2)))
	held_msgs=$(dmesg_count "names no owned extent; holding for retry")
	remove_extent ${device} $zero_dpa 0 "$test_tag_a"
	check_extent_cnt ${region} 1
	check_extent ${region} ${base_ext_offset} ${base_ext_length}
	check_dmesg_logged "names no owned extent; holding for retry" $held_msgs

	# The group is still whole and claimable, and a proper release of it
	# still works.
	dax_dev=$(create_dax_dev_with_uuid ${region} "$test_tag_a")
	check_dax_dev ${dax_dev} $base_ext_length
	destroy_dax_dev ${dax_dev}
	remove_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	check_extent_cnt ${region} 0

	destroy_region ${region}
	check_not_region ${region}
}

test_group_all_or_nothing()
{
	echo ""
	echo "Test: per-extent failure drops the whole tag group"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}

	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""
	check_extent_cnt ${region} 1

	# | 2G non- |      DC region                                        |
	# |  DC cap |                                                       |
	# |  ...    |-------------------------------------------------------|
	# |         |--------|          |---------|---------|               |
	# |         | (base) |          |(pre-ext)| overlap |    tag_a      |
	#
	# One tagged More-chain: base is fine on its own, the closing record
	# overlaps pre-ext.  The group is refused whole, so base must not
	# surface either.
	partial_ext_dpa="$(($pre_ext_dpa + ($pre_ext_length / 2)))"
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	check_extent_cnt ${region} 1
	inject_extent ${device} $partial_ext_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 1
	check_extent ${region} ${pre_ext_offset} ${pre_ext_length}

	# A refused group was never committed, so the tag is still free:
	# the same extent offered on its own is accepted and claimable.
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	check_extent_cnt ${region} 2
	check_extent ${region} ${base_ext_offset} ${base_ext_length}
	dax_dev=$(create_dax_dev_with_uuid ${region} "$test_tag_a")
	check_dax_dev ${dax_dev} $base_ext_length

	destroy_dax_dev ${dax_dev}
	remove_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	remove_extent ${device} $pre_ext_dpa $pre_ext_length ""
	check_extent_cnt ${region} 0
	destroy_region ${region}
	check_not_region ${region}
}

# Same on the shareable memdev, where the spec mandates it: a shareable
# group acknowledged with a subset is an Invalid Extent List.
test_shared_group_all_or_nothing()
{
	echo ""
	echo "Test: shareable group with one bad extent is refused whole"
	echo ""

	region=$(create_dcd_region ${shareable_mem} ${shareable_decoder})
	check_region ${region} ${shareable_dra_size}

	inject_shared_extent ${shareable_device} $pre_ext_dpa $pre_ext_length \
		"$test_tag_b" "" 0
	check_extent_cnt ${region} 1

	# seq 0 is fine, seq 1 overlaps the accepted tag_b extent: the
	# whole tag_a group is refused.
	partial_ext_dpa="$(($pre_ext_dpa + ($pre_ext_length / 2)))"
	inject_shared_extent ${shareable_device} $base_ext_dpa $base_ext_length \
		"$test_tag_a" 1 0
	check_extent_cnt ${region} 1
	inject_shared_extent ${shareable_device} $partial_ext_dpa $pre_ext_length \
		"$test_tag_a" "" 1
	check_extent_cnt ${region} 1

	# tag_a was never committed: the good extent alone is accepted.
	inject_shared_extent ${shareable_device} $base_ext_dpa $base_ext_length \
		"$test_tag_a" "" 0
	check_extent_cnt ${region} 2

	remove_extent ${shareable_device} $base_ext_dpa $base_ext_length "$test_tag_a" "" 0
	remove_extent ${shareable_device} $pre_ext_dpa $pre_ext_length "$test_tag_b" "" 0
	check_extent_cnt ${region} 0
	destroy_region ${region}
	check_not_region ${region}
}

test_two_regions()
{
	echo ""
	echo "Test: create 2 regions in the same DC partition"
	echo ""
	region_size=$(($dra_size / 2))
	region=$(create_dcd_region ${mem} ${decoder} ${region_size})
	check_region ${region} ${region_size}
	
	region_two=$(create_dcd_region ${mem} ${decoder} ${region_size})
	check_region ${region_two} ${region_size}
	
	destroy_region ${region_two}
	check_not_region ${region_two}
	destroy_region ${region}
	check_not_region ${region}
}

test_group_spanning_regions()
{
	echo ""
	echo "Test: tag group with an extent in each of two regions is dropped"
	echo ""
	region_size=$(($dra_size / 2))
	region=$(create_dcd_region ${mem} ${decoder} ${region_size})
	check_region ${region} ${region_size}
	region_two=$(create_dcd_region ${mem} ${decoder} ${region_size})
	check_region ${region_two} ${region_size}

	# One More-chain, one tag, first extent in the first region's DPA
	# half, second in the other region's: a tag group is confined to a
	# region, so the whole group is dropped and neither region surfaces
	# an extent.
	span_dpa=$(($base_dpa + $region_size + $pre_ext_offset))
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	check_extent_cnt ${region} 0
	check_extent_cnt ${region_two} 0
	inject_extent ${device} $span_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 0
	check_extent_cnt ${region_two} 0
	fail_create_dax_dev_with_uuid ${region} "$test_tag_a"
	fail_create_dax_dev_with_uuid ${region_two} "$test_tag_a"

	# The same two extents offered as separate single-extent groups,
	# one tag each, are fine: the rule is about the group, not the DPA.
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	check_extent_cnt ${region} 1
	inject_extent ${device} $span_dpa $pre_ext_length "$test_tag_b"
	check_extent_cnt ${region_two} 1
	remove_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	remove_extent ${device} $span_dpa $pre_ext_length "$test_tag_b"
	check_extent_cnt ${region} 0
	check_extent_cnt ${region_two} 0

	destroy_region ${region_two}
	check_not_region ${region_two}
	destroy_region ${region}
	check_not_region ${region}
}

test_more_bit()
{
	echo ""
	echo "Test: More bit"
	echo ""
	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}
	inject_extent ${device} $pre_ext_dpa $pre_ext_length "" 1
	# More bit should hold off surfacing extent until the more bit is 0
	check_extent_cnt ${region} 0
	inject_extent ${device} $base_ext_dpa $base_ext_length ""
	check_extent_cnt ${region} 2
	destroy_region ${region}
	check_not_region ${region}
}

test_driver_tear_down()
{
	echo ""
	echo "Test: driver remove tear down"
	echo ""
	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}
	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""
	check_extent ${region} ${pre_ext_offset} ${pre_ext_length}
	dax_dev=$(create_dax_dev_with_uuid ${region} "0")
	# remove driver releases extents
	modprobe -r dax_cxl
	check_extent_cnt ${region} 0
}

test_driver_bring_up()
{
	# leave region up, driver removed.
	echo ""
	echo "Test: no driver inject refused"
	echo ""
	check_region ${region} ${dra_size}
	# No dax driver bound: the add is refused, not held for a later probe
	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""
	check_extent_cnt ${region} 0

	# The driver registers from a workqueue and probes asynchronously;
	# wait for the probe before offering the extent again.
	modprobe dax_cxl
	wait_dax_region_probe ${region}
	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""
	check_extent_cnt ${region} 1

	destroy_region ${region}
	check_not_region ${region}
}

test_driver_reload()
{
	test_driver_tear_down
	test_driver_bring_up
}

# Verify the dax dev's uuid sysfs attribute reflects the claim source:
# "0" for untagged seed/claim, the tag string for tagged claims.
test_uuid_show()
{
	echo ""
	echo "Test: dax dev uuid attribute reflects the claim source"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}

	# Pre-claim the seed device's uuid (before any extent injected)
	# must read back as "0".  -i includes the idle seed at size 0.
	seed=$($DAXCTL list -r ${region} -D -i | jq -r '.[].chardev')
	check_dax_uuid ${seed} "0"

	# Untagged extent + claim: uuid stays "0"
	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""
	dax_u=$(create_dax_dev_with_uuid ${region} "0")
	check_dax_uuid ${dax_u} "0"

	# Tagged extent + claim: uuid reads back as the tag
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	dax_t=$(create_dax_dev_with_uuid ${region} "$test_tag_a")
	check_dax_uuid ${dax_t} "$test_tag_a"

	destroy_dax_dev ${dax_u}
	destroy_dax_dev ${dax_t}
	remove_extent ${device} $pre_ext_dpa $pre_ext_length ""
	remove_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	destroy_region ${region}
	check_not_region ${region}
}

# --uuid <unknown> on a DC dax region must return -ENOENT before any
# size is committed.  The region's available_size must be unchanged and
# the underlying extent must still be claimable via its real tag.
test_uuid_no_match_seed_intact()
{
	echo ""
	echo "Test: --uuid mismatch does not consume any extent space"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}

	inject_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 1

	# Capture region available size before the failed claim
	avail_before=$($DAXCTL list -r ${region} | jq -r '.[].available_size')

	fail_create_dax_dev_with_uuid ${region} "$unknown_tag"

	avail_after=$($DAXCTL list -r ${region} | jq -r '.[].available_size')
	if [ "$avail_before" != "$avail_after" ]; then
		echo "FAIL avail size changed by unmatched --uuid: $avail_before -> $avail_after"
		err "$LINENO"
	fi

	# The real tag still claims successfully
	dax_dev=$(create_dax_dev_with_uuid ${region} "$test_tag_a")
	check_dax_dev ${dax_dev} $pre_ext_length

	destroy_dax_dev ${dax_dev}
	remove_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	destroy_region ${region}
	check_not_region ${region}
}

# A second tagged Add-event reusing a previously committed tag must be
# dropped by the cross-More uniqueness gate (firmware-bug path).  Skipped
# for the null UUID.
test_cross_more_uniqueness()
{
	echo ""
	echo "Test: cross-More uniqueness drops second event with same tag"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}

	# First Add-event (single extent) commits tag_a at base_ext_dpa.
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	check_extent_cnt ${region} 1

	# Second Add-event reuses tag_a at a different DPA: must be dropped.
	inject_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 1

	# The original tag_a allocation is still usable.
	dax_dev=$(create_dax_dev_with_uuid ${region} "$test_tag_a")
	check_dax_dev ${dax_dev} $base_ext_length

	destroy_dax_dev ${dax_dev}
	remove_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	destroy_region ${region}
	check_not_region ${region}
}

# Shareable-partition test: two extents in one tagged More-chain with
# device-stamped seq 0..1.  Per CXL r4.0 Table 8-230 a shareable n-extent
# allocation is numbered 0..n-1.  Uses the shareable memdev (serial 0xDCDC).
test_shared_extent_inject()
{
	echo ""
	echo "Test: shared extent inject on shareable partition"
	echo ""

	region=$(create_dcd_region ${shareable_mem} ${shareable_decoder})
	check_region ${region} ${shareable_dra_size}

	inject_shared_extent ${shareable_device} $base_ext_dpa $base_ext_length \
		"$test_tag_b" 1 0
	check_extent_cnt ${region} 0
	inject_shared_extent ${shareable_device} $pre_ext_dpa $pre_ext_length \
		"$test_tag_b" "" 1
	check_extent_cnt ${region} 2

	dax_dev=$(create_dax_dev_with_uuid ${region} "$test_tag_b")
	expected=$(($base_ext_length + $pre_ext_length))
	check_dax_dev ${dax_dev} $expected

	destroy_dax_dev ${dax_dev}
	remove_extent ${shareable_device} $base_ext_dpa $base_ext_length "$test_tag_b" 1 0
	remove_extent ${shareable_device} $pre_ext_dpa $pre_ext_length "$test_tag_b" "" 1
	destroy_region ${region}
	check_not_region ${region}
}

# Shareable extents must arrive with a dense 0..n-1 shared_extn_seq (CXL
# r4.0 Table 8-230).  A gap (0, 2) is refused by the cxl-side density
# check in cxl_check_group_seq() so the group never materializes; the
# dax-side uuid_claim_tagged invariant is a further backstop.  Uses the
# shareable memdev.
test_seq_integrity_gap()
{
	echo ""
	echo "Test: shareable extents with seq gap (0,2) refused on claim"
	echo ""

	region=$(create_dcd_region ${shareable_mem} ${shareable_decoder})
	check_region ${region} ${shareable_dra_size}

	inject_shared_extent ${shareable_device} $base_ext_dpa $base_ext_length \
		"$test_tag_b" 1 0
	check_extent_cnt ${region} 0
	inject_shared_extent ${shareable_device} $pre_ext_dpa $pre_ext_length \
		"$test_tag_b" "" 2

	if [ "$(jq -r '.[].extents | length' <($CXL list -r ${region} -N))" = "2" ]; then
		fail_create_dax_dev_with_uuid ${region} "$test_tag_b"
		remove_extent ${shareable_device} $base_ext_dpa $base_ext_length "$test_tag_b" 1 0
		remove_extent ${shareable_device} $pre_ext_dpa $pre_ext_length "$test_tag_b" "" 2
	fi
	check_extent_cnt ${region} 0
	destroy_region ${region}
	check_not_region ${region}
}

# CXL_DCD_EXTENT_ALIGN is 2M; an extent that is not 2M-aligned must drop
# the whole group.  Inject a 64M extent at a 1M-offset DPA.
test_alignment_rejection()
{
	echo ""
	echo "Test: misaligned extent drops the group"
	echo ""

	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}

	# 1M past base — not 2M aligned
	mis_dpa=$(($base_ext_dpa + 0x100000))
	inject_extent ${device} $mis_dpa $base_ext_length ""
	check_extent_cnt ${region} 0

	destroy_region ${region}
	check_not_region ${region}
}

# A forced removal whose record is lost to a DC event log overflow is only
# seen when the host reads the extent list again (CXL r4.0 9.13.3).  The mock
# drops an accepted extent with no record and reports the overflow.
test_log_overflow()
{
	echo ""
	echo "Test: DC event log overflow re-reads the extent list"
	echo ""
	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}

	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""
	check_extent ${region} ${pre_ext_offset} ${pre_ext_length}

	echo ${pre_ext_dpa} > "${dev_path}/${device}/dc_lose_extent"
	check_extent_cnt ${region} 0

	destroy_region ${region}
	check_not_region ${region}
}

test_log_overflow_group()
{
	echo ""
	echo "Test: DC event log overflow: a group that lost a member is returned whole"
	echo ""
	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}

	# One tagged group of two extents
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	inject_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 2

	# The device loses one member unreported.  The host re-reads the
	# list, drops the whole group and returns the member the device
	# still lists with a Release DC, so the device ends up listing nothing.
	echo ${base_ext_dpa} > "${dev_path}/${device}/dc_lose_extent"
	check_extent_cnt ${region} 0

	# Both ranges are the device's again: the same offer is accepted.
	# The mock refuses to offer a range it still counts as the host's.
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	inject_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 2

	remove_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	check_extent_cnt ${region} 0
	destroy_region ${region}
	check_not_region ${region}
}

test_forced_release()
{
	echo ""
	echo "Test: Forced Capacity Release"
	echo ""
	region=$(create_dcd_region ${mem} ${decoder})
	check_region ${region} ${dra_size}

	# An unclaimed untagged extent: the device takes it back, the host
	# drops it without a response, and the range can be offered again.
	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""
	check_extent_cnt ${region} 1
	force_remove_extent ${device} $pre_ext_dpa $pre_ext_length ""
	check_extent_cnt ${region} 0
	inject_extent ${device} $pre_ext_dpa $pre_ext_length ""
	check_extent_cnt ${region} 1
	remove_extent ${device} $pre_ext_dpa $pre_ext_length ""
	check_extent_cnt ${region} 0

	# One member of a tagged group: the group goes, and the member the
	# device still lists is returned with a Release DC.
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	inject_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 2
	force_remove_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a"
	check_extent_cnt ${region} 0
	inject_extent ${device} $base_ext_dpa $base_ext_length "$test_tag_a" 1
	inject_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 2
	remove_extent ${device} $pre_ext_dpa $pre_ext_length "$test_tag_a"
	check_extent_cnt ${region} 0

	destroy_region ${region}
	check_not_region ${region}
}

test_event_reporting()
{
	# Test event reporting
	# results expected
	num_dcd_events_expected=2

	echo "Test: Prep event trace"
	echo "" > /sys/kernel/tracing/trace
	echo 1 > /sys/kernel/tracing/events/cxl/enable
	echo 1 > /sys/kernel/tracing/tracing_on

	inject_extent ${device} $base_ext_dpa $base_ext_length ""
	remove_extent ${device} $base_ext_dpa $base_ext_length ""

	echo 0 > /sys/kernel/tracing/tracing_on

	echo "Test: Events seen"
	trace_out=$(cat /sys/kernel/tracing/trace)

	# Look for DCD events
	num_dcd_events=$(grep -c "cxl_dynamic_capacity" <<< "${trace_out}")
	echo "     LOG     (Expected) : (Found)"
	echo "     DCD events    ($num_dcd_events_expected) : $num_dcd_events"

	if [ "$num_dcd_events" -ne $num_dcd_events_expected ]; then
		err "$LINENO"
	fi
}


# ========================================================================
# main()
# ========================================================================

modprobe -r cxl_test
modprobe cxl_test

# The mock stamps a single cxl_mem instance with this serial (0xDCDC).
# That memdev's DC partition is advertised as shareable in CDAT and is
# the only one that can host the shared-extent tests.  All other DCD
# memdevs stay non-shareable and host the rest of the suite.
MOCK_DC_SHAREABLE_SERIAL=56540

readarray -t memdevs < <("$CXL" list -b cxl_test -Mi | jq -r '.[].memdev')

shareable_mem=""
shareable_decoder=""
shareable_bus=""
shareable_device=""
shareable_dra_size=""

for cand in ${memdevs[@]}; do
	cand_dra=$($CXL list -m $cand | jq -r '.[].dynamic_ram_1_size')
	if [ "$cand_dra" == "null" ]; then
		continue
	fi
	cand_decoder=$($CXL list -b cxl_test -D -d root -m "$cand" |
		  jq -r ".[] |
		  select(.volatile_capable == true) |
		  select(.nr_targets == 1) |
		  select(.max_available_extent >= ${cand_dra}) |
		  .decoder")
	if [[ -z "$cand_decoder" ]]; then
		continue
	fi
	cand_serial=$($CXL list -m $cand | jq -r '.[].serial')
	cand_bus=`"$CXL" list -b cxl_test -m ${cand} | jq -r '.[].bus'`
	cand_device=$($CXL list -m $cand | jq -r '.[].host')

	if [ "$cand_serial" == "$MOCK_DC_SHAREABLE_SERIAL" ]; then
		if [ -z "$shareable_mem" ]; then
			shareable_mem="$cand"
			shareable_decoder="$cand_decoder"
			shareable_bus="$cand_bus"
			shareable_device="$cand_device"
			shareable_dra_size="$cand_dra"
		fi
	else
		if [ -z "$mem" ]; then
			mem="$cand"
			decoder="$cand_decoder"
			bus="$cand_bus"
			device="$cand_device"
			dra_size="$cand_dra"
		fi
	fi

	if [ -n "$mem" ] && [ -n "$shareable_mem" ]; then
		break
	fi
done

echo "TEST: non-shareable bus:${bus} decoder:${decoder} mem:${mem} device:${device} size:${dra_size}"
echo "TEST: shareable     bus:${shareable_bus} decoder:${shareable_decoder} mem:${shareable_mem} device:${shareable_device} size:${shareable_dra_size}"

if [ "$decoder" == "" ] || [ "$device" == "" ] || [ "$dra_size" == "" ]; then
	echo "No non-shareable mem device/decoder found with DCD support"
	exit 77
fi

if [ "$shareable_mem" == "" ]; then
	echo "No shareable mem device found (mock did not stamp MOCK_DC_SHAREABLE_SERIAL)"
	exit 77
fi

# testing pre existing extents must be called first as the extents were created
# by cxl-test being loaded
test_pre_existing_extents
test_log_overflow_group
test_forced_release

modprobe -r cxl_test

check_dmesg "$LINENO"

exit 0
