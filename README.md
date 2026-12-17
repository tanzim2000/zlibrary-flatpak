# Z-Library (unofficial Flatpak)

An **unofficial** Flatpak wrapper for the Z-Library desktop app. Not affiliated with or endorsed by the app's vendor.

## What this repo is, and is not

- It contains **no copy of the app**. Only a build recipe.
- When someone installs the Flatpak, **their own machine** downloads the vendor's `.deb` and checks its SHA-256 hash against the one in `app.unofficial.ZLibrary.yml`. A different file is rejected.
- The app runs in the Flatpak sandbox: network, display, audio, GPU and your Downloads folder only. No access to the rest of your home directory.

## Read this before installing

- The package comes from an individual vendor with no signature and no repository. This project cannot vouch for it.
- The hash proves the file is the one that was hashed. It does **not** prove the file is safe. The hash is computed automatically from whatever the upstream server serves at that moment.
- The app bundles a Tor client and an Xray proxy client and routes traffic through servers hard-coded in its configs. Its JavaScript has **not** been audited by this project.
- Tested on Fedora 45 (GNOME): installs, logs in, and saves downloads to `~/Downloads`. The login screen has no title bar by design; the main window has its own window buttons.

## Install (users)

```
flatpak remote-add --user --if-not-exists zlibrary https://OWNER.github.io/REPO/zlibrary.flatpakrepo
flatpak install --user zlibrary app.unofficial.ZLibrary
flatpak run app.unofficial.ZLibrary
```

Replace `OWNER` and `REPO` with the GitHub user and repo name. Updates then arrive with `flatpak update`.

## One-time setup (maintainer)

1. **Create the repo** on GitHub (public) and upload all these files, keeping the folder layout (including `.github/workflows/`).
2. **Make a signing key** on your own machine. Use a dedicated key with **no passphrase**, because CI cannot type one:
   ```
   gpg --quick-generate-key "Z-Library Flatpak repo" default default never
   gpg --list-secret-keys --keyid-format long
   gpg --armor --export-secret-keys KEYID
   ```
   The last command prints the private key. Treat it like a password.
3. In the repo, go to **Settings → Secrets and variables → Actions**:
   - Under **Secrets**, add `GPG_PRIVATE_KEY` with the full armored private key.
   - Under **Variables**, add `GPG_KEY_ID` with the key ID from step 2.
4. **Settings → Pages**: set **Source** to **GitHub Actions**.
5. **Settings → Actions → General**: tick **Allow GitHub Actions to create and approve pull requests**.
6. Open the **Actions** tab and run **Build and publish the Flatpak repo** once by hand.

## How updates work

1. Every Monday, `update.yml` looks for the next patch, minor and major version of the file name (for example `3.3.3`, `3.4.0`, `4.0.0`).
2. If one exists, it downloads it, computes its hash and size, and opens a **pull request** with the new values.
3. You review and merge the pull request. Merging runs `build.yml`, which rebuilds and republishes the repo.

The version check is a guess based on the file name, because the vendor publishes no update feed. If it ever misses a release, update by hand:

```
python3 -I scripts/update_manifest.py set NEW_URL path/to/downloaded.deb
```

## Build locally to test

```
sudo dnf install flatpak-builder
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak-builder --user --install --force-clean --install-deps-from=flathub build-dir app.unofficial.ZLibrary.yml
flatpak run app.unofficial.ZLibrary
```

## Files

| File | Purpose |
|---|---|
| `app.unofficial.ZLibrary.yml` | The Flatpak manifest: runtime, sandbox permissions, upstream URL and hash |
| `apply_extra.sh` | Unpacks the downloaded `.deb` on the user's machine |
| `zlibrary.sh` | Launcher script |
| `*.desktop`, `*.metainfo.xml`, `*.svg` | Menu entry, app metadata, and an original icon (not the vendor's logo) |
| `scripts/update_manifest.py` | Finds new versions and rewrites the URL, hash and size |
| `.github/workflows/update.yml` | Weekly check; opens a pull request |
| `.github/workflows/build.yml` | Builds, signs, and publishes the repo to GitHub Pages |
