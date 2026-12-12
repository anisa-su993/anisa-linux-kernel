#!/bin/bash
# r17: fresh sashiko review of both halves (same tool and settings as the 9 Dec sweep:
# sashiko-dev/sashiko built from main, provider claude-cli, model opus, effort high).
set -u
S=/tmp/claude-0/s/801040892204/scratchpad
B=$S/src/sashiko/target/release/sashiko
cd /home/user/anisa-linux-kernel || exit 1
$B review 6628e7d4c6..cxl-half-r17 --settings $S/sashiko-run/Settings.toml --project linux > $S/sashiko-run/cxl-r17.log 2>&1
echo "SASHIKO CXL EXIT $?" >> $S/sashiko-run/cxl-r17.log
$B review cxl-half-r17..squashed-r17 --settings $S/sashiko-run/Settings.toml --project linux > $S/sashiko-run/dax-r17.log 2>&1
echo "SASHIKO DAX EXIT $?" >> $S/sashiko-run/dax-r17.log
echo "SASHIKO R17 DONE"
