# Two-colour tag

| as drawn: fails | fixed: passes |
|---|---|
| ![bad](../../docs/tag_bad.png) | ![fixed](../../docs/tag_fixed.png) |

The bad tag has 0.6 mm lines 0.4 mm apart: too fine for a 0.4 mm nozzle. The fixed one spaces the lines out, then
`printable()` grows them to the 0.9 mm minimum.

    ./build.sh                     # both 3MFs (needs sckit-geom and solidcraft-cli)
    ../../check out/tag_bad.3mf    # FAIL: inlay lines and gaps under the rules
    ../../check out/tag_fixed.3mf  # pass
