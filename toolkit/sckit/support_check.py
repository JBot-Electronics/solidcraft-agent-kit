"""No floating parts.

Cut the print into layers and find every island that starts in mid-air, with nothing in the
layer under it. Such an island prints on nothing and needs support (or a change of shape or orientation).

Bridges are fine: a bridge's layer is joined to the walls it spans, so it is not an island of its own.
"""

from .mesh import drop_to_bed, layers

TINY = 0.05  # mm2: overlap under this counts as none


def floating(meshes, layer=0.2):
    """[(z, area mm2)] of islands with nothing under them (the first layer excepted)."""
    out, prev = [], None
    for i, (z, s) in enumerate(layers(drop_to_bed(meshes), layer)):
        if s is None:
            prev = None
            continue
        if i > 0:
            for p in getattr(s, "geoms", [s]):
                if p.area > TINY and (prev is None or p.intersection(prev).area < TINY):
                    out.append((round(z, 2), round(p.area, 2)))
        prev = s
    return out


def check(meshes, rules):
    """Return {"floating": count, "problems": [...]} for meshes in print orientation."""
    f = floating(meshes, rules["layer_mm"])
    starts = [f"z {z} ({a} mm2)" for z, a in f]
    return {
        "floating": len(f),
        "problems": [f"{len(f)} island(s) start in mid-air: {', '.join(starts[:4])}"] if f else [],
    }
