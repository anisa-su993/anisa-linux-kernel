#!/bin/bash
# r21 phase 4: kernel with the CXL/DAX/NVDIMM stack and virtio/vfat/ext4 built in, for the QEMU cxl-tests suite.
set -u
S=/tmp/claude-0/s/907188311055/scratchpad
export CCACHE_DIR=$S/ccache
cd $S/src/linux-y-build || exit 1
git log --oneline -1
cp $S/src/linux-build/.config .config
MSYMS=$(grep '^CONFIG_CXL\|^CONFIG_DEV_DAX\|^CONFIG_DAX\|^CONFIG_LIBNVDIMM\|^CONFIG_ND_\|^CONFIG_NVDIMM' .config | grep '=m$' | sed 's/^CONFIG_//; s/=m$//')
echo "=m before: $MSYMS"
ARGS=""
for s in $MSYMS CXL_BUS CXL_PCI CXL_MEM CXL_PORT CXL_ACPI CXL_PMEM CXL_REGION DEV_DAX DEV_DAX_CXL DEV_DAX_KMEM DAX LIBNVDIMM BLK_DEV_PMEM ND_PFN NVDIMM_PFN NVDIMM_DAX \
         FAT_FS VFAT_FS MSDOS_FS NLS_CODEPAGE_437 NLS_ISO8859_1 EXT4_FS VIRTIO_BLK VIRTIO_NET VIRTIO_PCI SCSI_VIRTIO VIRTIO_CONSOLE BLK_DEV_SD SCSI \
         E1000 SATA_AHCI ATA EFI_PARTITION SERIAL_8250 SERIAL_8250_CONSOLE DYNAMIC_DEBUG NETDEVICES ETHERNET NET_VENDOR_INTEL INET; do
	ARGS="$ARGS -e $s"
done
./scripts/config $ARGS
make -s CC="ccache gcc" olddefconfig
echo "=m after olddefconfig (CXL/DAX/NVDIMM): $(grep '^CONFIG_CXL\|^CONFIG_DEV_DAX\|^CONFIG_DAX\|^CONFIG_LIBNVDIMM\|^CONFIG_ND_\|^CONFIG_NVDIMM' .config | grep -c '=m$')"
echo "== CXL/DAX/NVDIMM symbols:"; grep -E '^CONFIG_(CXL|DEV_DAX|DAX|LIBNVDIMM|ND_|NVDIMM)' .config
echo "== requested boot/fs/net/debug symbols:"
for s in FAT_FS VFAT_FS MSDOS_FS NLS_CODEPAGE_437 NLS_ISO8859_1 EXT4_FS VIRTIO_BLK VIRTIO_NET VIRTIO_PCI SCSI_VIRTIO VIRTIO_CONSOLE BLK_DEV_SD SCSI \
         E1000 SATA_AHCI ATA EFI_PARTITION SERIAL_8250 SERIAL_8250_CONSOLE DYNAMIC_DEBUG NETDEVICES ETHERNET NET_VENDOR_INTEL INET; do
	grep -E "^(# )?CONFIG_$s[= ]" .config || echo "CONFIG_$s: absent"
done
cp .config $S/config-r21-y
nice make -j3 CC="ccache gcc" bzImage > $S/y-build.log 2>&1; echo "YBUILD EXIT $?" >> $S/y-build.log
tail -3 $S/y-build.log
echo "YBUILD DONE"
