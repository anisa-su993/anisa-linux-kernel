#!/bin/bash
# infra-tools.sh: the host tooling the ndctl/virtme-ng pipeline needs (Ubuntu 24.04 container).
# Run once as root.  Recorded from the 12 Dec 2026 setup; versions installed then are in the comments.
set -eu
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
# kernel build + module install + qemu + guest init helpers
apt-get install -y -qq --no-install-recommends \
	ccache flex bison bc libelf-dev libssl-dev kmod cpio busybox-static python3-pip \
	qemu-system-x86 \
	udev iproute2 \
	rsync file jq xfsprogs e2fsprogs parted keyutils
# ccache 4.9.1, flex 2.6.4, bison 3.8.2, kmod 31 (depmod), qemu-system-x86_64 8.2.2 (no /dev/kvm: TCG only),
# udev 255.4 (REQUIRED: virtme-ng-init needs /dev/virtio-ports/virtme.* symlinks that only udev's
#   50-udev-default.rules creates; without udevd vng exits 255 with an empty log), iproute2 (guest 'ip').
# ndctl build deps (meson -Ddocs=disabled, so no asciidoctor)
apt-get install -y -qq --no-install-recommends \
	pkg-config libkmod-dev libudev-dev uuid-dev libjson-c-dev libkeyutils-dev \
	libtraceevent-dev libtracefs-dev libiniparser-dev
# virtme-ng 1.42 and meson 1.12.1 (ninja 1.11.1 comes from apt's ninja-build, already present)
pip install --break-system-packages virtme-ng meson
vng --version; meson --version; ninja --version; ccache --version | head -1; qemu-system-x86_64 --version | head -1
