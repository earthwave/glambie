from glambie.const.regions import REGIONS, REGIONS_BY_ID, REGIONS_BY_SHORT_NAME
from dataclasses import replace
import numpy as np
import pytest


def test_get_region_by_short_name():
    region = REGIONS_BY_SHORT_NAME["ISL"]
    assert region.name == "iceland"


def test_get_region_by_id():
    region = REGIONS_BY_ID[6]
    assert region.name == "iceland"


def test_get_region_by_name():
    region = REGIONS["iceland"]
    assert region.name == "iceland"
    assert region.rgi_id == 6


@pytest.mark.parametrize("rgi", [5, 6, 7])
def test_get_adjusted_area(rgi):
    region = replace(
        REGIONS["new_zealand"],
        rgi5_area_reference_year=1990,
        rgi6_area_reference_year=2000,
        rgi7_area_reference_year=2010,
    )
    reference_year = getattr(region, f"rgi{rgi}_area_reference_year")
    # no change expected for reference year
    adjusted_area_for_reference_year = region.get_adjusted_area(
        start_date=reference_year,
        end_date=reference_year,
        rgi_area_version=rgi,
    )
    expected_result = getattr(region, f"rgi{rgi}_area")
    assert adjusted_area_for_reference_year == expected_result

    # add two years to reference year and adjust area
    adjusted_area_2_years = region.get_adjusted_area(
        start_date=reference_year,
        end_date=reference_year + 2,
        rgi_area_version=rgi,
    )
    assert (
        adjusted_area_2_years < expected_result
    )  # area should now have gotten smaller
    expected_value = (
        expected_result + 1 * (region.area_change / 100) * expected_result
    )  # calcualate expected value
    assert adjusted_area_2_years == expected_value

    # reference year +4 years is expected to have double of the change than +2 years (as adjustement is assumed linear)
    adjusted_area_4_years = region.get_adjusted_area(
        start_date=reference_year,
        end_date=reference_year + 4,
        rgi_area_version=rgi,
    )
    np.testing.assert_almost_equal(
        2 * (adjusted_area_2_years - expected_result),
        (adjusted_area_4_years - expected_result),
    )


def test_get_adjusted_area_rejects_unsupported_version():
    with pytest.raises(ValueError, match="Unsupported RGI area version"):
        REGIONS["iceland"].get_adjusted_area(2000, 2001, 8)


def test_get_adjusted_area_rejects_unavailable_reference_year():
    region = replace(REGIONS["iceland"], rgi7_area_reference_year=None)
    with pytest.raises(ValueError, match="RGI7 reference year is unavailable"):
        region.get_adjusted_area(2000, 2001, 7)
