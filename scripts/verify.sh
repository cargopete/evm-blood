#!/bin/sh
# The finish gate. See verify.md.
set -eu
cd "$(dirname "$0")/.."
BLOOD="${BLOOD:-$HOME/.blood/bin/blood}"
CORE="src/u256.blood src/keccak.blood src/evm.blood src/disasm.blood src/hex.blood src/store.blood"

# The compiler refuses I/O without a clause. These greps cover the two ways round that it allows:
# a main() may provide the host to itself, and dbg() writes to stderr with no clause at all.
if grep -nE 'needs |needs\{|provide|fn main|dbg\(' $CORE; then
    echo "core purity violated" >&2
    exit 1
fi
if grep -rn "$(printf '\342\200\224')" --exclude-dir=.blood --exclude-dir=build --exclude-dir=.git .; then
    echo "em dash found" >&2
    exit 1
fi

"$BLOOD" check
"$BLOOD" lint
"$BLOOD" test
mkdir -p build
"$BLOOD" build evm.main --release -o build/evm-blood
if command -v anvil >/dev/null; then
    python3 -B scripts/diff_anvil.py
else
    echo "anvil not found: differential check skipped"
fi
