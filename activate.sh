#!/usr/bin/env bash
# Source this file; executing it cannot modify the calling shell.
if [ -r "${XDG_CONFIG_HOME:-$HOME/.config}/termux-gui-config/env.sh" ]; then
    . "${XDG_CONFIG_HOME:-$HOME/.config}/termux-gui-config/env.sh"
else
    printf '%s\n' 'Run termux-gui-config check --repair first.' >&2
    return 1 2>/dev/null || exit 1
fi
