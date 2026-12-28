from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

from glambie.config.config_classes import GlambieRunConfig
from glambie.const.data_groups import GLAMBIE_DATA_GROUPS
from glambie.const.regions import REGIONS
from glambie.data.data_catalogue import DataCatalogue
from glambie.data.timeseries import Timeseries, TimeseriesData
from glambie.processing.output_helpers import OutputPathHandler
from glambie.processing.process_global_results import (
    _combine_regional_results_into_global,
    run_global_results,
)


@pytest.fixture
def example_catalogue(svalbard_combination_data: TimeseriesData):
    data1 = TimeseriesData(
        start_dates=[2010, 2011],
        end_dates=[2011, 2012],
        changes=np.array([2.0, 5.0]),
        errors=np.array([1.0, 1.2]),
        glacier_area_reference=np.array([None, None]),
        glacier_area_observed=np.array([None, None]),
        hydrological_correction_value=None,
        remarks=None,
    )
    ts1 = Timeseries(
        rgi_version=7,
        unit="mwe",
        data_group=GLAMBIE_DATA_GROUPS["combination"],
        data=data1,
        region=REGIONS["iceland"],
        uncertainty_level=95,
        area_change_applied=True,
    )
    ts2 = Timeseries(
        rgi_version=7,
        unit="mwe",
        data_group=GLAMBIE_DATA_GROUPS["combination"],
        data=svalbard_combination_data,
        region=REGIONS["svalbard"],
        uncertainty_level=95,
        area_change_applied=True,
    )
    return DataCatalogue.from_list([ts1, ts2])


def test_combine_regional_results_into_global_in_mwe(example_catalogue: DataCatalogue):
    combined_result = _combine_regional_results_into_global(
        regional_results_catalogue=example_catalogue, rgi_area_version=7, area_change_type="static"
    )
    dataset1 = example_catalogue.datasets[0]
    dataset2 = example_catalogue.datasets[1]
    adjusted_areas_1 = [
        dataset1.region.get_static_adjusted_area(start_dates, end_dates, rgi_area_version=7)
        for start_dates, end_dates in zip(dataset1.data.start_dates, dataset1.data.end_dates, strict=True)
    ]
    adjusted_areas_2 = [
        dataset2.region.get_static_adjusted_area(start_dates, end_dates, rgi_area_version=7)
        for start_dates, end_dates in zip(dataset2.data.start_dates, dataset2.data.end_dates, strict=True)
    ]
    expected_result = (dataset1.data.changes * adjusted_areas_1 + dataset2.data.changes * adjusted_areas_2) / (
        np.array(adjusted_areas_1) + np.array(adjusted_areas_2)
    )
    assert np.array_equal(expected_result, combined_result.data.changes)


def test_combine_regional_results_into_global_in_mwe_errors(example_catalogue: DataCatalogue):
    combined_result = _combine_regional_results_into_global(
        regional_results_catalogue=example_catalogue, rgi_area_version=7, area_change_type="static"
    )
    dataset1 = example_catalogue.datasets[0]
    dataset2 = example_catalogue.datasets[1]
    adjusted_areas_1 = np.array(
        [
            dataset1.region.get_static_adjusted_area(start_dates, end_dates, rgi_area_version=7)
            for start_dates, end_dates in zip(dataset1.data.start_dates, dataset1.data.end_dates, strict=True)
        ]
    )
    adjusted_areas_2 = np.array(
        [
            dataset2.region.get_static_adjusted_area(start_dates, end_dates, rgi_area_version=7)
            for start_dates, end_dates in zip(dataset2.data.start_dates, dataset2.data.end_dates, strict=True)
        ]
    )
    # rules of weighted mean error propagation
    expected_errors = np.sqrt(
        (dataset1.data.errors**2 * adjusted_areas_1**2) + (dataset2.data.errors**2 * adjusted_areas_2**2)
    ) / (adjusted_areas_1 + adjusted_areas_2)
    assert np.array_equal(expected_errors, combined_result.data.errors)


def test_combine_regional_results_into_global_uses_dynamic_areas(example_catalogue: DataCatalogue):
    combined = _combine_regional_results_into_global(example_catalogue, 7, area_change_type="dynamic")
    areas = np.array(
        [
            ds.region.get_dynamic_adjusted_area(
                np.asarray(ds.data.start_dates), np.asarray(ds.data.end_dates), rgi_area_version=7
            )
            for ds in example_catalogue.datasets
        ]
    )
    changes = np.array([ds.data.changes for ds in example_catalogue.datasets])
    errors = np.array([ds.data.errors for ds in example_catalogue.datasets])
    np.testing.assert_allclose(
        np.asarray(combined.data.changes, dtype=float),
        np.sum(changes * areas, axis=0) / areas.sum(axis=0),
    )
    np.testing.assert_allclose(
        np.asarray(combined.data.errors, dtype=float),
        np.sqrt(np.sum((errors * areas) ** 2, axis=0)) / areas.sum(axis=0),
    )


def test_combine_regional_results_into_global_in_gt(example_catalogue: DataCatalogue):
    example_catalogue.datasets[0].unit = "Gt"
    example_catalogue.datasets[1].unit = "Gt"
    combined_result = _combine_regional_results_into_global(
        regional_results_catalogue=example_catalogue, rgi_area_version=7, area_change_type="static"
    )
    dataset1 = example_catalogue.datasets[0]
    dataset2 = example_catalogue.datasets[1]

    expected_changes = dataset1.data.changes + dataset2.data.changes
    expected_errors = (dataset1.data.errors**2 + dataset2.data.errors**2) ** 0.5
    assert np.array_equal(expected_changes, combined_result.data.changes)
    assert np.array_equal(expected_errors, combined_result.data.errors)


def test_combine_regional_results_rejects_mismatched_rgi_versions(example_catalogue: DataCatalogue):
    example_catalogue.datasets[1].rgi_version = 6
    with pytest.raises(ValueError, match="same RGI area version"):
        _combine_regional_results_into_global(example_catalogue, 7, area_change_type="static")
    example_catalogue.datasets[0].rgi_version = 6
    with pytest.raises(ValueError, match="expected 7"):
        _combine_regional_results_into_global(example_catalogue, 7, area_change_type="static")


@pytest.mark.parametrize("area_change_type", ["static", "dynamic"])
def test_run_global_results_saves_csv2(tmp_path: Path, example_catalogue: DataCatalogue, area_change_type: str):
    output_path_handler = OutputPathHandler(tmp_path)  # set output to a tmp_path
    yaml_abspath = Path("tests/test_data/configs/test_config.yaml")
    glambie_run_config = GlambieRunConfig.from_yaml(yaml_abspath)
    glambie_run_config.area_change_type = area_change_type
    for index, dataset in enumerate(example_catalogue.datasets):
        dataset.area_change_applied = False
        example_catalogue.datasets[index] = dataset.apply_or_remove_area_change(
            7, area_change_operation="apply", area_change_type=area_change_type
        )

    # patch _homogenize_regional_results_to_calendar_year as we don't have a seasonal calibration datasets
    with patch(
        "glambie.processing.process_global_results._homogenize_regional_results_to_calendar_year"
    ) as patch_homogenize_regional_results_to_calendar_year:
        # simply return the input dataset instead of calibrating to calendar year
        patch_homogenize_regional_results_to_calendar_year.return_value = example_catalogue

        combined = run_global_results(
            glambie_run_config=glambie_run_config,
            regional_results_catalogue=example_catalogue,
            original_data_catalogue=example_catalogue,
            output_path_handler=output_path_handler,
        )
        expected = _combine_regional_results_into_global(example_catalogue, 7, area_change_type=area_change_type)
        np.testing.assert_allclose(
            np.asarray(combined.data.changes, dtype=float),
            np.asarray(expected.data.changes, dtype=float),
        )

        # check csvs have been saved
        result = example_catalogue.datasets[0]
        expected_paths = []
        for result in example_catalogue.datasets:
            expected_paths.append(
                output_path_handler.get_csv_output_file_path(
                    region=result.region,
                    data_group=GLAMBIE_DATA_GROUPS["combination"],
                    csv_file_name=f"combination_calendar_year_{result.unit.lower()}_{result.region.name}.csv",
                )
            )
        for expected_path in expected_paths:
            assert Path(expected_path).exists()
