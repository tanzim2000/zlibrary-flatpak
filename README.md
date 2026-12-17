# Z-Library for Linux (unofficial Flatpak)

Run the Z-Library desktop app on Fedora and other Linux distributions, sandboxed and with automatic updates.

> **Unofficial.** This project is not affiliated with or endorsed by Z-Library. It contains no copy of the app: when you install, your computer downloads the official package straight from Z-Library's servers and checks it against a known SHA-256 hash.

## Install

You need Flatpak, which Fedora, Linux Mint, Pop!_OS and most other distributions include. If yours doesn't, follow [flatpak.org/setup](https://flatpak.org/setup/) first.

### Option 1: One click

1. Download **[zlibrary.flatpakref](https://tanzim2000.github.io/zlibrary-flatpak/zlibrary.flatpakref)**.
2. Open the downloaded file. GNOME Software (or KDE Discover) opens.
3. Click **Install**.

If it asks to add **Flathub**, say yes. Flathub provides the shared system libraries the app runs on.

### Option 2: Terminal

```
flatpak install --user https://tanzim2000.github.io/zlibrary-flatpak/zlibrary.flatpakref
```

Answer `y` to the prompts. This adds the repository and installs the app in one step.

### First launch

Open **Z-Library (unofficial Flatpak)** from your app menu, or run:

```
flatpak run app.unofficial.ZLibrary
```

- The first install downloads about 200 MB from Z-Library's servers, so it can take a few minutes.
- **The login window has no title bar.** That's the app's own design. Use its **✕** to close it, or hold `Super` and drag to move it. After you log in, the main window has normal minimize, maximize and close buttons.

## Update

New versions arrive with your normal updates, from GNOME Software's **Updates** tab or with:

```
flatpak update
```

## Uninstall

```
flatpak uninstall --user --delete-data app.unofficial.ZLibrary
flatpak remote-delete --user zlibrary
```

The first command removes the app and its data (your login and settings). The second removes this repository from your system.

## What the app can access

The app runs in a sandbox. It can use only what's listed here:

| Access | Why |
|---|---|
| Internet | Searching and downloading books |
| Your **Downloads** folder | Saving books. It cannot see the rest of your home folder. |
| Display, sound, graphics card | Showing the app |
| Tray icon | The app's system tray menu |

Books you download are saved in `~/Downloads`.

## Before you install: know what you're running

- **The app comes from Z-Library itself**, distributed by an individual vendor with no signature or official repository. This project can't vouch for it.
- **The hash check proves the file is the expected one, not that it's safe.** It only ensures you get the same file this project checked.
- **The app has its own built-in proxy and Tor clients**, and routes its traffic through servers chosen by Z-Library. This project hasn't audited the app's code.
- Z-Library's legal status differs by country. Check yours.

## Troubleshooting

**The download fails during install**
Z-Library's servers may be blocked by your network or ISP, or the file may have moved. Try again later, or from another network.

**"Wrong checksum" or "size mismatch"**
Z-Library replaced the file on their server. Wait for this project to publish an update, then run `flatpak update`.

**The app doesn't open**
Run `flatpak run app.unofficial.ZLibrary` in a terminal and include the output when you [open an issue](https://github.com/tanzim2000/zlibrary-flatpak/issues).

**On Wayland, the app looks blurry**
Try native Wayland:
```
flatpak run --socket=wayland app.unofficial.ZLibrary --ozone-platform-hint=auto
```

## How it works

| File | Purpose |
|---|---|
| `app.unofficial.ZLibrary.yml` | The Flatpak recipe: sandbox permissions, plus the package URL and its hash |
| `apply_extra.sh` | Unpacks the downloaded package on your computer |
| `zlibrary.sh` | Starts the app |
| `*.desktop`, `*.metainfo.xml`, `*.svg` | App menu entry, store listing, and icon (an original design, not Z-Library's logo) |
| `scripts/update_manifest.py` | Finds new Z-Library versions |
| `.github/workflows/` | Weekly update check, and build and publish |

Tested on Fedora 45 (GNOME).

<details>
<summary><strong>For maintainers: setup and updating</strong></summary>

### One-time setup

1. Create a signing key with **no passphrase**, because CI can't type one:
   ```
   gpg --batch --passphrase '' --quick-generate-key "Z-Library Flatpak repo" rsa4096 sign never
   gpg --list-secret-keys "Z-Library Flatpak repo"
   gpg --armor --export-secret-keys FINGERPRINT
   ```
   Keep a backup of the private key somewhere safe. Never post it anywhere.
2. **Settings → Secrets and variables → Actions:**
   - Secret `GPG_PRIVATE_KEY`: the armored private key.
   - Variable `GPG_KEY_ID`: the key's fingerprint.
3. **Settings → Pages:** set Source to **GitHub Actions**.
4. **Settings → Actions → General:** tick **Allow GitHub Actions to create and approve pull requests**.
5. **Actions → Build and publish the Flatpak repo → Run workflow.**

### Updates

Every Monday, a workflow checks for the next patch, minor and major version of the file name. If it finds one, it opens a pull request with the new URL, hash and size. Merging the pull request rebuilds and republishes.

If a release is missed, update by hand:
```
python3 -I scripts/update_manifest.py set NEW_URL path/to/downloaded.deb
```

### Build locally

```
flatpak-builder --user --install --force-clean --install-deps-from=flathub build-dir app.unofficial.ZLibrary.yml
```

</details>
