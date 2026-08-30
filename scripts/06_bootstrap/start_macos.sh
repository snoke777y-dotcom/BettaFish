#!/usr/bin/env bash
# macOS alias for start.sh so Windows / Mac launchers sit side by side.
exec "$(cd "$(dirname "$0")" && pwd)/start.sh" "$@"
