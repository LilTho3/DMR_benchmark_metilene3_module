#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
script_path="$script_dir/$(basename "${BASH_SOURCE[0]}")"
build_dir="$script_dir/metilene3_code"
binary="$build_dir/metilene"
lock_file="$script_dir/.metilene-build.lock"

smoke_test() {
    [[ -x "$binary" ]] || return 1

    local help_output help_status
    if help_output=$("$binary" --help 2>&1); then
        help_status=0
    else
        help_status=$?
    fi

    [[ $help_status -eq 1 && "$help_output" == *"usage:"* ]]
}

build_if_needed() {
    if smoke_test; then
        echo "metilene is already built and runs on this system; skipping build."
        return
    fi

    make -C "$build_dir" clean
    make -C "$build_dir"

    if ! smoke_test; then
        echo "metilene build smoke test failed." >&2
        exit 1
    fi

    printf 'metilene build smoke test passed on %s/%s.\n' \
        "$(uname -s)" "$(uname -m)"
}

# lockf runs this script again while holding the lock on macOS.
if [[ "${1:-}" == "--_locked" ]]; then
    build_if_needed
elif command -v flock >/dev/null 2>&1; then
    # Hold the lock through checking and building so concurrent jobs serialize.
    exec 9>"$lock_file"
    flock -x 9
    build_if_needed
elif command -v lockf >/dev/null 2>&1; then
    lockf -k "$lock_file" bash "$script_path" --_locked
else
    echo "Neither flock nor lockf is available for coordinating concurrent builds." >&2
    exit 1
fi