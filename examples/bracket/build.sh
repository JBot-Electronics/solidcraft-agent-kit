#!/bin/sh
# Build the bracket headless, save it, export the print files, then check it.
# The pivot clearance per side comes from rules/fits.yaml: run_gap + 2 x print_allowance + measure_tol.
set -e
cd "$(dirname "$0")"
K=$(cd ../.. && pwd)
mkdir -p out
CLEAR=$(docker run --rm -v "$K:/kit:ro" sckit-geom python -c \
  "from sckit.rules import fits; f = fits(); print(round(f['run_gap'] + 2 * f['print_allowance'] + f['measure_tol'], 3))")
solidcraft-cli run build.json --quiet --param "RunClear=$CLEAR mm" --save bracket.sc
solidcraft-cli run export.json --in bracket.sc --quiet --script-relative
echo "built bracket.sc and out/ (pivot clearance $CLEAR mm per side); now: ../../check --cad bracket.sc verify_test.json && ../../check out"
