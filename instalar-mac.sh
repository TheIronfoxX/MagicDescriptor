#!/bin/sh
# Descarga la ultima version de Mazo a MSE, la pone en Aplicaciones y la abre.
set -e
if [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = "1" ]; then
    chip=AppleSilicon
else
    chip=Intel
fi
dest=${DEST:-/Applications}
[ -w "$dest" ] || dest="$HOME/Applications"
mkdir -p "$dest"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
echo "Descargando Mazo a MSE ($chip)..."
curl -fL --progress-bar -o "$tmp/app.zip" \
    "https://github.com/TheIronfoxX/MagicDescriptor/releases/latest/download/MazoAMSE-mac-$chip.zip"
ditto -x -k "$tmp/app.zip" "$tmp"
rm -rf "$dest/MazoAMSE.app"
mv "$tmp/MazoAMSE.app" "$dest/"
open "$dest/MazoAMSE.app"
echo "Listo: MazoAMSE esta en $dest"
