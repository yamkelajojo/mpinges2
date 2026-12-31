#!/usr/bin/env bash
#
# Build the optional native acceleration libraries.
#
# The Python bindings (app/services/payment_checksum.py,
# app/services/pep_distance.py) load these shared objects when they are present
# and transparently fall back to pure-Python implementations when they are not.
# Nothing in the application requires them, so they are gitignored build
# artefacts rather than committed binaries.
#
# Usage:
#   tools/build_native.sh          # build everything that can be built
#   tools/build_native.sh --clean  # remove the built artefacts
#
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

CC_BIN="${CC:-cc}"
CFLAGS="${CFLAGS:--O2 -fPIC -shared}"

if [[ "${1:-}" == "--clean" ]]; then
    echo "Removing built shared objects..."
    find csrc -name '*.so' -type f -print -delete
    if command -v cargo >/dev/null 2>&1; then
        (cd rust/pep_distance && cargo clean) || true
    fi
    echo "Done."
    exit 0
fi

if ! command -v "$CC_BIN" >/dev/null 2>&1; then
    echo "error: no C compiler found (set CC=...)" >&2
    exit 1
fi

failures=0

build_c() {
    local name="$1"
    local src="csrc/${name}/src/${name}.c"
    local inc="csrc/${name}/include"
    local out="csrc/${name}/lib${name}.so"

    if [[ ! -f "$src" ]]; then
        echo "  ! skipping ${name}: ${src} not found" >&2
        failures=$((failures + 1))
        return 0
    fi

    echo "  building ${out}"
    # shellcheck disable=SC2086
    if "$CC_BIN" $CFLAGS -I"$inc" -o "$out" "$src" -lm; then
        echo "  ok   ${out}"
    else
        echo "  ! failed to build ${out}" >&2
        failures=$((failures + 1))
    fi
    return 0
}

echo "Building native libraries (optional — pure-Python fallbacks exist)..."

build_c "payment_checksum"
build_c "pep_distance"

if command -v cargo >/dev/null 2>&1; then
    echo "  building rust/pep_distance (cdylib)"
    if ! (cd rust/pep_distance && cargo build --release); then
        echo "  ! rust build failed; the C library is used instead" >&2
        failures=$((failures + 1))
    fi
else
    echo "  skipping rust/pep_distance: cargo not installed"
fi

if [[ "$failures" -gt 0 ]]; then
    echo "Done with ${failures} failure(s); the pure-Python fallbacks remain available." >&2
    exit 1
fi

echo "Done. Built artefacts are gitignored; delete them to force the pure-Python path."
