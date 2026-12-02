#!/usr/bin/env bash
# Signs index.json (Ed25519, as Kode checks it) into index.json.sig and checks
# the signature against index.pub, the key Kode is built with.
# Usage: tools/sign.sh PRIVATE_KEY.pem [OUT_DIR]
set -euo pipefail
key=$1
out=${2:-.}
root=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$out"
[[ "$out/index.json" -ef "$root/index.json" ]] || cp "$root/index.json" "$out/index.json"
openssl pkeyutl -sign -rawin -inkey "$key" -in "$out/index.json" | base64 | tr -d '\n' > "$out/index.json.sig"
# The public half as Kode has it: the last 32 bytes of the DER key.
public=$(openssl pkey -in "$key" -pubout -outform DER | tail -c 32 | base64)
if [[ "$public" != "$(tr -d '\n' < "$root/index.pub")" ]]; then
    echo "The key is not the one index.pub names." >&2
    exit 1
fi
echo "Signed $out/index.json"
