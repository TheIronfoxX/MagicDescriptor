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

## Mazo a MSE (`mazo_a_mse.py`)

Pega un mazo y crea un `.mse-set` para Magic Set Editor (Magic Pack M15) con una carta de cada,
ya rellena. Solo falta poner la foto y cambiar la plantilla.

En Linux, ejecuta `./instalar.sh` una vez y tendrás "Mazo a MSE" en el menú de aplicaciones y en el escritorio.
En Windows y Mac no hace falta Python: baja el archivo de
[la última versión](https://github.com/TheIronfoxX/MagicDescriptor/releases/latest):

- **Windows:** `MazoAMSE.exe`. Si sale SmartScreen: "Más información" > "Ejecutar de todas formas".
- **Mac (lo más fácil):** pega en Terminal
  `curl -fsSL https://raw.githubusercontent.com/TheIronfoxX/MagicDescriptor/main/instalar-mac.sh | sh`
- **Mac (a mano):** `MazoAMSE-mac-AppleSilicon.zip` (chip M1 o posterior) o `MazoAMSE-mac-Intel.zip`.
  Descomprime y abre `MazoAMSE`. La primera vez macOS lo bloquea: Ajustes del Sistema >
  Privacidad y seguridad > "Abrir igualmente".

Para abrir el `.mse-set` hace falta Magic Set Editor con el Magic Pack M15.

`python mazo_a_mse.py` abre la ventana. Sin ventana: `python mazo_a_mse.py mazo.txt mazo.mse-set`.

## Publicar una versión nueva (.exe)

Tras cambiar el código, GitHub Actions compila el `.exe` de Windows y lo publica en Releases:

```
git add -A
git commit -m "descripcion del cambio"
git tag v1.1            # sube el numero en cada version (v1.2, v2.0...)
git push origin main v1.1
```

Tarda 1-2 minutos. Enlace de descarga directo (cambia `v1.1` por la versión):
https://github.com/TheIronfoxX/MagicDescriptor/releases/download/v1.1/MagicDescriptor.exe

Para compilar sin publicar versión: GitHub > Actions > "Build Windows exe" > Run workflow
(el `.exe` queda en Artifacts).
