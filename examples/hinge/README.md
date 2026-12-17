# Hinge

A pin in a knuckle, for the fit, requirement, limit and BOM checks.

    docker run --rm -v "$PWD/../..:/kit" -w /kit sckit-geom python examples/hinge/build.py
    ../../check --fit fit.yaml               pass: 0.4 mm drawn, 0.2 mm left at the worst printed size
    ../../check --fit fit_tight.yaml         fail: 0.2 mm drawn, nothing left once printed
    ../../check --req requirements.yaml      fails: the load row is UNKNOWN because no load result exists
    ../../check --bom holes.json bom.csv     pass; bom_short.csv fails
