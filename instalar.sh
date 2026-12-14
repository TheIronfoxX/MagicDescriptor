#!/bin/sh
# Pone "Mazo a MSE" en el menu de aplicaciones y en el escritorio (Linux).
dir=$(cd "$(dirname "$0")" && pwd)
apps="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$apps"
cat > "$apps/mazo-a-mse.desktop" <<FIN
[Desktop Entry]
Type=Application
Name=Mazo a MSE
Comment=De una lista de mazo a un set de Magic Set Editor
Exec=python3 "$dir/mazo_a_mse.py"
Path=$dir
Icon=applications-games
Terminal=false
Categories=Game;
Keywords=mazo;magic;mtg;mse;cartas;deck;
FIN
desk=$(xdg-user-dir DESKTOP 2>/dev/null)
if [ -d "$desk" ] && [ "$desk" != "$HOME" ]; then
    cp "$apps/mazo-a-mse.desktop" "$desk/" && chmod +x "$desk/mazo-a-mse.desktop"
fi
echo "Listo: busca 'Mazo a MSE' en el menu de aplicaciones."
