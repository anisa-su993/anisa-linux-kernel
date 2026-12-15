# cxl-tests QEMU infrastructure, round 20 (S=/tmp/claude-0/s/907188311055/scratchpad)

What exists where
- $S/src/qemu-dcd: anisa-su993/qemu-anisa branch dcd-v2-tests, HEAD 73c7f41b26f28d781eb36abe09e92f2794048e20
  (= dcd-tests 0aa7341 + "hw/cxl: carry extent tags through accept and release; validate the QMP tag"; no patch needed).
  Built: $S/src/qemu-dcd/build/qemu-system-x86_64, "QEMU emulator version 10.2.91". configure: --target-list=x86_64-softmmu
  --enable-slirp --enable-fdt=system, docs/gtk/sdl/vnc/spice/opengl/xen/user/plugins/... disabled, CC="ccache gcc"
  (CCACHE_DIR=$S/ccache). Log: $S/qemu-build.log, last line "QEMU BUILD EXIT 0" (slirp 4.7.0 YES). Script: $S/qemu-build.sh.
  Checks: -machine help lists q35 (alias of pc-q35-11.0); -device help lists cxl-type3, cxl-rp, pxb-cxl, cxl-upstream/downstream;
  cxl-type3 has num-dc-regions / volatile-dc-memdev / dc-regions-total-size / sn. Smoke: the t1 topology (pxb-cxl, cxl-rp,
  cxl-type3 with 1 DC region, cxl-fmw.0) launches under TCG with -S, QMP answers query-version, query-commands lists
  cxl-add-dynamic-capacity, cxl-release-dynamic-capacity, cxl-release-dynamic-capacity-status; qom-get num-dc-regions = 1.
- $S/src/cxl-tests: anisa-su993/cxl-tests branch dcd-v2-tests, HEAD 3ae0da4ecabd69236be77012d1938e0f204d42ef (= main 8ec685b + 1;
  no patch needed). Suite: dcd/run-all.sh, topo-lib.sh, dcd/topos/t1..t9-*.sh, dcd/guest/run-tests.sh.
- $S/guest-img/cxl-test.qcow2 (qcow2, 3 GiB virtual, 1.04 GiB on disk, qemu-img check: no errors) and $S/guest-img/id_ed25519(.pub)
  (ed25519, comment cxl-tests, no passphrase). Original download kept in $S/dl-img/ (SHA512SUMS verified OK).
- $S/run-cxl-tests20.sh (not run). Host tools installed: openssh-client, qemu-utils, cloud-image-utils, genisoimage, ninja, libslirp-dev,
  libfdt-dev, libpixman-1-dev, libglib2.0-dev, ... ($S/infra-qemu-apt.log). python3, ss, od, jq present.

How run-all.sh works / env it needs (topo-lib.sh)
- Invocation: `./dcd/run-all.sh [suite...]` from $S/src/cxl-tests; positional suite names run in the given order
  (`./run-all.sh t5 t6`); no args = "t1 t2 t3 t4 t5 t6 t8 t9 t7" (t7 = slow fault matrix). Exit 0 iff all suites pass.
  Results: $OUT/<suite>.tap and <suite>.dmesg; "suites failed: N" on the last line.
- Env (default): QEMU (~/cxl/qemu/build/qemu-system-x86_64), KERNEL (bzImage), IMG (qcow2/raw auto-detected; IMG_FORMAT overrides),
  ROOTDEV (/dev/sda1), SSH_KEY (empty = agent/default), SSHPORT (27120), ACCEL (kvm), CPU_MODEL (host), SMP (4), MEM (4G, verbatim -m),
  BOOT_TIMEOUT (180; run-all passes it to wait_for_guest), RUNDIR (/tmp/cxl-tests: console.log, qmp-sock, qemu.pid, boot_id, pmem*/lsa*
  backing files), OUT ($RUNDIR/results), EXTRA_APPEND, BOOTARGS (full replacement), GRP1_TAG/GRP2_TAG, T7_CASES, topology knobs
  VMEM_SIZE=2G PMEM_SIZE=512M DC_SIZE NUM_DC_REGIONS CFMW_SIZE=8G, DEV_PATH/DCD_PATH (/machine/peripheral/mem0), DCD_BLOCK.
- Boot: direct kernel boot: `-kernel $KERNEL -append "root=$ROOTDEV console=ttyS0 serial selinux=0 audit=0 ignore_loglevel rw
  memhp_default_state=online cxl_acpi/cxl_pci/cxl_core/cxl_mem/cxl_port/cxl_region.dyndbg=+fplm $EXTRA_APPEND"`, `-drive file=$IMG`
  (q35 -> AHCI -> /dev/sda; root partition sda1), `-machine q35,accel=$ACCEL,cxl=on`, `-device e1000,netdev=net0` first (so the NIC is
  enp0s2) `-netdev user,hostfwd=tcp:127.0.0.1:$SSHPORT-:22`, -qmp unix:$RUNDIR/qmp-sock, -serial file:console.log, -daemonize.
  No initrd, no modules: the kernel must have =y: CXL/DAX/DCD, E1000, SATA_AHCI + SCSI disk, EXT4, VFAT (fstab mounts /boot/efi;
  without it local-fs fails), EFI/GPT partitions, 8250 serial console, dyndbg (tests count "Sending command: 0x4800" lines).
- Login: `ssh -i $SSH_KEY -p $SSHPORT root@localhost` (StrictHostKeyChecking=no); run-tests.sh is scp'd to /tmp each boot; the guest
  side needs only bash, dmesg, grep/coreutils, sshd (no python/jq/cxl/daxctl in the guest). The host side needs python3 (QMP), ssh/scp, ss.

Guest image contents (Debian 13.x trixie genericcloud amd64, kernel 6.12.121+deb13-cloud-amd64, root ext4 on sda1, EFI vfat sda15)
- Prepared by one cloud-init NoCloud seed boot (seed in $S/guest-img/seed/, seed.iso; script $S/guest-seed-boot.sh, system QEMU 8.2.2 TCG):
  root key = $S/guest-img/id_ed25519.pub in /root/.ssh/authorized_keys (disable_root: false), root password "root" (console),
  /etc/ssh/sshd_config.d/90-cxl-tests.conf PermitRootLogin yes, ssh enabled, /etc/cloud/cloud-init.disabled touched, hostname cxl-test.
- Network: the Debian cloud kernel has no e1000, so the seed boot saw no NIC and cloud-init rendered no network config. Added offline
  (debugfs write into the raw image, then qemu-img convert back) /etc/systemd/network/10-cxl-tests.network: [Match] Name=en* eth*,
  DHCP=yes (systemd-networkd is enabled; netplan 50-enp0s2.yaml also present). Verified by booting with virtio-net ($S/guest-verify-boot2.sh):
  enp0s2 10.0.2.15 via DHCP, ssh root login with the key works ~15 s after boot (image kernel).
- Packages: pciutils, openssh-server, bash, util-linux already present; nothing else installed. apt works inside the guest ONLY through the
  host agent proxy: /etc/apt/apt.conf.d/90-host-agent-proxy sets Acquire::http(s)::Proxy "http://10.0.2.2:41701" (slirp host loopback);
  `apt-get update` fetched all trixie indexes (28.7 MB). Direct guest HTTPS hits the transparent egress gateway (cert chain
  "Egress Gateway SDS Issuing CA", not in the guest trust store), so without the proxy setting apt fails with "certificate verify failed".
  The CCR agent-proxy CA was also added to the guest trust store (/usr/local/share/ca-certificates/agent-proxy-ca.crt).
- Nothing was blocked by the proxy: cloud.debian.org download OK, deb.debian.org reachable via the proxy (no [agent-proxy] refusals).

Not done: boot smoke test with the test kernel (no bzImage yet). Expected kernel path: $S/src/linux-y-build/arch/x86/boot/bzImage.

$S/run-cxl-tests20.sh:
    #!/bin/bash
    # Run the cxl-tests DCD suites (t1 t2 t3 t4 t5 t6 t8 t9) under the patched QEMU
    # against the =y kernel built by the kernel agent.  Round 20 copy of
    # dcd-v2-triage/pipeline/run-cxl-tests4.sh: same env, no wait loops on old logs.
    S=/tmp/claude-0/s/907188311055/scratchpad
    export QEMU=$S/src/qemu-dcd/build/qemu-system-x86_64
    export KERNEL=$S/src/linux-y-build/arch/x86/boot/bzImage
    export IMG=$S/guest-img/cxl-test.qcow2
    export SSH_KEY=$S/guest-img/id_ed25519
    export ACCEL=tcg CPU_MODEL=qemu64 SMP=2 MEM=4G
    export RUNDIR=$S/cxl-tests-run20 OUT=$S/cxl-tests-run20/results
    export BOOT_TIMEOUT=600
    for f in "$QEMU" "$KERNEL" "$IMG" "$SSH_KEY"; do
    	[ -e "$f" ] || { echo "missing: $f"; echo "CXL-TESTS EXIT 3"; exit 3; }
    done
    mkdir -p "$RUNDIR" "$OUT"
    cd $S/src/cxl-tests || { echo "CXL-TESTS EXIT 3"; exit 3; }
    # run-all.sh takes the suite names as positional args and runs them in order
    # ("./run-all.sh t5 t6" = a subset); no args would run everything incl. the
    # slow t7 matrix, so name the eight suites explicitly.
    ./dcd/run-all.sh t1 t2 t3 t4 t5 t6 t8 t9
    rc=$?
    echo "CXL-TESTS EXIT $rc"
    exit $rc
