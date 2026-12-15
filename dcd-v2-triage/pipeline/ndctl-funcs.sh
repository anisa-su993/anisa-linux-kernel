install_mods() {	# r13: the image and every module are rebuilt and reinstalled;
			# before, only the mock's modules were (stale dax modules, stale bzImage)
	nice make -j3 CC="ccache gcc" bzImage modules > $S/ba-build.log 2>&1 || { echo "KERNEL BUILD FAIL"; return 1; }
	nice make -j3 CC="ccache gcc" M=tools/testing/cxl >> $S/ba-build.log 2>&1 || { echo "CXL_TEST BUILD FAIL"; return 1; }
	rm -rf $MODS/lib/modules/0.0.0 $MODS/lib/modules/7.4.0-rc1+
	make modules_install INSTALL_MOD_PATH=$MODS KERNELRELEASE=0.0.0 INSTALL_MOD_STRIP=1 >> $S/ba-build.log 2>&1 || { echo "MODULES INSTALL FAIL"; return 1; }
	make M=tools/testing/cxl modules_install INSTALL_MOD_PATH=$MODS KERNELRELEASE=0.0.0 INSTALL_MOD_STRIP=1 >> $S/ba-build.log 2>&1 || { echo "CXL_TEST INSTALL FAIL"; return 1; }
	depmod -b $MODS 0.0.0 && touch $MODS/lib/modules/0.0.0/modules.dep
	echo "installed: $(find $MODS/lib/modules/0.0.0 -name '*.ko*' -newer $S/ndctl-funcs.sh | wc -l) fresh modules, bzImage $(stat -c %y arch/x86/boot/bzImage | cut -c1-16)"
}
run_vng() {	# run_vng <script> <log>
	vng --run . --disable-kvm --cpus 2 --memory 4G --exec "cd $N/test && NDCTL=$N/build/ndctl/ndctl DAXCTL=$N/build/daxctl/daxctl CXL=$N/build/cxl/cxl TEST_PATH=$N/build/test DATA_PATH=$N/test LC_ALL=C bash ./$1; echo CXL_DCD_EXIT=\$?; dmesg | grep -E 'already accepted|overlaps accepted|names no owned|overlaps accepted extent|not in accepted|refused|WARNING|BUG|Oops|Call Trace' | tail -30" > "$2" 2>&1
	echo "VNG EXIT $?" >> "$2"
}
