#!/bin/bash
# Make a Mu-Silicium tree with the davinci port in it (README.md here says how to build it).
#
#   uefi/apply.sh DIR EXTRACT
#
# DIR      where the clone goes; must not exist yet
# EXTRACT  UEFIReader's output for this phone's xbl partition, the directory named after the firmware build
#          (BOOT.XF.3.1-00571-SM6150LZB-1.360815.1.402679.1): becomes Binaries/davinci through make-binaries.py
set -euo pipefail
HERE=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
[ $# -eq 2 ] || { sed -n '2,9p' "$0"; exit 2; }
MU=$1 EXTRACT=$2
[ -e "$MU" ] && { echo "uefi/apply.sh: $MU already exists"; exit 1; }
[ -d "$EXTRACT" ] || { echo "uefi/apply.sh: $EXTRACT: no such directory"; exit 1; }

git clone https://github.com/Project-Silicium/Mu-Silicium.git "$MU"
git -C "$MU" checkout -q "$(cat "$HERE/BASE")"
git -C "$MU" submodule update --init --recursive --depth 1 --jobs 6
# HakiOS's changes (BootShim copies the XNUP payload to PAYLOAD_BASE; the boot manager starts its loader.efi),
# and the BootShim Makefile passing PAYLOAD_BASE through
git -C "$MU" apply --whitespace=nowarn "$HERE/mu-silicium.patch"
cp -r "$HERE/files/." "$MU/"
# the appended device tree: the same stand-in phoenix boots with (davinci's ABL is of the same generation)
cp "$MU/Resources/DTBs/phoenix.dtb" "$MU/Resources/DTBs/davinci.dtb"
python3 "$HERE/make-binaries.py" "$EXTRACT" "$MU/Binaries/davinci"
echo "uefi/apply.sh: done; next: uefi/README.md, Build"
