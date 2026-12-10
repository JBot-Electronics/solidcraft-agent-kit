# Geometry checks: Python with shapely, trimesh and friends, plus pytest and ruff for the toolkit's own tests.
FROM python:3.12-slim
RUN pip install --no-cache-dir shapely numpy trimesh rtree scipy networkx lxml pyyaml fonttools pytest ruff mypy types-PyYAML mapbox-earcut
ENV PYTHONPATH=/kit/toolkit PYTHONDONTWRITEBYTECODE=1
WORKDIR /w
