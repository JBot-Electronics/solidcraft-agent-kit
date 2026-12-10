#!/bin/sh
# Build the bracket headless, save it, export the print files, then check it.
set -e
cd "$(dirname "$0")"
mkdir -p out
solidcraft-cli run build.json --quiet --save bracket.sc
solidcraft-cli run export.json --in bracket.sc --quiet --script-relative
echo "built bracket.sc and out/; now: ../../check --cad bracket.sc verify_test.json && ../../check out"
