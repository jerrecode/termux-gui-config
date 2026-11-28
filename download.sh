#!/usr/bin/env bash
set -Eeuo pipefail
destination="${1:-termux-gui-config}"
revision="${2:-}"
if [[ -e "$destination" || -L "$destination" ]]; then
    printf 'Destination exists: %s\n' "$destination" >&2
    exit 5
fi
command -v git >/dev/null 2>&1 || { printf '%s\n' 'git required.' >&2; exit 6; }
git clone -- https://github.com/jerrecode/termux-gui-config.git "$destination" || exit 4
if [[ -n "$revision" ]]; then
    git -C "$destination" checkout --detach "$revision" || exit 4
fi
git -C "$destination" rev-parse HEAD
