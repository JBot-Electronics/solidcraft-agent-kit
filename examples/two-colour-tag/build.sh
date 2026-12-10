#!/bin/sh
# Make both tags: the scripts in sckit-geom (shapely), then SolidCraft headless for the 3MFs.
set -e
cd "$(dirname "$0")"
K=$(cd ../.. && pwd)
mkdir -p out
docker run --rm -v "$K:/kit:ro" -v "$(pwd):/ex" -w /ex sckit-geom python build.py /ex/out
for n in tag_bad tag_fixed; do
  sed "s#/ex/out#$(pwd)/out#g" "$n.json" > "$n.local.json"
  solidcraft-cli run "$n.local.json" --quiet --save "$n.sc"
  rm "$n.local.json"
done
echo "now: ../../check out/tag_bad.3mf (fails) and ../../check out/tag_fixed.3mf (passes)"
