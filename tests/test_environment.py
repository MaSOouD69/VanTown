"""Check approved geospatial dependencies using synthetic coordinates, not locations."""

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point


def test_geospatial_stack_and_local_metre_projection():
    # Arbitrary test points, never published or represented as loading locations.
    frame = gpd.GeoDataFrame(pd.DataFrame({"synthetic": [True, True]}),
                            geometry=[Point(-123, 49), Point(-122.999, 49)], crs="EPSG:4326")
    projected = frame.to_crs("EPSG:26910")
    separation_m = projected.geometry.iloc[0].distance(projected.geometry.iloc[1])
    assert 60 < separation_m < 90
    restored = projected.to_crs("EPSG:4326")
    assert restored.geometry.iloc[1].x == pytest.approx(-122.999, abs=1e-7)
    assert restored.geometry.iloc[1].y == pytest.approx(49, abs=1e-7)
