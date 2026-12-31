#!/usr/bin/env bash
# Read and verify a classic ESP32 flash image. Never erase or program it.
set -euo pipefail
umask 077
if [[ $# != 1 || $1 != /dev/* || ! -c $1 ]]; then
    echo 'Usage: scripts/backup.sh /dev/your-verified-port' >&2
    exit 2
fi
root="${XDG_DATA_HOME:-$HOME/.local/share}/drc-sst-encoder/backups"
mkdir -p "$root"
backup=$(mktemp -d "$root/esp32-XXXXXXXX")
cd "$backup"
echo "Private backup folder: $PWD"
tool=(python3 -m esptool --chip esp32 --port "$1" --baud 115200)
"${tool[@]}" flash-id | tee device.txt
grep -Eq 'Detected flash size: 4 ?MB' device.txt || {
    echo "Could not confirm 4 MB flash. Stop and identify the board." >&2
    exit 1
}
"${tool[@]}" read-flash 0 0x400000 original.bin
test "$(wc -c < original.bin)" -eq 4194304
"${tool[@]}" verify-flash 0 original.bin
sha256sum original.bin > SHA256SUMS
sha256sum --check SHA256SUMS
echo "Backup verified. Keep this folder private."
