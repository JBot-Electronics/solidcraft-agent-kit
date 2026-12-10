"""Shared fixtures: rules with the kit's defaults, and small meshes built from flat outlines."""

import pytest
import trimesh
from shapely.geometry import box

from sckit.rules import rules as load_rules


@pytest.fixture
def rules():
    """The kit's default print rules."""
    return load_rules("/")


def slab(shape, z0, h):
    """Extrude a shapely polygon from z0 up by h into a closed trimesh."""
    m = trimesh.creation.extrude_polygon(shape, h)
    m.apply_translation([0, 0, z0])
    return m


@pytest.fixture
def plate():
    """A 40 x 20 x 3 mm plate."""
    return slab(box(0, 0, 40, 20), 0, 3)
