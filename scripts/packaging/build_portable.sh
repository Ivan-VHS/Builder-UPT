#!/usr/bin/env sh
set -eu
SOURCE=${1:-.}
OUTPUT=${2:-./dist}
NAME=${3:-Builder-UPT}
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)
VERSION=${4:-$(cat "$ROOT/VERSION")}
cd "$ROOT"
python -m pytest
python -m builder_upt.cli package "$SOURCE" --output "$OUTPUT" --name "$NAME" --version "$VERSION"
printf 'Portable package created in %s\n' "$OUTPUT"
