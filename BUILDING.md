# Building SKY ASSAULT for macOS and Windows

SKY ASSAULT uses PyInstaller to package Python, Pygame, and the game source.
Build each release on the operating system it targets. A macOS `.dmg` should be
built on macOS, and a Windows `.exe` should be built on Windows; PyInstaller is
not a cross-compiler.

## macOS: create a DMG

1. Open the `SkyAssault` project folder on your Mac.
2. Make sure Python 3.12 and the project dependencies are installed. If you use
   the project's virtual environment, activate it first:

   ```bash
   source .venv/bin/activate
   ```

3. In Terminal, run:

   ```bash
   chmod +x build_macos.sh
   ./build_macos.sh
   ```

4. When it finishes, find `dist/Sky-Assault-macOS.dmg`.
5. Open the DMG to test the app. Drag `Sky Assault.app` to Applications if desired.

The script creates a windowed `.app` bundle and wraps it in a compressed DMG.
For public distribution outside your own Mac, sign and notarize the app with an
Apple Developer ID certificate. Without signing/notarization, macOS Gatekeeper
may show a warning; do not tell users to bypass security for an untrusted build.

## Windows: create an EXE

1. On a Windows PC, install Python 3.12 (64-bit) and open the project folder.
2. Double-click `build_windows.bat`, or run it from Command Prompt.
3. The executable will be created at:

   `dist\SkyAssault\SkyAssault.exe`

4. Test it on a Windows machine. Zip the entire `dist\SkyAssault` folder when
   sharing it, because the default build is a folder bundle containing runtime
   files. If you prefer a single-file executable, add `--onefile` to the
   PyInstaller command, but startup can be slower and antivirus false positives
   are more common.

## Notes

- Build on the target OS: macOS for DMG, Windows for EXE.
- Build with the same CPU architecture you intend to support. On Apple Silicon,
  build an arm64 app; a universal macOS build requires a deliberately configured
  universal Python/Pygame toolchain.
- The high score is stored in the user's writable application-data directory
  in packaged builds, not inside the read-only app bundle.
- F11 or Alt+Enter toggles fullscreen. The game keeps its 4:3 arcade layout and
  scales it proportionally, adding black bars where needed.
