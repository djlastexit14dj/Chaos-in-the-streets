#!/usr/bin/env bash
set -euo pipefail
for part in CTS-site-01.part CTS-site-02.part CTS-site-03.part; do
  test -f "$part" || { echo "Missing website upload: $part"; exit 1; }
done
cat CTS-site-01.part CTS-site-02.part CTS-site-03.part > /tmp/cts-website.zip
echo '574d7dc67c2855c415a4457abf7350a2479a8a780eef4e5429e040cc9a98e874  /tmp/cts-website.zip' | sha256sum -c -
mkdir -p public
python3 -m zipfile -e /tmp/cts-website.zip public
test -f public/index.html
test -f public/assets/audio-26.m4a
echo 'Website assembled successfully.'
python3 hub.py
