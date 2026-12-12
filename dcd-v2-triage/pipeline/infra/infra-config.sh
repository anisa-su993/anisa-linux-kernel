#!/bin/bash
# infra-config.sh: produce the kernel .config for $S/src/linux-build (series tip, detached)
# that boots under virtme-ng and satisfies tools/testing/cxl (config_check.c, Kbuild) and the
# ndctl DCD suite.  Base: virtme-ng's own config (`vng --kconfig` = defconfig + virtme
# fragments), then scripts/config, then `make olddefconfig`.  Saves a copy as $S/config-r19.
# Usage: bash $S/infra-config.sh [tree]   (default tree $S/src/linux-build)
set -eu
S=/tmp/claude-0/s/801040892204/scratchpad
T=${1:-$S/src/linux-build}
cd "$T"
export CCACHE_DIR=$S/ccache
rm -f .config
vng --kconfig > $S/infra-vng-kconfig.log 2>&1	# writes .config; virtme requirements (9p, virtio, overlayfs, ...)
C=scripts/config
# --- tools/testing/cxl/config_check.c: must be =m / enabled for cxl_test to load
$C -m CXL_BUS -m CXL_ACPI -m CXL_PMEM -e CXL_REGION_INVALIDATION_TEST -e NVDIMM_SECURITY_TEST -e DEBUG_FS -e MEMORY_HOTPLUG
# --- CXL stack as modules, region support built in (the mock's cxl_core carries region.o)
$C -m CXL_PCI -m CXL_MEM -m CXL_PORT -e CXL_REGION -e CXL_FEATURES -e CXL_MEM_RAW_COMMANDS
$C -e X86_MCE -e MEMORY_FAILURE			# CXL_MCE (def_bool y on these)
$C -e ACPI_APEI -e ACPI_APEI_GHES -e PCIEAER		# CXL_RAS
$C -e SUSPEND						# CXL_SUSPEND
# --- LIBNVDIMM and its pieces as modules (cxl_pmem / nvdimm_bus_register wrap, nfit_test-style infra)
$C -m LIBNVDIMM -m BLK_DEV_PMEM -m ND_BTT -m ND_PFN -e BTT -e NVDIMM_PFN -e NVDIMM_DAX -e ND_CLAIM -m ACPI_NFIT
$C -e KEYS -e ENCRYPTED_KEYS -e TRUSTED_KEYS		# NVDIMM_KEYS (def_bool y) -> NVDIMM_SECURITY_TEST
# --- DAX: bus.c built in, every dax driver a module; kmem needs hotplug + hotremove
$C -e DAX -e FS_DAX -e ZONE_DEVICE -e TRANSPARENT_HUGEPAGE -e SPARSEMEM_VMEMMAP
$C -m DEV_DAX -m DEV_DAX_PMEM -m DEV_DAX_CXL -m DEV_DAX_KMEM -m DEV_DAX_HMEM -e DEV_DAX_HMEM_DEVICES
$C -e EFI -e EFI_STUB -e EFI_SOFT_RESERVE		# DEV_DAX_HMEM (tools/testing/cxl builds dax_hmem.ko)
$C -e MEMORY_HOTPLUG -e MEMORY_HOTREMOVE -e MEMORY_HOTPLUG_DEFAULT_ONLINE -e NUMA -e ACPI_NUMA -e ACPI_HMAT
# --- the series adds no Kconfig symbol (git diff 6628e7d4c6 afc433ab6e -- '*Kconfig*' is empty)
# --- debug / lockdep coverage, tracing, symbols
$C -e PROVE_LOCKING -e DEBUG_ATOMIC_SLEEP -e DEBUG_LOCK_ALLOC -e LOCKDEP -e DEBUG_SPINLOCK -e DEBUG_MUTEXES
$C -e KALLSYMS -e KALLSYMS_ALL -e TRACING -e FTRACE -e FUNCTION_TRACER -e DYNAMIC_FTRACE -e TRACEPOINTS
$C -e DEBUG_INFO_NONE -d DEBUG_INFO -d DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT -d DEBUG_INFO_DWARF5	# no dwarf: faster link, smaller tree
$C -d MODULE_SIG -d MODULE_SIG_ALL -d MODVERSIONS -d WERROR
$C --set-str LOCALVERSION ""
make olddefconfig > $S/infra-olddefconfig.log 2>&1
cp .config $S/config-r19
echo "config written: $T/.config ($(grep -c '^CONFIG_' .config) symbols), copy at $S/config-r19"
# --- verify the key symbols stuck
want="CXL_BUS=m CXL_PCI=m CXL_ACPI=m CXL_MEM=m CXL_PORT=m CXL_REGION=y CXL_PMEM=m CXL_FEATURES=y CXL_MCE=y CXL_REGION_INVALIDATION_TEST=y CXL_MEM_RAW_COMMANDS=y
LIBNVDIMM=m BLK_DEV_PMEM=m ND_BTT=m ND_PFN=m NVDIMM_DAX=y NVDIMM_KEYS=y NVDIMM_SECURITY_TEST=y ACPI_NFIT=m
DAX=y FS_DAX=y DEV_DAX=m DEV_DAX_PMEM=m DEV_DAX_CXL=m DEV_DAX_KMEM=m DEV_DAX_HMEM=m DEV_DAX_FSDEV=m
MEMORY_HOTPLUG=y MEMORY_HOTREMOVE=y DEBUG_FS=y TRACING=y FTRACE=y KALLSYMS=y KALLSYMS_ALL=y PROVE_LOCKING=y DEBUG_ATOMIC_SLEEP=y DEBUG_INFO_NONE=y"
bad=0
for kv in $want; do grep -qx "CONFIG_$kv" .config || { echo "MISSING: CONFIG_$kv (have: $(grep -E "^(# )?CONFIG_${kv%=*}\b" .config || echo none))"; bad=1; }; done
[ $bad = 0 ] && echo "all key symbols verified"
grep -E '^CONFIG_(CXL_|DEV_DAX|DAX|FS_DAX|LIBNVDIMM|BLK_DEV_PMEM|ND_|NVDIMM_|PROVE_LOCKING|DEBUG_ATOMIC_SLEEP|MEMORY_HOT)' .config
