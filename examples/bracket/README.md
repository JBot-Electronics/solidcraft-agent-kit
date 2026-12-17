# Bracket with a swing lever

![bracket](../../docs/bracket.png)

    ./build.sh                                   # SolidCraft headless: bracket.sc and out/*.stl
    ../../check --cad bracket.sc verify_test.json  # closed, no interference, lever sweeps 0 to 180 degrees clear
    ../../check out                              # mesh, rules, support, slicer: passes
    ../../check --fit fit.yaml                   # the lever keeps its running gap once printed

The pivot clearance comes from `rules/fits.yaml` (run_gap + 2 x print_allowance + measure_tol); `build.sh` passes it in.
