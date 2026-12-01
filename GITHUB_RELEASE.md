# Publishing SKY ASSAULT on GitHub

## Create the repository

1. Sign in to GitHub and choose **New repository**.
2. Use the repository name `sky-assault`.
3. Add a short description, for example: `An 8-bit-inspired arcade shooter built with Python and Pygame.`
4. Choose **Public** if you want anyone to see the source code.
5. Do not initialize the repository with a README, `.gitignore`, or license; this project already contains a README and `.gitignore`.
6. Create the repository.

## Upload the project

Upload the contents of this project folder, not the ZIP file itself. Include `main.py`, `settings.py`, `src/`, `assets/`, `saves/`, `requirements.txt`, `README.md`, `BUILDING.md`, and the build scripts. Keep `.gitignore` and `.gitattributes` too.

Do not upload `.venv/`, `__pycache__/`, `build/`, `dist/`, or your local `saves/highscore.json`.

For a first release, you can use GitHub's **Add file → Upload files** option in the repository. Drag the project files and folders into the upload area, enter a commit message such as `Initial SKY ASSAULT release`, and commit to the `main` branch.

## Recommended repository details

- **About description:** An 8-bit-inspired arcade shooter built with Python and Pygame.
- **Topics:** `python`, `pygame`, `arcade-game`, `shooter-game`, `2d-game`, `indie-game`.
- **README:** GitHub automatically displays `README.md` on the repository front page.

## Publish a downloadable release

1. Open the repository's **Releases** section.
2. Choose **Draft a new release**.
3. Create a tag such as `v1.0.0` and a title such as `SKY ASSAULT v1.0.0`.
4. Add a short summary of the features and known limitations.
5. Attach the macOS `.dmg` and Windows packaged build (usually a ZIP of the complete PyInstaller output folder) after building and testing them on their respective operating systems.
6. Publish the release.

Build macOS packages on macOS and Windows packages on Windows. The source repository can be shared cross-platform, but PyInstaller does not cross-compile these application bundles.

## Choose a license before publishing

No software license is included yet. Without a license, normal copyright restrictions apply by default; people can view the public source but do not automatically receive permission to redistribute or modify it. If you want a permissive open-source project, consider the MIT License. Add the license text only after deciding which license you want.
