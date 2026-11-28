#!/usr/bin/env bash
set -Eeuo pipefail
destination="${1:-termux-gui-config}"
revision="${2:-}"
if [[ -e "$destination" || -L "$destination" ]]; then
    printf 'Destination exists: %s\n' "$destination" >&2
    exit 5
fi
git clone -- https://github.com/jerrecode/termux-gui-config.git "$destination"
if [[ -n "$revision" ]]; then
    git -C "$destination" checkout --detach "$revision"
fi
git -C "$destination" rev-parse HEAD
