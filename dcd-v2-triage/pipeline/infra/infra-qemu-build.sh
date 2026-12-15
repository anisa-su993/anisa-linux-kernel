#!/bin/bash
S=/tmp/claude-0/s/907188311055/scratchpad
export CCACHE_DIR=$S/ccache
cd $S/src/qemu-dcd || { echo "QEMU BUILD EXIT 2"; exit 2; }
mkdir -p build && cd build
../configure --target-list=x86_64-softmmu --enable-slirp --enable-fdt=system \
  --disable-docs --disable-gtk --disable-sdl --disable-vnc --disable-spice --disable-opengl \
  --disable-virglrenderer --disable-xen --disable-werror --disable-user --disable-guest-agent \
  --disable-libusb --disable-usb-redir --disable-smartcard --disable-curses --disable-brlapi \
  --disable-vte --disable-gnutls --disable-nettle --disable-gcrypt --disable-libssh --disable-libnfs \
  --disable-glusterfs --disable-rbd --disable-curl --disable-plugins --disable-bpf \
  --cc="ccache gcc" --cxx="ccache g++" || { echo "QEMU BUILD EXIT $?"; exit 1; }
make -j$(nproc)
rc=$?
echo "QEMU BUILD EXIT $rc"
exit $rc
