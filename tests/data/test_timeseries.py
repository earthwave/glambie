import pandas as pd
import pytest
import numpy as np
import os
from dataclasses import replace

from glambie.const.data_groups import GLAMBIE_DATA_GROUPS
from glambie.const.regions import REGIONS
from glambie.data.timeseries import Timeseries
from glambie.data.timeseries import TimeseriesData
from glambie.const import constants
from glambie.const.density_uncertainty import get_density_uncertainty_over_survey_period
from glambie.util.mass_height_conversions import meters_to_meters_water_equivalent
from glambie.util.mass_height_conversions import meters_water_equivalent_to_gigatonnes


@pytest.fixture
def example_timeseries():
    ts = Timeseries(
        rgi_version=6,
        unit="m",
        data_group=GLAMBIE_DATA_GROUPS["demdiff"],
        data_filepath=os.path.join(
            "tests", "test_data", "datastore", "central_asia_demdiff_sharks.csv"
        ),
        additional_metadata={"toves": "slithy", "mome raths": "outgrabe"},
        uncertainty_level=95
    )
    return ts


@pytest.fixture
def example_timeseries_ingested():
    data = TimeseriesData(
        start_dates=[2010.1, 2010.2],
        end_dates=[2010.2, 2010.3],
        changes=np.array([2.0, 5.0]),
        errors=np.array([1.0, 1.2]),
        glacier_area_reference=np.array([10000, 10000]),
        glacier_area_observed=np.array([10000, 10000]),
        hydrological_correction_value=None,
        remarks=np.array(["thunder", "lightning"]),
    )
    ts = Timeseries(
        rgi_version=6,
        unit="m",
        data_group=GLAMBIE_DATA_GROUPS["demdiff"],
        data=data,
        region=REGIONS["iceland"],
    )
    return ts


def test_save_as_csv(tmp_path, example_timeseries_ingested):
    out_csv_path = os.path.join(tmp_path, "out_csv_test.csv")
    example_timeseries_ingested.save_data_as_csv(out_csv_path)
    assert os.path.exists(out_csv_path)
    df = pd.read_csv(out_csv_path)
    # remove all columns without data
    expected_df = example_timeseries_ingested.data.as_dataframe().dropna(
        how="all", axis=1
    )
    # check data read from CSV is same as TimeseriesData
    pd.testing.assert_frame_equal(df, expected_df, check_dtype=False)


def test_data_ingestion(example_timeseries_ingested):
    assert example_timeseries_ingested.data.start_dates is not None
    assert example_timeseries_ingested.is_data_loaded


def test_timeseries_data_class_can_be_instantiated(example_timeseries):
    assert example_timeseries is not None


def test_min_t_startdate(example_timeseries_ingested):
    assert example_timeseries_ingested.data.min_start_date == 2010.1


def test_min_t_enddate(example_timeseries_ingested):
    assert example_timeseries_ingested.data.min_end_date == 2010.2


def test_max_t_startdate(example_timeseries_ingested):
    assert example_timeseries_ingested.data.max_start_date == 2010.2


def test_max_t_enddate(example_timeseries_ingested):
    assert example_timeseries_ingested.data.max_end_date == 2010.3


def test_min_change_value(example_timeseries_ingested):
    assert example_timeseries_ingested.data.min_change_value == 2.0


def test_max_change_value(example_timeseries_ingested):
    assert example_timeseries_ingested.data.max_change_value == 5.0


def test_min_temporal_resolution(example_timeseries_ingested):
    assert example_timeseries_ingested.data.min_temporal_resolution == 0.1


def test_max_temporal_resolution(example_timeseries_ingested):
    assert example_timeseries_ingested.data.max_temporal_resolution == 0.1


def test_data_as_dataframe(example_timeseries_ingested):
    df = example_timeseries_ingested.data.as_dataframe()
    assert df.shape == (2, 8)


def test_metadata_as_dataframe(example_timeseries):
    df = example_timeseries.metadata_as_dataframe()
    assert df["data_group"].iloc[0] == "demdiff"
    assert df["uncertainty_level"].iloc[0] == 95
    assert df.shape[0] == 1


def test_timeseries_load_data(example_timeseries):
    example_timeseries.load_data()
    assert example_timeseries.data.start_dates is not None
    assert example_timeseries.is_data_loaded


def test_timeseries_data_load_glambie1_schema():
    data = TimeseriesData(
        start_dates=[2010.1],
        end_dates=[2010.2],
        changes=[1.0],
        errors=[0.1],
    )

    assert data.schema_version == "glambie1"


def test_timeseries_load_glambie2_schema(tmp_path):
    csv_path = tmp_path / "glambie2_timeseries.csv"
    pd.DataFrame(
        {
            "start_date_fractional": [2010.1],
            "end_date_fractional": [2010.2],
            "glacier_change_observed": [1.0],
            "glacier_change_uncertainty": [0.1],
            "unit": ["m"],
            "glacier_area_reference_start": [10000.0],
            "glacier_area_reference_end": [10050.0],
            "observational_coverage_percentage": [95.0],
            "remarks": ["look how easy it is to load glambie-2 data"],
        }
    ).to_csv(csv_path, index=False)

    timeseries = Timeseries(
        data_filepath=str(csv_path),
        data_group=GLAMBIE_DATA_GROUPS["demdiff"],
        region=REGIONS["iceland"],
    )

    loaded_data = timeseries.load_data()

    assert loaded_data.schema_version == "glambie2"
    assert loaded_data.glacier_area_reference_start is not None
    assert loaded_data.glacier_area_reference_end is not None
    assert loaded_data.observational_coverage_percentage is not None

    df = loaded_data.as_dataframe()
    assert "glacier_area_reference_start" in df.columns
    assert "glacier_area_reference_end" in df.columns
    assert "observational_coverage_percentage" in df.columns


def test_is_cumulative_valid(example_timeseries_ingested):
    # example timeseries is valid
    assert example_timeseries_ingested.data.is_cumulative_valid()

    # case 1: gaps in timeseries, should result in False
    example_timeseries_ingested.data.start_dates = [2010.1, 2010.2]
    example_timeseries_ingested.data.end_dates = [2010.17, 2010.3]
    assert not example_timeseries_ingested.data.is_cumulative_valid()

    # case 2: overlapping timeseries, should result in False
    example_timeseries_ingested.data.start_dates = [2010.1, 2010.2]
    example_timeseries_ingested.data.end_dates = [2010.3, 2010.5]
    assert not example_timeseries_ingested.data.is_cumulative_valid()


def test_as_cumulative_timeseries(example_timeseries_ingested):
    df_cumulative = example_timeseries_ingested.data.as_cumulative_timeseries()
    pd.testing.assert_series_equal(
        df_cumulative["dates"], pd.Series([2010.1, 2010.2, 2010.3], name="dates")
    )
    pd.testing.assert_series_equal(
        df_cumulative["changes"], pd.Series([0, 2.0, 7.0], name="changes")
    )


def test_as_cumulative_timeseries_zero_at_date():
    changes = np.array([1.0, 2.0, 3.0])
    errors = np.array([0.1, 0.2, 0.3])
    timeseries = Timeseries(
        data=TimeseriesData(
            start_dates=np.array([2000.0, 2001.0, 2002.0]),
            end_dates=np.array([2001.0, 2002.0, 2003.0]),
            changes=changes,
            errors=errors,
        ),
        unit="Gt",
        uncertainty_level=95,
    )

    cumulative = timeseries.data.as_cumulative_timeseries(zero_at_date=2002.0)

    np.testing.assert_array_equal(timeseries.data.changes, np.array([1.0, 2.0, 3.0]))
    np.testing.assert_array_equal(timeseries.data.errors, np.array([0.1, 0.2, 0.3]))
    np.testing.assert_array_equal(
        cumulative["changes"], np.array([-3.0, -2.0, 0.0, 3.0])
    )


def test_as_cumulative_timeseries_zero_at_gap_end_date():
    changes = np.array([1.0, 2.0, 3.0])
    errors = np.array([0.1, 0.2, 0.3])
    timeseries = TimeseriesData(
        start_dates=np.array([2000.0, 2001.0, 2003.0]),
        end_dates=np.array([2001.0, 2002.0, 2004.0]),
        changes=changes,
        errors=errors,
    )

    cumulative = timeseries.as_cumulative_timeseries(zero_at_date=2003.0)

    np.testing.assert_array_equal(timeseries.changes, changes)
    np.testing.assert_array_equal(timeseries.errors, errors)
    np.testing.assert_allclose(
        cumulative["changes"],
        np.array([-3.0, -2.0, 0.0, np.nan, 0.0, 3.0]),
        equal_nan=True,
    )


def test_as_cumulative_timeseries_with_gaps(example_timeseries_ingested):
    example_timeseries_ingested.data.start_dates = [2010, 2011, 2013]
    example_timeseries_ingested.data.end_dates = [2011, 2012, 2014]
    example_timeseries_ingested.data.changes = [1, 1, 1]
    example_timeseries_ingested.data.errors = [0.1, 0.2, 0.05]
    cumulative_df = example_timeseries_ingested.data.as_cumulative_timeseries()

    expected_dates = [2010, 2011, 2012, 2013, 2013, 2014]
    expected_changes = [0, 1, 2, np.nan, 2, 3]
    # should be plus 2 long as we add an additional two rows for the gap and + 1 as it is cumulative
    assert len(cumulative_df.errors) == len(example_timeseries_ingested.data.errors) + 3
    # use np.allclose to handle nan values in arrays
    assert np.allclose(list(cumulative_df["dates"]), expected_dates, equal_nan=True)
    assert np.allclose(list(cumulative_df["changes"]), expected_changes, equal_nan=True)


def test_convert_timeseries_to_unit_mwe_from_m(example_timeseries_ingested):
    density_of_water = 997
    density_of_ice = 850
    converted_timeseries = example_timeseries_ingested.convert_timeseries_to_unit_mwe(
        rgi_area_version=7,
        density_of_water=density_of_water,
        density_of_ice=density_of_ice,
    )
    assert converted_timeseries.unit == "mwe"
    assert example_timeseries_ingested.unit == "m"
    assert not np.array_equal(
        converted_timeseries.data.changes, example_timeseries_ingested.data.changes
    )
    expected_converted_changes = (
        example_timeseries_ingested.data.changes / density_of_water * density_of_ice
    )
    assert np.array_equal(converted_timeseries.data.changes, expected_converted_changes)


def test_convert_timeseries_to_unit_mwe_from_gt(example_timeseries_ingested):
    density_of_water = 997
    example_timeseries_ingested.unit = "gt"
    converted_timeseries = example_timeseries_ingested.convert_timeseries_to_unit_mwe(
        density_of_water=density_of_water, rgi_area_version=7
    )
    assert example_timeseries_ingested.unit == "gt"
    assert not np.array_equal(
        converted_timeseries.data.changes, example_timeseries_ingested.data.changes
    )
    assert not np.array_equal(
        converted_timeseries.data.errors, example_timeseries_ingested.data.errors
    )
    expected_converted_changes = (1e6 * example_timeseries_ingested.data.changes) / (
        example_timeseries_ingested.region.rgi6_area * density_of_water
    )
    assert np.array_equal(converted_timeseries.data.changes, expected_converted_changes)


def test_convert_timeseries_to_unit_mwe_from_gt_and_back(example_timeseries_ingested):
    density_of_water = 997
    example_timeseries_ingested.unit = "gt"
    converted_timeseries_mwe = (
        example_timeseries_ingested.convert_timeseries_to_unit_mwe(
            density_of_water=density_of_water, rgi_area_version=7
        )
    )
    converted_timeseries_gt = converted_timeseries_mwe.convert_timeseries_to_unit_gt(
        density_of_water=density_of_water, rgi_area_version=7
    )
    assert not np.array_equal(
        converted_timeseries_mwe.data.changes, example_timeseries_ingested.data.changes
    )
    # allclose due to floating points
    assert np.allclose(
        converted_timeseries_gt.data.changes, example_timeseries_ingested.data.changes
    )
    assert np.allclose(
        converted_timeseries_gt.data.errors, example_timeseries_ingested.data.errors
    )


def test_convert_timeseries_to_unit_mwe_no_conversion_when_already_in_mwe(
    example_timeseries_ingested,
):
    example_timeseries_ingested.unit = "mwe"
    converted_timeseries = example_timeseries_ingested.convert_timeseries_to_unit_mwe(
        rgi_area_version=7
    )
    assert np.array_equal(
        converted_timeseries.data.changes, example_timeseries_ingested.data.changes
    )


def test_convert_timeseries_to_unit_test_uncertainties(example_timeseries_ingested):
    density_of_water = 997
    density_of_ice = 850
    converted_timeseries = example_timeseries_ingested.convert_timeseries_to_unit_mwe(
        rgi_area_version=7,
        density_of_water=density_of_water,
        density_of_ice=density_of_ice,
    )
    assert not np.array_equal(
        converted_timeseries.data.errors, example_timeseries_ingested.data.errors
    )
    #
    df = example_timeseries_ingested.data.as_dataframe()
    changes_mwe = np.array(
        meters_to_meters_water_equivalent(
            df.changes, density_of_water=density_of_water, density_of_ice=density_of_ice
        )
    )
    errors_mw = np.array(
        meters_to_meters_water_equivalent(
            df.errors, density_of_water=density_of_water, density_of_ice=density_of_ice
        )
    )
    density_unc = get_density_uncertainty_over_survey_period(0.1)  # over one month
    expected_errors_mwe_with_density_error = (
        np.abs(changes_mwe)
        * ((errors_mw / changes_mwe) ** 2 + (density_unc / density_of_ice) ** 2) ** 0.5
    )
    assert np.array_equal(
        converted_timeseries.data.errors, expected_errors_mwe_with_density_error
    )


def test_convert_timeseries_to_unit_gt_no_area_change_rate(example_timeseries_ingested):
    example_timeseries_ingested.unit = "mwe"
    example_timeseries_ingested.region = REGIONS["iceland"]
    converted_timeseries = example_timeseries_ingested.convert_timeseries_to_unit_gt(
        rgi_area_version=7
    )
    assert str.lower(converted_timeseries.unit) == "gt"
    assert example_timeseries_ingested.unit == "mwe"
    assert not np.array_equal(
        converted_timeseries.data.changes, example_timeseries_ingested.data.changes
    )
    area = example_timeseries_ingested.region.rgi6_area
    expected_converted_changes = (
        example_timeseries_ingested.data.changes * 997 * (area / 1e6)
    )
    assert np.array_equal(converted_timeseries.data.changes, expected_converted_changes)


def test_timeseries_is_monthly_grid(example_timeseries_ingested):
    assert not example_timeseries_ingested.timeseries_is_monthly_grid()
    example_timeseries_ingested.data.start_dates = [2010, 2010 + 1 / 12]
    example_timeseries_ingested.data.end_dates = [2010 + 1 / 12, 2010 + 2 / 12]
    assert example_timeseries_ingested.timeseries_is_monthly_grid()


def test_convert_timeseries_to_monthly_grid(example_timeseries_ingested):
    # 1) the case where we are resampling since it is monthly resolution
    example_timeseries_converted = (
        example_timeseries_ingested.convert_timeseries_to_monthly_grid()
    )
    assert example_timeseries_converted.timeseries_is_monthly_grid()
    assert not np.array_equal(
        example_timeseries_ingested.data.changes,
        example_timeseries_converted.data.changes,
    )
    assert (
        example_timeseries_ingested.data.changes.sum()
        == example_timeseries_converted.data.changes.sum()
    )
    # 2) the case where we are shifting since it is less high
    example_timeseries_ingested.data.start_dates = [2010.1, 2011.1]
    example_timeseries_ingested.data.end_dates = [2011.1, 2012.1]
    example_timeseries_converted2 = (
        example_timeseries_ingested.convert_timeseries_to_monthly_grid()
    )
    assert not np.array_equal(
        example_timeseries_ingested.data.start_dates,
        example_timeseries_converted2.data.start_dates,
    )
    assert not np.array_equal(
        example_timeseries_ingested.data.end_dates,
        example_timeseries_converted2.data.end_dates,
    )
    # changes should still be the same as it was shifted
    assert np.array_equal(
        example_timeseries_ingested.data.changes,
        example_timeseries_converted2.data.changes,
    )
    assert np.array_equal(
        example_timeseries_converted2.data.start_dates,
        np.array([2010 + 1 / 12, 2011 + 1 / 12]),
    )
    assert np.array_equal(
        example_timeseries_converted2.data.end_dates,
        np.array([2011 + 1 / 12, 2012 + 1 / 12]),
    )


def test_convert_timeseries_to_annual_trends_down_sampling(example_timeseries_ingested):
    # we are resampling since it is monthly resolution
    example_timeseries_ingested.data.start_dates = np.linspace(2010, 2011, 13)[:-1]
    example_timeseries_ingested.data.end_dates = np.linspace(2010, 2011, 13)[1:]
    example_timeseries_ingested.data.changes = np.linspace(1, 11, 12)
    example_timeseries_ingested.data.errors = np.linspace(1, 2, 12)
    assert not example_timeseries_ingested.timeseries_is_annual_grid()
    example_timeseries_converted = (
        example_timeseries_ingested.convert_timeseries_to_annual_trends()
    )
    assert example_timeseries_converted.timeseries_is_annual_grid()
    assert len(example_timeseries_converted.data.changes) == 1
    assert (
        example_timeseries_converted.data.changes[0]
        == example_timeseries_ingested.data.changes.sum()
    )

    # add one more month and check it's still the same
    np.append(example_timeseries_ingested.data.start_dates, 2011)
    np.append(example_timeseries_ingested.data.end_dates, 2011 + 1 / 12)
    np.append(example_timeseries_ingested.data.changes, 5)
    np.append(example_timeseries_ingested.data.errors, 2.1)
    example_timeseries_converted2 = (
        example_timeseries_ingested.convert_timeseries_to_annual_trends()
    )
    # should be the same now, and last element is ignored as its not a full year
    assert np.array_equal(
        example_timeseries_converted.data.changes,
        example_timeseries_converted2.data.changes,
    )
    assert np.array_equal(
        example_timeseries_converted.data.errors,
        example_timeseries_converted2.data.errors,
    )
    assert np.array_equal(
        example_timeseries_converted.data.start_dates,
        example_timeseries_converted2.data.start_dates,
    )

    # now we pop 2 elements and should get back no result as not a full year anymore
    example_timeseries_ingested.data.start_dates = (
        example_timeseries_ingested.data.start_dates[:-2]
    )
    example_timeseries_ingested.data.end_dates = (
        example_timeseries_ingested.data.end_dates[:-2]
    )
    example_timeseries_ingested.data.changes = example_timeseries_ingested.data.changes[
        :-2
    ]
    example_timeseries_ingested.data.errors = example_timeseries_ingested.data.errors[
        :-2
    ]
    example_timeseries_converted2 = (
        example_timeseries_ingested.convert_timeseries_to_annual_trends()
    )
    assert example_timeseries_converted2.timeseries_is_annual_grid()
    assert len(example_timeseries_converted2.data.changes) == 0
    assert len(example_timeseries_converted2.data.errors) == 0


def test_convert_timeseries_to_annual_trends_down_sampling_errors(
    example_timeseries_ingested,
):
    # we are resampling since it is monthly resolution
    example_timeseries_ingested.data.start_dates = np.linspace(2010, 2011, 13)[:-1]
    example_timeseries_ingested.data.end_dates = np.linspace(2010, 2011, 13)[1:]
    example_timeseries_ingested.data.changes = np.linspace(1, 11, 12)
    example_timeseries_ingested.data.errors = np.linspace(1, 2, 12)
    example_timeseries_converted = (
        example_timeseries_ingested.convert_timeseries_to_annual_trends()
    )
    assert len(example_timeseries_converted.data.errors) == 1
    assert example_timeseries_converted.data.errors[0] == np.sqrt(
        np.nansum(example_timeseries_ingested.data.errors**2)
    ) / len(example_timeseries_ingested.data.errors)


def test_convert_timeseries_to_annual_trends_down_sampling_glaciological_year(
    example_timeseries_ingested,
):
    # we are resampling since it is monthly resolution
    example_timeseries_ingested.region = REGIONS["iceland"]
    example_timeseries_ingested.region.glaciological_year_start = 0.75
    example_timeseries_ingested.data.start_dates = np.linspace(2010.75, 2011.75, 13)[
        :-1
    ]
    example_timeseries_ingested.data.end_dates = np.linspace(2010.75, 2011.75, 13)[1:]
    example_timeseries_ingested.data.changes = np.linspace(1, 11, 12)
    example_timeseries_ingested.data.errors = np.linspace(1, 2, 12)
    assert not example_timeseries_ingested.timeseries_is_annual_grid(
        year_type=constants.YearType.GLACIOLOGICAL
    )
    example_timeseries_converted = (
        example_timeseries_ingested.convert_timeseries_to_annual_trends(
            year_type=constants.YearType.GLACIOLOGICAL
        )
    )
    assert example_timeseries_converted.timeseries_is_annual_grid(
        year_type=constants.YearType.GLACIOLOGICAL
    )
    assert len(example_timeseries_converted.data.changes) == 1
    assert (
        example_timeseries_converted.data.changes[0]
        == example_timeseries_ingested.data.changes.sum()
    )


def test_convert_timeseries_to_annual_trends_up_sampling(example_timeseries_ingested):
    # we are resampling since it is monthly resolution
    example_timeseries_ingested.data.start_dates = np.array([2010.0])
    example_timeseries_ingested.data.end_dates = np.array([2015.0])
    example_timeseries_ingested.data.changes = np.array([5.0])
    example_timeseries_ingested.data.errors = np.array([1.0])
    example_timeseries_ingested.data.glacier_area_reference = None
    example_timeseries_ingested.data.glacier_area_observed = None
    example_timeseries_ingested.data.remarks = np.array(["wibble"])

    example_timeseries_converted = (
        example_timeseries_ingested.convert_timeseries_to_annual_trends()
    )
    assert example_timeseries_converted.timeseries_is_annual_grid()
    assert len(example_timeseries_converted.data.changes) == 5
    assert np.array_equal(
        example_timeseries_converted.data.start_dates, np.linspace(2010, 2014, 5)
    )
    assert np.array_equal(
        example_timeseries_converted.data.end_dates, np.linspace(2011, 2015, 5)
    )
    assert (
        example_timeseries_converted.data.changes.sum()
        == example_timeseries_ingested.data.changes.sum()
    )
    assert np.array_equal(
        example_timeseries_converted.data.changes, np.linspace(1, 1, 5)
    )
    assert np.array_equal(
        example_timeseries_converted.data.errors, np.linspace(0.2, 0.2, 5)
    )


def test_convert_timeseries_to_annual_trends_up_sampling_throws_exception(
    example_timeseries_ingested,
):
    # we are resampling since it is monthly resolution
    example_timeseries_ingested.data.start_dates = np.array(
        [2010.1]
    )  # not in annual grid
    example_timeseries_ingested.data.end_dates = np.array([2015.0])
    example_timeseries_ingested.data.changes = np.array([5.0])
    assert not example_timeseries_ingested.timeseries_is_annual_grid()
    with pytest.raises(
        ValueError,
        match=r"Timeseries needs to be converted to monthly grid before performing this operation.",
    ):
        example_timeseries_ingested.convert_timeseries_to_annual_trends()


def test_convert_timeseries_to_annual_trends_up_annual_should_return_same_as_input(
    example_timeseries_ingested,
):
    example_timeseries_ingested.region = REGIONS["iceland"]
    example_timeseries_ingested.region.glaciological_year_start = 0.75
    example_timeseries_ingested.data.start_dates = np.linspace(2010.75, 2015.75, 6)
    example_timeseries_ingested.data.end_dates = np.linspace(2011.75, 2016.75, 6)
    example_timeseries_ingested.data.changes = np.linspace(1, 6, 6)
    example_timeseries_ingested.data.errors = np.linspace(1, 2, 6)
    assert example_timeseries_ingested.timeseries_is_annual_grid(
        year_type=constants.YearType.GLACIOLOGICAL
    )
    example_timeseries_converted = (
        example_timeseries_ingested.convert_timeseries_to_annual_trends(
            year_type=constants.YearType.GLACIOLOGICAL
        )
    )
    assert example_timeseries_converted.timeseries_is_annual_grid(
        year_type=constants.YearType.GLACIOLOGICAL
    )
    assert np.array_equal(
        example_timeseries_converted.data.start_dates,
        example_timeseries_ingested.data.start_dates,
    )
    assert np.array_equal(
        example_timeseries_converted.data.end_dates,
        example_timeseries_ingested.data.end_dates,
    )
    assert np.array_equal(
        example_timeseries_converted.data.changes,
        example_timeseries_ingested.data.changes,
    )


def test_timeseries_is_annual_grid(example_timeseries_ingested):
    assert not example_timeseries_ingested.timeseries_is_annual_grid(
        year_type=constants.YearType.CALENDAR
    )
    example_timeseries_ingested.data.start_dates = [2010, 2011]
    example_timeseries_ingested.data.end_dates = [2011, 2012]
    assert example_timeseries_ingested.timeseries_is_annual_grid(
        year_type=constants.YearType.CALENDAR
    )
    example_timeseries_ingested.data.end_dates = [2011, 2012.1]
    assert not example_timeseries_ingested.timeseries_is_annual_grid(
        year_type=constants.YearType.CALENDAR
    )


def test_timeseries_is_annual_grid_glaciological_year(example_timeseries_ingested):
    example_timeseries_ingested.region = REGIONS["iceland"]
    example_timeseries_ingested.region.glaciological_year_start = 0.75
    assert not example_timeseries_ingested.timeseries_is_annual_grid(
        year_type=constants.YearType.GLACIOLOGICAL
    )
    example_timeseries_ingested.data.start_dates = [2010.75, 2011.75]
    example_timeseries_ingested.data.end_dates = [2011.75, 2012.75]
    assert example_timeseries_ingested.timeseries_is_annual_grid(
        year_type=constants.YearType.GLACIOLOGICAL
    )
    example_timeseries_ingested.data.end_dates = [2011.75, 2012.76]
    assert not example_timeseries_ingested.timeseries_is_annual_grid(
        year_type=constants.YearType.GLACIOLOGICAL
    )


def test_convert_timeseries_to_longterm_trend(example_timeseries_ingested):
    example_timeseries_converted = (
        example_timeseries_ingested.convert_timeseries_to_longterm_trend()
    )
    assert len(example_timeseries_converted.data.changes) == 1
    assert np.array_equal(
        example_timeseries_converted.data.changes,
        np.array([example_timeseries_ingested.data.changes.sum()]),
    )
    assert np.array_equal(
        example_timeseries_converted.data.start_dates,
        np.array([example_timeseries_ingested.data.start_dates[0]]),
    )
    assert np.array_equal(
        example_timeseries_converted.data.end_dates,
        np.array([example_timeseries_ingested.data.end_dates[1]]),
    )


def test_convert_timeseries_to_longterm_trend_errors(example_timeseries_ingested):
    example_timeseries_converted = (
        example_timeseries_ingested.convert_timeseries_to_longterm_trend()
    )
    assert len(example_timeseries_converted.data.changes) == 1
    assert np.array_equal(
        example_timeseries_converted.data.changes,
        np.array([example_timeseries_ingested.data.changes.sum()]),
    )
    assert np.array_equal(
        example_timeseries_converted.data.errors,
        np.array(
            [
                np.sqrt(np.nansum(example_timeseries_ingested.data.errors**2))
                / len(example_timeseries_ingested.data.errors)
            ]
        ),
    )


def test_apply_area_change(example_timeseries_ingested):
    timeseries_area_change = example_timeseries_ingested.apply_or_remove_area_change(
        rgi_area_version=7, area_change_operation="apply", area_change_type="static"
    )
    assert not np.array_equal(
        example_timeseries_ingested.data.changes,
        np.array(timeseries_area_change.data.changes),
    )
    assert timeseries_area_change.data.changes[-1] > 5.0
    assert timeseries_area_change.area_change_applied


@pytest.mark.parametrize(("rgi", "reference_year"), [(5, 1990), (6, 2000), (7, 2010)])
def test_apply_area_change_uses_version_reference_year(
    example_timeseries_ingested, rgi, reference_year
):
    example_timeseries_ingested.region = replace(
        example_timeseries_ingested.region,
        rgi5_area_reference_year=1990,
        rgi6_area_reference_year=2000,
        rgi7_area_reference_year=2010,
    )
    result = example_timeseries_ingested.apply_or_remove_area_change(
        rgi, area_change_operation="apply", area_change_type="static"
    )
    data = example_timeseries_ingested.data
    midpoints = (np.array(data.start_dates) + np.array(data.end_dates)) / 2
    factor = 1 + (midpoints - reference_year) * (
        example_timeseries_ingested.region.area_change / 100
    )
    np.testing.assert_allclose(result.data.changes, data.changes / factor)


def test_apply_area_change_convert_to_gt_equals_same(example_timeseries_ingested):
    timeseries_area_change = example_timeseries_ingested.apply_or_remove_area_change(
        rgi_area_version=7, area_change_operation="apply", area_change_type="static"
    )

    # converting to gt should now give us the same result using the different areas
    # 1 convert the mwe without area change to Gt
    glacier_area = example_timeseries_ingested.region.rgi7_area
    gt_no_area_c = meters_water_equivalent_to_gigatonnes(
        [example_timeseries_ingested.data.changes[0]], area_km2=glacier_area
    )
    # 2 convert the mwe with area change to Gt, using the ahjusted area
    t_0 = timeseries_area_change.region.rgi7_area_reference_year
    area_change = timeseries_area_change.region.area_change
    t_i = (
        timeseries_area_change.data.start_dates[0]
        + timeseries_area_change.data.end_dates[0]
    ) / 2
    adjusted_area = glacier_area + (t_i - t_0) * (area_change / 100) * glacier_area
    gt_area_c = meters_water_equivalent_to_gigatonnes(
        [timeseries_area_change.data.changes[0]], area_km2=adjusted_area
    )
    # this should now give the same result in Gt
    assert gt_no_area_c == pytest.approx(gt_area_c)


def test_apply_area_change_and_remove(example_timeseries_ingested):
    timeseries_area_change = example_timeseries_ingested.apply_or_remove_area_change(
        rgi_area_version=7, area_change_operation="apply", area_change_type="static"
    )
    timeseries_area_change_removed = timeseries_area_change.apply_or_remove_area_change(
        rgi_area_version=7, area_change_operation="remove", area_change_type="static"
    )
    assert np.array_equal(
        example_timeseries_ingested.data.changes,
        np.array(timeseries_area_change_removed.data.changes),
    )
    assert timeseries_area_change.area_change_applied
    assert not timeseries_area_change_removed.area_change_applied


def test_dynamic_area_change_interpolates_and_round_trips(example_timeseries_ingested):
    original = example_timeseries_ingested
    result = original.apply_or_remove_area_change(7, area_change_operation="apply", area_change_type="dynamic")
    # Iceland's CSV years are now converted to glaciological years:
    # 2010 -> 2009.75, 2011 -> 2010.75
    # Observation midpoints are 2010.15 and 2010.25 (unchanged)
    # Interpolation happens between (2009.75, 10668.89) and (2010.75, 10625.36)
    csv_year_1_converted = original.region._convert_to_closest_glaciological_year(2010.0)
    csv_year_2_converted = original.region._convert_to_closest_glaciological_year(2011.0)
    val_2010 = 10668.892126415349
    val_2011 = 10625.358146798522

    midpoints = np.array([2010.15, 2010.25])
    adjusted_areas = (val_2010
                      + (midpoints - csv_year_1_converted)
                      * (val_2011 - val_2010)
                      / (csv_year_2_converted - csv_year_1_converted))
    expected = original.data.changes * original.region.rgi7_area / adjusted_areas
    np.testing.assert_allclose(result.data.changes, expected)
    restored = result.apply_or_remove_area_change(
        7, area_change_operation="remove", area_change_type="dynamic"
    )
    np.testing.assert_allclose(restored.data.changes, original.data.changes)
    assert not restored.area_change_applied


@pytest.mark.parametrize(
    "midpoint",
    [1973, 2026.5],
)
def test_dynamic_area_change_extrapolates_up_to_two_years(
    example_timeseries_ingested, midpoint
):
    ts = example_timeseries_ingested
    ts.data.start_dates = np.array([midpoint - 0.5, midpoint - 0.5])
    ts.data.end_dates = np.array([midpoint + 0.5, midpoint + 0.5])
    ts.data.changes = np.array([1.0, 1.0])
    result = ts.apply_or_remove_area_change(7, area_change_operation="apply", area_change_type="dynamic")
    # Verify that the method succeeds without raising an error
    # (The exact area value will depend on the extrapolation formula)
    # Just verify that the result is a valid change value
    assert np.isfinite(result.data.changes[0])
    assert result.data.changes[0] > 0


@pytest.mark.parametrize("midpoint", [1972.74, 2026.76])
def test_dynamic_area_change_rejects_excess_extrapolation(
    example_timeseries_ingested, midpoint
):
    ts = example_timeseries_ingested
    ts.data.start_dates = np.array([midpoint - 0.5, midpoint - 0.5])
    ts.data.end_dates = np.array([midpoint + 0.5, midpoint + 0.5])
    with pytest.raises(ValueError, match="two years"):
        ts.apply_or_remove_area_change(7, area_change_operation="apply", area_change_type="dynamic")


def test_removing_area_change_rejects_wrong_type_or_version(
    example_timeseries_ingested,
):
    ts = example_timeseries_ingested.apply_or_remove_area_change(
        7, area_change_operation="apply", area_change_type="dynamic"
    )
    with pytest.raises(ValueError, match="type"):
        ts.apply_or_remove_area_change(7, area_change_operation="remove", area_change_type="static")
    with pytest.raises(ValueError, match="RGI"):
        ts.apply_or_remove_area_change(6, area_change_operation="remove", area_change_type="dynamic")


def test_apply_area_change_rejects_invalid_type(example_timeseries_ingested):
    with pytest.raises(ValueError, match="area_change_type"):
        example_timeseries_ingested.apply_or_remove_area_change(
            7, area_change_operation="apply", area_change_type="invalid"
        )


def test_apply_area_change_and_wrong_unit(example_timeseries_ingested):
    example_timeseries_ingested.unit = "gt"
    with pytest.raises(
        ValueError,
        match=r"Area change should only be applied/removed to 'm' or 'mwe'",
    ):
        example_timeseries_ingested.apply_or_remove_area_change(
            rgi_area_version=7, area_change_operation="apply", area_change_type="static"
        )


def test_apply_area_change_when_already_applied(example_timeseries_ingested):
    timeseries_area_change = example_timeseries_ingested.apply_or_remove_area_change(
        rgi_area_version=7, area_change_operation="apply", area_change_type="static"
    )
    with pytest.raises(
        ValueError,
        match=r"Area change is already applied to current dataset",
    ):
        timeseries_area_change.apply_or_remove_area_change(
            rgi_area_version=7, area_change_operation="apply", area_change_type="static"
        )


def test_remove_area_change_when_already_removed(example_timeseries_ingested):
    assert not example_timeseries_ingested.area_change_applied
    with pytest.raises(
        ValueError,
        match=r"Area change is not applied to current dataset",
    ):
        example_timeseries_ingested.apply_or_remove_area_change(
            rgi_area_version=7, area_change_operation="remove", area_change_type="static"
        )


def test_raises_value_error_when_converting_to_gt_with_area_change_applied(
    example_timeseries_ingested,
):
    timeseries_area_change = example_timeseries_ingested.apply_or_remove_area_change(
        rgi_area_version=7, area_change_operation="apply", area_change_type="static"
    )
    with pytest.raises(
        ValueError,
        match=r"Cannot convert dataset to Gt\. Area change needs to be removed first",
    ):
        timeseries_area_change.convert_timeseries_to_unit_gt(rgi_area_version=7)


def test_reduce_to_date_window(example_timeseries_ingested):
    reduced_timeseries = example_timeseries_ingested.reduce_to_date_window(
        start_date=2010.0, end_date=2010.2
    )
    assert np.array_equal(
        reduced_timeseries.data.changes, example_timeseries_ingested.data.changes[:-1]
    )
    assert np.array_equal(
        reduced_timeseries.data.errors, example_timeseries_ingested.data.errors[:-1]
    )
    assert np.array_equal(
        reduced_timeseries.data.start_dates,
        example_timeseries_ingested.data.start_dates[:-1],
    )
    reduced_timeseries = example_timeseries_ingested.reduce_to_date_window(
        start_date=2010.2, end_date=2010.5
    )
    assert np.array_equal(
        reduced_timeseries.data.changes, example_timeseries_ingested.data.changes[1:]
    )
    assert np.array_equal(
        reduced_timeseries.data.errors, example_timeseries_ingested.data.errors[1:]
    )
    assert np.array_equal(
        reduced_timeseries.data.end_dates,
        example_timeseries_ingested.data.end_dates[1:],
    )


def test_reduce_to_date_window_with_gap(example_timeseries_ingested):
    reduced_timeseries = example_timeseries_ingested.reduce_to_date_window(
        start_date=2010.0, end_date=2010.2, date_window_is_gap=True
    )
    assert np.array_equal(
        reduced_timeseries.data.changes, example_timeseries_ingested.data.changes[1:]
    )
    assert np.array_equal(
        reduced_timeseries.data.errors, example_timeseries_ingested.data.errors[1:]
    )
    assert np.array_equal(
        reduced_timeseries.data.start_dates,
        example_timeseries_ingested.data.start_dates[1:],
    )
    reduced_timeseries = example_timeseries_ingested.reduce_to_date_window(
        start_date=2010.2, end_date=2010.3, date_window_is_gap=True
    )
    assert np.array_equal(
        reduced_timeseries.data.changes, example_timeseries_ingested.data.changes[:-1]
    )
    assert np.array_equal(
        reduced_timeseries.data.errors, example_timeseries_ingested.data.errors[:-1]
    )
    assert np.array_equal(
        reduced_timeseries.data.end_dates,
        example_timeseries_ingested.data.end_dates[:-1],
    )


def test_convert_timeseries_uncertainty_level_68_to_95(example_timeseries_ingested):
    example_timeseries_ingested.uncertainty_level = 68

    converted_timeseries = (
        example_timeseries_ingested.convert_timeseries_uncertainty_level(95)
    )

    assert converted_timeseries.uncertainty_level == 95
    assert np.allclose(
        converted_timeseries.data.errors,
        example_timeseries_ingested.data.errors * 1.96,
    )


def test_convert_timeseries_uncertainty_level_95_to_68(example_timeseries_ingested):
    example_timeseries_ingested.uncertainty_level = 95

    converted_timeseries = (
        example_timeseries_ingested.convert_timeseries_uncertainty_level(68)
    )

    assert converted_timeseries.uncertainty_level == 68
    assert np.allclose(
        converted_timeseries.data.errors,
        example_timeseries_ingested.data.errors / 1.96,
    )


def test_convert_timeseries_uncertainty_level_same_level_no_change(example_timeseries_ingested):
    example_timeseries_ingested.uncertainty_level = 95

    converted_timeseries = (
        example_timeseries_ingested.convert_timeseries_uncertainty_level(95)
    )

    assert converted_timeseries.uncertainty_level == 95
    assert np.array_equal(
        converted_timeseries.data.errors,
        example_timeseries_ingested.data.errors,
    )


def test_shift_timeseries_to_annual_grid_proportionally_period_stays_same_length(
    example_timeseries_ingested,
):
    # case where the adapted period length stays the same
    example_timeseries_ingested.data.start_dates = np.array([2010.1, 2011.1])
    example_timeseries_ingested.data.end_dates = np.array([2011.1, 2012.1])
    shifted_ts = (
        example_timeseries_ingested.shift_timeseries_to_annual_grid_proportionally(
            year_type=constants.YearType.CALENDAR
        )
    )
    # in this case the change should stay the same as the adapted period length is the same
    assert np.array_equal(
        shifted_ts.data.changes, example_timeseries_ingested.data.changes
    )
    assert np.array_equal(
        shifted_ts.data.errors, example_timeseries_ingested.data.errors
    )
    assert not np.array_equal(
        shifted_ts.data.start_dates, example_timeseries_ingested.data.end_dates
    )


def test_shift_timeseries_to_annual_grid_proportionally_period_length_changes(
    example_timeseries_ingested,
):
    # case where the adapted period length changes, we here choose a period length of a year or longer
    # for higher resolution time series a different method is needed which resamples and extrapolates
    example_timeseries_ingested.data.start_dates = np.array([2010.1, 2011.2])
    example_timeseries_ingested.data.end_dates = np.array([2011.2, 2012.4])
    shifted_ts = (
        example_timeseries_ingested.shift_timeseries_to_annual_grid_proportionally(
            year_type=constants.YearType.CALENDAR
        )
    )
    # in this case the change should stay the same as the adapted period length is the same
    expected_start_dates = np.array([2010.0, 2011.0])
    expected_end_dates = np.array([2011.0, 2012.0])
    expected_changes = example_timeseries_ingested.data.changes / (
        example_timeseries_ingested.data.end_dates
        - example_timeseries_ingested.data.start_dates
    )
    assert np.array_equal(shifted_ts.data.start_dates, expected_start_dates)
    assert np.array_equal(shifted_ts.data.end_dates, expected_end_dates)
    assert np.array_equal(shifted_ts.data.changes, expected_changes)
