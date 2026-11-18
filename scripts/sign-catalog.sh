#!/usr/bin/env bash
# Sign catalog/versions.json with the VirtConsole RELEASE signing key (Ed25519, PureEdDSA over the raw bytes), the
# same key and format as scripts/sign-release.sh in the panel repository. Run ONLY on the offline signing machine.
# The private key never enters this repository.
#
#   scripts/sign-catalog.sh <priv.pem>        writes catalog/versions.json.sig and verifies it
#   scripts/sign-catalog.sh verify <pub.pem>  checks the committed signature
set -euo pipefail
cd "$(dirname "$0")/.."
f=catalog/versions.json
if [ "${1:-}" = verify ]; then
  raw=$(mktemp); base64 -d "$f.sig" > "$raw"
  openssl pkeyutl -verify -pubin -inkey "${2:?pub.pem}" -rawin -in "$f" -sigfile "$raw" && rm -f "$raw"; exit
fi
priv="${1:?usage: sign-catalog.sh <priv.pem>}"
python3 scripts/validate-catalog.py --offline "$f"
raw=$(mktemp)
openssl pkeyutl -sign -inkey "$priv" -rawin -in "$f" -out "$raw"
base64 -w0 "$raw" > "$f.sig"; echo >> "$f.sig"; rm -f "$raw"
openssl pkey -in "$priv" -pubout -out "$raw.pub"
scripts/sign-catalog.sh verify "$raw.pub"; rm -f "$raw.pub"
echo "Wrote $f.sig. Commit catalog/versions.json and catalog/versions.json.sig together and push both."
