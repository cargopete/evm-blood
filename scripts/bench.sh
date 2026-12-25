#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
BLOOD="${BLOOD:-$HOME/.blood/bin/blood}"
mkdir -p build
"$BLOOD" build evm.main --release -o build/evm-blood >&2
python3 -B scripts/bench.py
