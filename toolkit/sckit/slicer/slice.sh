#!/bin/sh
# Slice every STL in IN on each printer in WORK/printers.txt ("vendor|machine|process" per line), headless, twice:
# without supports (does it slice cleanly?) and with tree supports (what do supports cost?). Runs in sckit-slicer.
# Printers slice in parallel; parts on one printer run one after another.
# usage: slice.sh IN OUT     settings from WORK/slice.env (MATERIAL, WALLS, INFILL, LAYER)
set -e
IN=$1; OUT=$2
P=/opt/profiles
HERE=$(dirname "$0")
# shellcheck source=/dev/null  # written by sckit.check prepare
. "$IN/../slice.env"
mkdir -p "$OUT"
while IFS='|' read -r V M PROC; do
  [ -z "$M" ] && continue
  (
  tag=$(echo "$M" | tr ' .' '__')
  d="$OUT/$tag"; mkdir -p "$d/cfg"
  echo "$M" > "$d/name.txt"
  python3 "$HERE/flatten.py" "$P/$V" machine "$M" "$d/cfg/machine.json"
  fil=$(python3 "$HERE/filament.py" "$P/$V" "$M" "$MATERIAL")
  [ -z "$fil" ] && { echo "no $MATERIAL profile for $M" > "$d/error.txt"; exit 0; }
  for s in 0 1; do
    python3 "$HERE/flatten.py" "$P/$V" process "$PROC" "$d/cfg/process$s.json" wall_loops="$WALLS" \
      sparse_infill_density="$INFILL%" layer_height="$LAYER" enable_support=$s "support_type=tree(auto)" \
      "curr_bed_type=Textured PEI Plate"
  done
  python3 "$HERE/flatten.py" "$P/$V" filament "$fil" "$d/cfg/filament.json"
  for f in "$IN"/*.stl; do
    n=$(basename "$f" .stl)
    for s in 0 1; do
      o="$d/sup$s/$n"; mkdir -p "$o"
      xvfb-run -a /opt/orca/AppRun --arrange 1 --slice 0 --export-statistics \
        --load-settings "$d/cfg/machine.json;$d/cfg/process$s.json" --load-filaments "$d/cfg/filament.json" \
        --outputdir "$o" "$f" > "$o/log.txt" 2>&1 || true
    done
  done
  ) &
done < "$IN/../printers.txt"
wait
