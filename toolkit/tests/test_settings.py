"""Unit tests for the print settings sheet."""

import pytest

from sckit import settings


def test_part_refuses_unknown_keys():
    with pytest.raises(KeyError):
        settings.part(colour="red")


def test_write_sheet(tmp_path):
    sheet = {"Tag": settings.part(colours=settings.inlay_colours(("white", "#ffffff"), [("black", "#000000")], 3, 1))}
    md = settings.write(tmp_path, "Tag", sheet).read_text()
    assert "pause at 2" in md and (tmp_path / "print_settings.json").exists()
