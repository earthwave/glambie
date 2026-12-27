import os
from unittest.mock import patch

from glambie.data.data_catalogue import DataCatalogue
from glambie.data.data_catalogue_helpers import calibrate_timeseries_with_trends_catalogue
from glambie.data.timeseries import TimeseriesData
import pytest
import copy
import numpy as np
import pandas as pd


@pytest.fixture
def example_catalogue():
    return DataCatalogue.from_dict(
        {
            "base_path": ["tests", "test_data", "datastore"],
            "datasets": [
                {
                    "filename": "iceland_altimetry_sharks.csv",
                    "region": "iceland",
                    "user_group": "sharks",
                    "data_group": "altimetry",
                    "unit": "m",
                },
                {
                    "filename": "svalbard_altimetry_sharks.csv",
                    "region": "svalbard",
                    "user_group": "sharks",
                    "data_group": "altimetry",
                    "unit": "m",
                },
                {
                    "filename": "svalbard_altimetry_lions.csv",
                    "region": "svalbard",
                    "user_group": "lions",
                    "data_group": "gravimetry",
                    "unit": "m",
                },
            ],
        }
    )


@pytest.fixture
def example_catalogue_small():
    return DataCatalogue.from_dict(
        {
            "base_path": ["tests", "test_data", "datastore"],
            "datasets": [
                {
                    "filename": "central_asia_demdiff_sharks.csv",
                    "region": "central_asia",
                    "user_group": "sharks",
                    "data_group": "demdiff",
                    "unit": "m",
                }
            ],
        }
    )


def test_data_catalogue_can_be_instantiated(example_catalogue):
    assert example_catalogue is not None


def test_data_catalogue_datasets_length(example_catalogue):
    assert len(example_catalogue) == 3


def test_data_catalogue_datasets_correctly_ingested(example_catalogue):
    assert example_catalogue.datasets[0].user_group == "sharks"
    assert example_catalogue.datasets[2].user_group == "lions"
    assert example_catalogue.datasets[2].region.name == "svalbard"
    assert example_catalogue.datasets[1].data_group.name == "altimetry"
    assert example_catalogue.datasets[2].data_group.name == "gravimetry"
    assert example_catalogue.datasets[0].unit == "m"
    assert example_catalogue.datasets[0].uncertainty_level == 95


def test_data_catalogue_from_dict_with_uncertainty_level():
    catalogue = DataCatalogue.from_dict(
        {
            "base_path": ["tests", "test_data", "datastore"],
            "datasets": [
                {
                    "filename": "iceland_altimetry_sharks.csv",
                    "region": "iceland",
                    "user_group": "sharks",
                    "data_group": "altimetry",
                    "unit": "m",
                    "uncertainty_level": "68%",
                },
            ],
        }
    )

    assert catalogue.datasets[0].uncertainty_level == 68


def test_get_filtered_catalogue_by_region(example_catalogue):
    assert len(example_catalogue.get_filtered_catalogue(region_name="svalbard")) == 2


def test_get_filtered_catalogue_by_data_group(example_catalogue):
    assert len(example_catalogue.get_filtered_catalogue(data_group="altimetry")) == 2
    assert len(example_catalogue.get_filtered_catalogue(data_group="gravimetry")) == 1
    assert (
        example_catalogue.get_filtered_catalogue(data_group="gravimetry")
        .datasets[0]
        .data_group.name
        == "gravimetry"
    )


def test_get_filtered_catalogue_by_region_and_data_group(example_catalogue):
    assert (
        len(
            example_catalogue.get_filtered_catalogue(
                region_name="svalbard", data_group="altimetry"
            )
        )
        == 1
    )
    assert (
        len(
            example_catalogue.get_filtered_catalogue(
                region_name="svalbard", data_group="altimetry"
            )
        )
        == 1
    )
    assert (
        example_catalogue.get_filtered_catalogue(data_group="gravimetry")
        .datasets[0]
        .data_group.name
        == "gravimetry"
    )


def test_get_filtered_catalogue_by_user_group(example_catalogue):
    assert len(example_catalogue.get_filtered_catalogue(user_group="sharks")) == 2
    assert len(example_catalogue.get_filtered_catalogue(user_group="lions")) == 1


def test_as_dataframe(example_catalogue):
    df = example_catalogue.as_dataframe()
    assert df.shape[0] == 3  # should be 3 columns long


def test_data_catalogue_from_file():
    catalogue = DataCatalogue.from_json_file(
        os.path.join("tests", "test_data", "datastore", "meta.json")
    )
    assert len(catalogue.datasets) == 4


def test_data_catalogue_from_submission_system_glambie_1_format():
    with (
        patch(
            "glambie.data.data_catalogue.fetch_all_submission_metadata_from_bucket"
        ) as mock_fetch_metadata,
        patch(
            "glambie.data.timeseries.fetch_timeseries_dataframe_from_bucket"
        ) as mock_fetch_dataframe,
    ):
        # return two fake metadata dicts
        mock_fetch_metadata.return_value = [
            {
                "region": "ISL",
                "observational_source": "altimetry",
                "lead_author_name": "Gunnar Gunnarsson",
                "user_group": "authors-altimetry",
                "rgi_version_select": "6.0",
                "lead_author_date_of_birth": "May 18th 1889",
            },
            {
                "region": "ISL",
                "observational_source": "gravimetry",
                "lead_author_name": "Gunnar Gunnarsson",
                "user_group": "authors-gravimetry",
                "rgi_version_select": "6.0",
                "lead_author_date_of_birth": "May 18th 1889",
            },
        ]
        # and return some fake data
        mock_fetch_dataframe.return_value = pd.DataFrame(
            {
                "unit": ["m"],
                "start_date_fractional": [1],
                "end_date_fractional": [2],
                "glacier_change_observed": [3],
                "glacier_change_uncertainty": [4],
                "glacier_area_reference": [5],
                "glacier_area_observed": [6],
                "remarks": ["are we the baddies"],
            }
        )
        catalogue = DataCatalogue.from_glambie_submission_system("glambie1-submissions")
    assert len(catalogue.datasets) == 2
    assert catalogue.datasets_are_same_unit()
    assert (
        catalogue.datasets[1].additional_metadata["lead_author_date_of_birth"]
        == "May 18th 1889"
    )
    assert catalogue.datasets[0].uncertainty_level == 95
    assert catalogue.datasets[1].uncertainty_level == 95


def test_data_catalogue_from_submission_system_glambie_2_format():
    with (
        patch(
            "glambie.data.data_catalogue.fetch_all_submission_metadata_from_bucket"
        ) as mock_fetch_metadata,
        patch(
            "glambie.data.timeseries.fetch_timeseries_dataframe_from_bucket"
        ) as mock_fetch_dataframe,
    ):
        # return two fake metadata dicts
        mock_fetch_metadata.return_value = [
            {
                "region": "ISL",
                "observational_source": "altimetry",
                "lead_author_name": "Gunnar Gunnarsson",
                "user_group": "authors-altimetry",
                "rgi_version_select": "6.0",
                "lead_author_date_of_birth": "May 18th 1889",
                "uncertainties_select": "68%",
            },
            {
                "region": "ISL",
                "observational_source": "gravimetry",
                "lead_author_name": "Gunnar Gunnarsson",
                "user_group": "authors-gravimetry",
                "rgi_version_select": "6.0",
                "lead_author_date_of_birth": "May 18th 1889",
                "uncertainties_select": "95%",
            },
        ]
        # and return some fake data
        mock_fetch_dataframe.return_value = pd.DataFrame(
            {
                "unit": ["m"],
                "start_date_fractional": [1],
                "end_date_fractional": [2],
                "glacier_change_observed": [3],
                "glacier_change_uncertainty": [4],
                "glacier_area_reference_start": [5],
                "glacier_area_reference_end": [6],
                "observational_coverage_percentage": [6],
                "remarks": ["are we the baddies"],
            }
        )
        catalogue = DataCatalogue.from_glambie_submission_system("glambie2-submissions")
    assert len(catalogue.datasets) == 2
    assert catalogue.datasets_are_same_unit()
    assert (
        catalogue.datasets[1].additional_metadata["lead_author_date_of_birth"]
        == "May 18th 1889"
    )
    assert catalogue.datasets[0].uncertainty_level == 68
    assert catalogue.datasets[1].uncertainty_level == 95


def test_data_catalogue_regions(example_catalogue):
    assert len(example_catalogue.regions) == 2  # should contain 2 unique regions


def test_load_all_data(example_catalogue_small):
    # data not loaded yet
    assert not example_catalogue_small.datasets[0].is_data_loaded
    # load data of entire catalogue
    example_catalogue_small.load_all_data()
    # now data should be loaded
    assert example_catalogue_small.datasets[0].is_data_loaded


def test_datasets_are_same_unit(example_catalogue):
    # all test datasets are in m
    assert example_catalogue.datasets_are_same_unit()

    # change first datasets unit
    example_catalogue.datasets[0].unit = "gt"
    assert not example_catalogue.datasets_are_same_unit()


@pytest.mark.parametrize(
    ("updated_levels", "uncertainty_level", "expected"),
    [
        (None, 95, True),
        (None, "95%", True),
        ([68, 95, 95], 95, False),
        ([68, 95, 95], 68, False),
        ([68, 68, 68], 68, True),
    ],
)
def test_datasets_are_same_uncertainty_level(
    example_catalogue, updated_levels, uncertainty_level, expected
):
    if updated_levels is not None:
        for dataset, level in zip(example_catalogue.datasets, updated_levels):
            dataset.uncertainty_level = level

    assert (
        example_catalogue.datasets_are_same_uncertainty_level(uncertainty_level)
        == expected
    )


def test_data_catalogue_copy(example_catalogue_small):
    example_catalogue_small.load_all_data()
    example_catalogue_copy = example_catalogue_small.copy()
    example_catalogue_copy.datasets[0].data.changes = [-4]
    assert example_catalogue_copy.datasets[0].data.changes[0] == -4
    assert example_catalogue_small.datasets[0].data.changes[0] != -4


def test_average_timeseries_in_catalogue_both_same(example_catalogue_small):
    example_catalogue_small.load_all_data()
    example_catalogue_small.datasets.append(
        copy.deepcopy(example_catalogue_small.datasets[0])
    )

    # since both timeseries are the same average should give back same as inputtimeseries
    result_timeseries, _ = example_catalogue_small.average_timeseries_in_catalogue(
        remove_trend=False, add_trend_after_averaging=False
    )
    assert np.array_equal(
        result_timeseries.data.changes, example_catalogue_small.datasets[0].data.changes
    )


def test_average_preserves_dynamic_area_change_type(example_catalogue_small):
    example_catalogue_small.load_all_data()
    original = example_catalogue_small.datasets[0]
    adjusted = original.apply_or_remove_area_change(7, area_change_operation="apply", area_change_type="dynamic")
    example_catalogue_small.datasets[0] = adjusted

    combined, _ = example_catalogue_small.average_timeseries_in_catalogue(remove_trend=False)
    with pytest.raises(ValueError, match="type"):
        combined.apply_or_remove_area_change(7, area_change_operation="remove", area_change_type="static")
    restored = combined.apply_or_remove_area_change(
        7, area_change_operation="remove", area_change_type="dynamic"
    )
    np.testing.assert_allclose(restored.data.changes, original.data.changes)


def test_average_rejects_mixed_dynamic_area_change_types(example_catalogue_small):
    example_catalogue_small.load_all_data()
    original = example_catalogue_small.datasets[0]
    example_catalogue_small.datasets[0] = original.apply_or_remove_area_change(
        7, area_change_operation="apply", area_change_type="dynamic"
    )
    example_catalogue_small.datasets.append(
        original.apply_or_remove_area_change(7, area_change_operation="apply", area_change_type="static")
    )

    with pytest.raises(ValueError, match="different area change adjustments"):
        example_catalogue_small.average_timeseries_in_catalogue(remove_trend=False)


def test_average_timeseries_in_catalogue_example_with_doubled(example_catalogue_small):
    example_catalogue_small.load_all_data()
    example_catalogue_small.datasets.append(
        copy.deepcopy(example_catalogue_small.datasets[0])
    )

    # double the values for the test
    example_catalogue_small.datasets[0].data.changes = list(
        np.array(example_catalogue_small.datasets[0].data.changes) * 2
    )
    result_timeseries, _ = example_catalogue_small.average_timeseries_in_catalogue(
        remove_trend=False, add_trend_after_averaging=False
    )
    # the result should then be 1.5 times initial timeseries
    assert np.array_equal(
        result_timeseries.data.changes,
        np.array(example_catalogue_small.datasets[1].data.changes) * 1.5,
    )


def test_average_timeseries_in_catalogue_example_with_trends_removed(
    example_catalogue_small,
):
    example_catalogue_small.load_all_data()
    example_catalogue_small.datasets.append(
        copy.deepcopy(example_catalogue_small.datasets[0])
    )

    # double the values for the test
    example_catalogue_small.datasets[0].data.changes = list(
        np.array(example_catalogue_small.datasets[0].data.changes) * 2
    )
    result_timeseries, _ = example_catalogue_small.average_timeseries_in_catalogue(
        remove_trend=False, add_trend_after_averaging=False
    )
    # remove trends
    result_timeseries_trend_removed, _ = (
        example_catalogue_small.average_timeseries_in_catalogue(
            remove_trend=True, add_trend_after_averaging=False
        )
    )
    result_timeseries_trend_removed_added_after_averaging, _ = (
        example_catalogue_small.average_timeseries_in_catalogue(
            remove_trend=True, add_trend_after_averaging=True
        )
    )
    # now we expect different results
    assert not np.array_equal(
        result_timeseries.data.changes, result_timeseries_trend_removed.data.changes
    )
    assert not np.array_equal(
        list(result_timeseries_trend_removed_added_after_averaging.data.changes),
        result_timeseries_trend_removed.data.changes,
    )
    assert np.allclose(
        result_timeseries_trend_removed_added_after_averaging.data.changes,
        result_timeseries.data.changes,
    )


def test_average_timeseries_in_catalogue_requires_sigma2_uncertainty(
    example_catalogue_small,
):
    example_catalogue_small.load_all_data()
    example_catalogue_small.datasets.append(
        copy.deepcopy(example_catalogue_small.datasets[0])
    )
    example_catalogue_small.datasets[0].uncertainty_level = 68

    with pytest.raises(
        ValueError,
        match=r"sigma-2 \(95%\) uncertainty level",
    ):
        example_catalogue_small.average_timeseries_in_catalogue(
            remove_trend=False, add_trend_after_averaging=False
        )


def test_calibrate_timeseries_with_trends_catalogue_requires_sigma2_uncertainty(
    example_catalogue_small,
):
    example_catalogue_small.load_all_data()
    example_catalogue_small.datasets.append(
        copy.deepcopy(example_catalogue_small.datasets[0])
    )
    example_catalogue_small.datasets[0].uncertainty_level = 68

    calibration_timeseries = copy.deepcopy(example_catalogue_small.datasets[1])
    with pytest.raises(
        ValueError,
        match=r"sigma-2 \(95%\) uncertainty level",
    ):
        calibrate_timeseries_with_trends_catalogue(
            catalogue_with_trends=example_catalogue_small,
            calibration_timeseries=calibration_timeseries,
        )


def test_get_time_span_of_datasets(example_catalogue_small):
    example_catalogue_small.load_all_data()
    time_span = example_catalogue_small.get_time_span_of_datasets()
    # make sure all datasets are within the span
    for ds in example_catalogue_small.datasets:
        assert ds.data.min_start_date >= time_span[0]
        assert ds.data.max_end_date <= time_span[1]


def test_get_common_period_of_datasets_one_dataset(example_catalogue_small):
    example_catalogue_small.load_all_data()
    common_start_dates, common_end_dates = (
        example_catalogue_small.get_common_period_of_datasets()
    )
    # we only have one dataset within the catalogue so this should equal start and end dates of the dataset
    dataset_data = example_catalogue_small.datasets[0].data
    assert np.array_equal(dataset_data.start_dates, common_start_dates)
    assert np.array_equal(dataset_data.end_dates, common_end_dates)


def test_get_common_period_of_datasets_with_gaps(example_catalogue_small):
    example_catalogue_small.load_all_data()
    # let's add a dataset with a time gap
    ds_with_gaps = example_catalogue_small.datasets[0].copy()
    data = ds_with_gaps.data
    ds_with_gaps.data = TimeseriesData(
        start_dates=[*data.start_dates[:2], data.start_dates[3]],
        end_dates=[*data.end_dates[:2], data.end_dates[3]],
        changes=[*data.changes[:2], data.changes[3]],
        errors=[*data.errors[:2], data.errors[3]],
        glacier_area_reference=None,
        glacier_area_observed=None,
        hydrological_correction_value=None,
        remarks=None,
    )

    catalogue = DataCatalogue.from_list(
        [example_catalogue_small.datasets[0], ds_with_gaps]
    )

    # now check if we get back expected values when one dataset has a gap
    common_start_dates, common_end_dates = catalogue.get_common_period_of_datasets()
    expected_start_dates = example_catalogue_small.datasets[0].data.start_dates
    expected_start_dates = [*expected_start_dates[:2], expected_start_dates[3]]
    expected_end_dates = example_catalogue_small.datasets[0].data.end_dates
    expected_end_dates = [*expected_end_dates[:2], expected_end_dates[3]]
    assert np.array_equal(common_start_dates, expected_start_dates)
    assert np.array_equal(common_end_dates, expected_end_dates)


def test_convert_all_datasets_to_rgi_area_version():
    """
    Test that convert_all_datasets_to_rgi_area_version converts all datasets
    to the target RGI version, even when input datasets have different versions.
    """
    from glambie.const.regions import REGIONS_BY_ID
    from glambie.data.timeseries import Timeseries

    region = REGIONS_BY_ID[6]  # Iceland
    data = TimeseriesData(
        start_dates=np.array([2010, 2011]),
        end_dates=np.array([2011, 2012]),
        changes=np.array([1.0, 2.0]),
        errors=np.array([0.1, 0.2])
    )

    # Create datasets with different RGI versions
    ts_rgi5 = Timeseries(
        region=region, data=data, rgi_version=5, user='test1', data_group='altimetry'
    )
    ts_rgi6 = Timeseries(
        region=region, data=data, rgi_version=6, user='test2', data_group='altimetry'
    )
    ts_rgi7 = Timeseries(
        region=region, data=data, rgi_version=7, user='test3', data_group='altimetry'
    )

    catalogue = DataCatalogue.from_list([ts_rgi5, ts_rgi6, ts_rgi7])

    # Verify initial RGI versions are mixed
    initial_versions = [ds.rgi_version for ds in catalogue.datasets]
    assert initial_versions == [5, 6, 7], f"Expected [5, 6, 7], got {initial_versions}"

    # Convert all to RGI version 6
    converted_catalogue = catalogue.convert_all_datasets_to_rgi_area_version(6)

    # Verify all datasets now have RGI version 6
    converted_versions = [ds.rgi_version for ds in converted_catalogue.datasets]
    assert all(v == 6 for v in converted_versions), (
        f"Expected all datasets to have rgi_version=6, got {converted_versions}"
    )
    assert len(converted_catalogue.datasets) == 3, (
        "Expected 3 datasets in converted catalogue"
    )
