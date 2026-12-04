#!/bin/bash
# Build SKY ASSAULT as a macOS .app and compressed .dmg.
set -euo pipefail
cd "$(dirname "$0")"

python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt pyinstaller
rm -rf build dist

pyinstaller --noconfirm --clean --windowed \
  --name "Sky Assault" \
  --icon "assets/images/sky_assault_icon.icns" \
  --add-data "assets:assets" \
  --add-data "saves:saves" \
  --collect-all pygame \
  main.py

hdiutil create \
  -volname "SKY ASSAULT" \
  -srcfolder "dist/Sky Assault.app" \
  -ov -format UDZO \
  "dist/Sky-Assault-macOS.dmg"

echo "Build complete: dist/Sky-Assault-macOS.dmg"
