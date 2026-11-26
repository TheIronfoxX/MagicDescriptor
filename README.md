# Magic Descriptor

Busca cartas de Magic (Scryfall) y copia nombre, coste, tipo, F/R y texto, en español o inglés.
Acepta listas: `Nombre`, `1 Nombre` o `1x Nombre`, una por línea.

## Usar en Windows

**Opción A – con el .exe (no requiere Python):** descarga `MagicDescriptor.exe`
(de Releases o de Actions > Artifacts) y haz doble clic.
Si SmartScreen avisa: "Más información" > "Ejecutar de todas formas".

**Opción B – generar el .exe tú mismo:** instala Python desde python.org
(marca "Add Python to PATH"), haz doble clic en `build.bat` y usa `dist\MagicDescriptor.exe`.

**Opción C – sin exe:** con Python instalado, doble clic en `magic_descriptor.py`.

## Linux
`python magic_descriptor.py` (necesita tkinter: `sudo pacman -S tk`).
