#!/usr/bin/env python3
"""Fetch the pinned Linux files of tools/source-lock.json into deps/linux and verify their SHA-256 digests.

Files already present with the pinned digest are kept. Usage: fetch-sources.py [--offline]
"""
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

root = Path(__file__).resolve().parents[1]
lock = json.loads((root / 'tools/source-lock.json').read_text())['linux']
deps = root / 'deps/linux'
offline = '--offline' in sys.argv[1:]

def download_verified(rel_path: str, expected_digest: str) -> bytes:
    urls = [
        f"{lock['url']}/plain/{rel_path}?h={lock['ref']}",
        f"https://raw.githubusercontent.com/gregkh/linux/{lock['commit']}/{rel_path}",
    ]
    last_err = None
    for url in urls:
        for attempt in range(2):
            try:
                request = urllib.request.Request(url, headers={'User-Agent': 'unixnu-fetch/1'})
                with urllib.request.urlopen(request, timeout=60) as response:
                    data = response.read()
                actual = hashlib.sha256(data).hexdigest()
                if actual != expected_digest:
                    raise SystemExit(f'{rel_path}: sha256 {actual}, pinned {expected_digest}')
                return data
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_err = exc
                if attempt == 0:
                    time.sleep(2)
    raise SystemExit(f'{rel_path}: failed to download from all mirrors: {last_err}')

for path, digest in lock['files'].items():
    target = deps / path
    if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
        continue
    if offline:
        raise SystemExit(f'missing or changed: {target}')
    data = download_verified(path, digest)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    print(f'fetched {path}')
print(f"Linux {lock['ref']} ({lock['commit'][:12]}): {len(lock['files'])} files verified in {deps}")
