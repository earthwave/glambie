import numpy as np
import pytest

from glambie.config.config_classes import GlambieRunConfig
from glambie.const.data_groups import GLAMBIE_DATA_GROUPS
from glambie.const.regions import REGIONS
from glambie.data.data_catalogue import DataCatalogue
from glambie.data.timeseries import Timeseries, TimeseriesData
from glambie.processing import process_regional_results
from glambie.processing.main import _run_regional_results


@pytest.mark.parametrize("area_change_type", ["static", "dynamic"])
def test_regional_run_applies_and_removes_configured_area_change(
    monkeypatch: pytest.MonkeyPatch, area_change_type: str
):
    config = GlambieRunConfig.from_yaml("tests/test_data/configs/test_config.yaml")
    config.area_change_type = area_change_type
    config.regions = [config.regions[0]]
    config.datagroups_to_calculate = [GLAMBIE_DATA_GROUPS["altimetry"]]
    original = Timeseries(
        region=REGIONS["iceland"],
        data_group=GLAMBIE_DATA_GROUPS["altimetry"],
        unit="mwe",
        rgi_version=7,
        uncertainty_level=95,
        data=TimeseriesData(
            start_dates=np.array([2010, 2011]),
            end_dates=np.array([2011, 2012]),
            changes=np.array([2.0, 4.0]),
            errors=np.array([0.1, 0.2]),
            glacier_area_reference=None,
            glacier_area_observed=None,
            hydrological_correction_value=None,
            remarks=None,
        ),
    )
    catalogue = DataCatalogue.from_list([original])
    monkeypatch.setattr(
        process_regional_results,
        "prepare_seasonal_calibration_dataset",
        lambda *_, **__: original.copy(),
    )
    monkeypatch.setattr(
        process_regional_results,
        "_prepare_combined_variability_for_one_region",
        lambda **__: original.copy(),
    )
    monkeypatch.setattr(
        process_regional_results,
        "filter_catalogue_with_config_settings",
        lambda **__: (catalogue.copy(), catalogue.copy()),
    )
    monkeypatch.setattr(
        process_regional_results,
        "_run_region_timeseries_for_one_source",
        lambda **__: original.copy(),
    )

    results_mwe, results_gt = _run_regional_results(config, catalogue, None)

    expected_mwe = original.apply_or_remove_area_change(
        7, area_change_operation="apply", area_change_type=area_change_type
    )
    expected_gt = original.convert_timeseries_to_unit_gt(rgi_area_version=7)
    np.testing.assert_allclose(results_mwe.datasets[0].data.changes, expected_mwe.data.changes)
    np.testing.assert_allclose(results_gt.datasets[0].data.changes, expected_gt.data.changes)
    assert results_mwe.datasets[0]._area_change_adjustment == (area_change_type, 7)
    assert results_mwe.datasets[0].rgi_version == 7
    assert not results_gt.datasets[0].area_change_applied
    assert not original.area_change_applied
