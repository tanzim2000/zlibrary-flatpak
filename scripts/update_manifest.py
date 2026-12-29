#!/usr/bin/env python3
"""Keep the Flatpak manifest in step with the upstream Z-Library .deb.

Commands:
	check          Look for a newer upstream version. If one exists, download
	               it, work out its SHA-256 and size, and rewrite the url,
	               sha256 and size lines in the manifest.
	version        Print the version currently written in the manifest.
	info           Print the manifest's URL and SHA-256, separated by a space.
	set URL FILE   Point the manifest at URL, using FILE (a local copy of that
	               .deb) to work out the hash and size. Handy for manual updates.

Only the Python standard library is used, so there is nothing to install.
Run it from the root of the repo: python3 -I scripts/update_manifest.py check
"""

import hashlib
import re
import sys
import urllib.error
import urllib.request

MANIFEST = "app.unofficial.ZLibrary.yml"

# Each pattern finds one line we rewrite. Each must match EXACTLY once.
URL_RE = re.compile(r"^([ \t]*url:[ \t]*)(\S+)[ \t]*$", re.M)
SHA_RE = re.compile(r"^([ \t]*sha256:[ \t]*)([0-9a-f]{64})[ \t]*$", re.M)
SIZE_RE = re.compile(r"^([ \t]*size:[ \t]*)(\d+)[ \t]*$", re.M)

# The version lives inside the file name, e.g. Z-Library_3.3.2_amd64.deb
VERSION_RE = re.compile(r"Z-Library_(\d+)\.(\d+)\.(\d+)_amd64\.deb")

# A real .deb always starts with these 8 bytes (the "ar" archive signature).
DEB_MAGIC = b"!<arch>\n"

HEADERS = {"User-Agent": "zlibrary-flatpak-updater"}


def read_manifest():
	with open(MANIFEST, encoding="utf-8") as f:
		return f.read()


def current_url():
	matches = URL_RE.findall(read_manifest())
	if len(matches) != 1:
		sys.exit("ERROR: expected exactly one 'url:' line in the manifest.")
	return matches[0][1]


def parse_version(url):
	m = VERSION_RE.search(url)
	if not m:
		sys.exit("ERROR: could not find a version in the URL: " + url)
	return tuple(int(part) for part in m.groups())


def url_for_version(url, version):
	new_name = "Z-Library_%d.%d.%d_amd64.deb" % version
	return VERSION_RE.sub(new_name, url)


def candidates(version):
	"""The three versions that could plausibly come next."""
	x, y, z = version
	return [(x, y, z + 1), (x, y + 1, 0), (x + 1, 0, 0)]


def exists(url):
	"""True if the server says the file is there, False if it says it is not."""
	for method, extra in (("HEAD", {}), ("GET", {"Range": "bytes=0-0"})):
		req = urllib.request.Request(url, method=method, headers={**HEADERS, **extra})
		try:
			with urllib.request.urlopen(req, timeout=30):
				return True
		except urllib.error.HTTPError as err:
			# S3-style servers answer 403 or 404 for files that do not exist.
			if err.code in (403, 404):
				return False
			# Some servers refuse HEAD; loop round and try a tiny GET instead.
			if err.code in (405, 501) and method == "HEAD":
				continue
			raise
	return False


def download_and_hash(url):
	"""Stream the file, returning (sha256 hex, size in bytes). Nothing is kept."""
	sha = hashlib.sha256()
	size = 0
	first = b""
	req = urllib.request.Request(url, headers=HEADERS)
	with urllib.request.urlopen(req, timeout=60) as resp:
		while True:
			chunk = resp.read(1024 * 1024)
			if not chunk:
				break
			if len(first) < len(DEB_MAGIC):
				first += chunk[: len(DEB_MAGIC) - len(first)]
			sha.update(chunk)
			size += len(chunk)
	if first != DEB_MAGIC:
		sys.exit("ERROR: the download is not a .deb file. Refusing to use it.")
	return sha.hexdigest(), size


def hash_local_file(path):
	sha = hashlib.sha256()
	size = 0
	with open(path, "rb") as f:
		first = f.read(len(DEB_MAGIC))
		if first != DEB_MAGIC:
			sys.exit("ERROR: " + path + " is not a .deb file.")
		sha.update(first)
		size += len(first)
		while True:
			chunk = f.read(1024 * 1024)
			if not chunk:
				break
			sha.update(chunk)
			size += len(chunk)
	return sha.hexdigest(), size


def write_manifest(url, sha, size):
	text = read_manifest()
	# Replace each line, checking that we changed exactly one of each.
	for regex, value in ((URL_RE, url), (SHA_RE, sha), (SIZE_RE, str(size))):
		text, count = regex.subn(lambda m: m.group(1) + value, text)
		if count != 1:
			sys.exit("ERROR: expected one match for %s, got %d." % (regex.pattern, count))
	with open(MANIFEST, "w", encoding="utf-8") as f:
		f.write(text)


def cmd_check():
	url = current_url()

	# Sanity check first. If we cannot even see the CURRENT file, we cannot
	# trust a "no update found" answer, so fail loudly instead of staying quiet.
	if not exists(url):
		sys.exit("ERROR: the current upstream URL is not reachable from here.")

	changed = False
	while True:
		found = None
		for cand in candidates(parse_version(url)):
			cand_url = url_for_version(url, cand)
			if exists(cand_url):
				found = cand_url
				break
		if not found:
			break
		print("Found newer upstream file:", found)
		url = found
		changed = True

	if not changed:
		print("Already up to date:", parse_version(url))
		return

	sha, size = download_and_hash(url)
	write_manifest(url, sha, size)
	print("Manifest updated. sha256=%s size=%d" % (sha, size))


def cmd_set(url, path):
	sha, size = hash_local_file(path)
	write_manifest(url, sha, size)
	print("Manifest updated. sha256=%s size=%d" % (sha, size))


def main():
	args = sys.argv[1:]
	if args == ["check"]:
		cmd_check()
	elif args == ["version"]:
		print("%d.%d.%d" % parse_version(current_url()))
	elif args == ["info"]:
		matches = SHA_RE.findall(read_manifest())
		if len(matches) != 1:
			sys.exit("ERROR: expected exactly one 'sha256:' line in the manifest.")
		print(current_url(), matches[0][1])
	elif len(args) == 3 and args[0] == "set":
		cmd_set(args[1], args[2])
	else:
		sys.exit(__doc__)


if __name__ == "__main__":
	main()
