#!/bin/sh
# Launcher script. Flatpak runs this when you start the app.

# Give the app a private temp folder inside the sandbox.
export TMPDIR="$XDG_RUNTIME_DIR/app/$FLATPAK_ID"
mkdir -p "$TMPDIR"

# zypak-wrapper lets Chromium's own sandbox work inside Flatpak's sandbox.
# "exec" replaces this script with the app, so no extra process is left over.
exec zypak-wrapper /app/extra/Z-Library/Z-Library "$@"
