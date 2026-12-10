# Bracket with a swing lever

![bracket](../../docs/bracket.png)

    ./build.sh                                   # SolidCraft headless: bracket.sc and out/*.stl
    ../../check --cad bracket.sc verify_test.json  # closed, no interference, lever sweeps 0 to 180 degrees clear
    ../../check out                              # mesh, rules, support, slicer: passes
