#!/usr/bin/env bash
# The build never opens a serial port. Upload is a separate, explicit action.
set -euo pipefail
cd "$(dirname "$0")/.."
board=esp32:esp32:esp32
version=3.3.13
index=https://espressif.github.io/arduino-esp32/package_esp32_index.json
sketch=firmware/encoder_probe
usage() {
    echo 'Usage: scripts/firmware.sh install | build | upload /dev/your-verified-port' >&2
    exit 2
}
case "${1:-}" in
    install|build) [[ $# == 1 ]] || usage ;;
    upload) [[ $# == 2 && $2 == /dev/* && -c $2 ]] || usage ;;
    *) usage ;;
esac
command -v arduino-cli >/dev/null || { echo "Install Arduino CLI first. See docs/software.md." >&2; exit 1; }
if [[ $1 == install ]]; then
    arduino-cli core update-index --additional-urls "$index"
    arduino-cli core install "esp32:esp32@$version" --additional-urls "$index"
    exit
fi
if ! arduino-cli core list | awk -v v="$version" '$1=="esp32:esp32" && $2==v {ok=1} END{exit !ok}'; then
    echo "Expected esp32:esp32@$version. See scripts/firmware.sh install." >&2
    exit 1
fi
arduino-cli compile --jobs 2 --fqbn "$board" --output-dir build "$sketch"
if [[ $1 == upload ]]; then
    printf 'Overwrite the classic 4 MB ESP32 on %s? Check your backup. Type FLASH to proceed. ' "$2" >&2
    read -r answer
    [[ $answer == FLASH ]] || { echo "Upload cancelled." >&2; exit 1; }
    arduino-cli upload --fqbn "$board" --port "$2" --input-dir build "$sketch"
fi
