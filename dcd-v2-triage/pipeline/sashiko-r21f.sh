#!/bin/bash
# r21f: fresh sashiko review of both halves (same tool and settings as the 9 Dec sweep:
# sashiko-dev/sashiko built from main, provider claude-cli, model opus, effort high).
set -u
S=/tmp/claude-0/s/907188311055/scratchpad
B=$S/src/sashiko/target/release/sashiko
cd /home/user/anisa-linux-kernel || exit 1
$B review 6628e7d4c6..cxl-half-r21f --settings $S/sashiko-run/Settings.toml --project linux > $S/sashiko-run/cxl-r21f.log 2>&1
echo "SASHIKO CXL EXIT $?" >> $S/sashiko-run/cxl-r21f.log
$B review cxl-half-r21f..squashed-r21f --settings $S/sashiko-run/Settings.toml --project linux > $S/sashiko-run/dax-r21f.log 2>&1
echo "SASHIKO DAX EXIT $?" >> $S/sashiko-run/dax-r21f.log
echo "SASHIKO R21F DONE"
