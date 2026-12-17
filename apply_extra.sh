#!/bin/sh
# Runs ONCE on the user's machine, right after Flatpak downloads and
# hash-checks the .deb. The working directory is /app/extra.
#
# A .deb is an "ar" archive that contains a data.tar.* file holding the real
# program files. bsdtar (part of the runtime) can read both layers.

set -e

# 1) Pull data.tar.* out of the .deb and unpack it right away.
bsdtar -Oxf z-library.deb 'data.tar*' | bsdtar -xf -

# 2) The app lives in ./opt/Z-Library. Move it to a simpler place.
mv opt/Z-Library Z-Library

# 3) Delete everything we do not need (the .deb itself, the leftover folders).
rm -rf opt usr z-library.deb

# 4) Safety check: fail loudly if the main program is not where we expect.
test -x Z-Library/Z-Library
