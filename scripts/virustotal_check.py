#!/usr/bin/env python3
"""Ask VirusTotal whether the upstream .deb is clean.

Usage:
	VT_API_KEY=... python3 -I scripts/virustotal_check.py URL SHA256

How it works:
	1. Look the file up on VirusTotal by its SHA-256 hash. This is fast and
	   needs no upload. Popular files (like Z-Library's) are usually known.
	2. If VirusTotal has never seen it, download the file (checking the hash),
	   upload it, and wait for the scan to finish.
	3. Decide:
	     clean    = no engine flags it, and enough engines looked at it
	     flagged  = at least one engine says malicious or suspicious
	     unknown  = anything else (error, quota, timeout, too few engines)

The result is written for GitHub Actions (GITHUB_OUTPUT), so the workflow
can publish automatically only when the verdict is "clean". This script
always exits 0 when it reaches a verdict: "unknown" is a verdict, not a
crash, and the workflow treats it as "ask a human".

Only the Python standard library is used, plus curl for the large upload.
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

API = os.environ.get("VT_API_BASE", "https://www.virustotal.com/api/v3")

# A scan counts only if at least this many engines actually checked the file.
MIN_ENGINES = 30

# The free API allows 4 requests a minute, so poll gently.
POLL_SECONDS = int(os.environ.get("VT_POLL_SECONDS", "30"))
POLL_TIMEOUT = int(os.environ.get("VT_POLL_TIMEOUT", str(30 * 60)))

KEY = os.environ.get("VT_API_KEY", "")


def api_get(path):
	"""GET an API path. Returns the parsed JSON, or None if VirusTotal says 404."""
	req = urllib.request.Request(
		API + path,
		headers={"x-apikey": KEY, "accept": "application/json"},
	)
	try:
		with urllib.request.urlopen(req, timeout=60) as resp:
			return json.load(resp)
	except urllib.error.HTTPError as err:
		if err.code == 404:
			return None
		raise


def count(stats):
	"""Turn VirusTotal's stats into (bad, engines_that_looked)."""
	bad = stats.get("malicious", 0) + stats.get("suspicious", 0)
	looked = bad + stats.get("undetected", 0) + stats.get("harmless", 0)
	return bad, looked


def lookup(sha):
	"""Return the stats of VirusTotal's last scan of this hash, or None."""
	data = api_get("/files/" + sha)
	if not data:
		return None
	stats = data.get("data", {}).get("attributes", {}).get("last_analysis_stats")
	return stats or None


def download(url, sha, dest):
	"""Download the upstream file and refuse it if the hash doesn't match."""
	digest = hashlib.sha256()
	req = urllib.request.Request(url, headers={"User-Agent": "zlibrary-flatpak-updater"})
	with urllib.request.urlopen(req, timeout=60) as resp, open(dest, "wb") as out:
		while True:
			chunk = resp.read(1024 * 1024)
			if not chunk:
				break
			digest.update(chunk)
			out.write(chunk)
	if digest.hexdigest() != sha:
		raise RuntimeError("downloaded file does not match the manifest's hash")


def upload(path):
	"""Upload a large file and return VirusTotal's analysis ID."""
	# Files over 32 MB must go to a one-time upload URL.
	upload_url = api_get("/files/upload_url")["data"]
	# curl handles the 200 MB multipart upload reliably. The arguments are a
	# list, so nothing here passes through a shell.
	result = subprocess.run(
		[
			"curl", "-sS", "--fail", "--max-time", "1800",
			"-H", "x-apikey: " + KEY,
			"-F", "file=@" + path,
			upload_url,
		],
		check=True, capture_output=True, text=True,
	)
	return json.loads(result.stdout)["data"]["id"]


def wait_for(analysis_id):
	"""Poll until the scan finishes. Returns its stats, or None on timeout."""
	deadline = time.monotonic() + POLL_TIMEOUT
	while time.monotonic() < deadline:
		data = api_get("/analyses/" + analysis_id)
		attrs = (data or {}).get("data", {}).get("attributes", {})
		if attrs.get("status") == "completed":
			return attrs.get("stats", {})
		time.sleep(POLL_SECONDS)
	return None


def report(verdict, sha, bad=0, looked=0, note=""):
	"""Print the result and hand it to GitHub Actions."""
	link = "https://www.virustotal.com/gui/file/" + sha
	lines = {
		"verdict": verdict,
		"bad": str(bad),
		"engines": str(looked),
		"link": link,
		"note": note,
	}
	print("VirusTotal verdict: %s (%d of %d engines flagged it) %s" % (verdict, bad, looked, note))
	print(link)
	out = os.environ.get("GITHUB_OUTPUT")
	if out:
		with open(out, "a", encoding="utf-8") as f:
			for name, value in lines.items():
				f.write("%s=%s\n" % (name, value.replace("\n", " ")))
	summary = os.environ.get("GITHUB_STEP_SUMMARY")
	if summary:
		with open(summary, "a", encoding="utf-8") as f:
			f.write("**VirusTotal: %s** - %d of %d engines flagged it. [Report](%s) %s\n" % (verdict, bad, looked, link, note))


def main():
	if len(sys.argv) != 3:
		sys.exit(__doc__)
	url, sha = sys.argv[1], sys.argv[2].lower()

	if not KEY:
		report("unknown", sha, note="VT_API_KEY is not set")
		return

	try:
		stats = lookup(sha)
		if stats is None or count(stats)[1] < MIN_ENGINES:
			print("VirusTotal has no complete scan of this file yet. Uploading it.")
			with tempfile.TemporaryDirectory() as tmp:
				path = os.path.join(tmp, "upstream.deb")
				download(url, sha, path)
				analysis_id = upload(path)
			stats = wait_for(analysis_id)
			if stats is None:
				report("unknown", sha, note="the scan did not finish in time")
				return
	except Exception as err:
		# Quota, network, unexpected reply: never guess, ask a human.
		report("unknown", sha, note="error: %s" % err)
		return

	bad, looked = count(stats)
	if bad > 0:
		report("flagged", sha, bad, looked)
	elif looked < MIN_ENGINES:
		report("unknown", sha, bad, looked, note="too few engines checked it")
	else:
		report("clean", sha, bad, looked)


if __name__ == "__main__":
	main()
