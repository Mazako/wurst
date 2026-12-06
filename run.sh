#!/bin/sh
cd "$(dirname "$0")" || exit 1
exec uv run --locked --extra audio python -m wurst "$@"
