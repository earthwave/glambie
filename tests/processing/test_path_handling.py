from pathlib import Path

import pytest

from glambie.const.data_groups import GLAMBIE_DATA_GROUPS
from glambie.const.regions import REGIONS
from glambie.processing.path_handling import OutputPathHandler


@pytest.fixture
def path_helper(tmp_path: Path):
    return OutputPathHandler(tmp_path)


def test_get_region_output_folder_path(path_helper: OutputPathHandler, tmp_path: Path):
    region = REGIONS["iceland"]
    region_path = path_helper.get_region_output_folder_path(region=region)
    assert Path(path_helper.base_path) == tmp_path
    assert Path(region_path).exists()
    assert tmp_path / f"{region.rgi_id}_{region.name}" == Path(region_path)


def test_get_region_and_data_group_output_folder_path(path_helper: OutputPathHandler):
    region = REGIONS["central_asia"]
    path = path_helper.get_region_and_data_group_output_folder_path(
        region=region, data_group=GLAMBIE_DATA_GROUPS["altimetry"]
    )
    assert Path(path).exists()
    # should be subpath of region
    region_path = path_helper.get_region_output_folder_path(region=region)
    assert Path(path).resolve().is_relative_to(Path(region_path).resolve())


def test_get_plot_output_file_path(path_helper: OutputPathHandler):
    region = REGIONS["svalbard"]
    plot_file_name = "test.png"
    plot_file_path = path_helper.get_plot_output_file_path(
        region=region,
        data_group=GLAMBIE_DATA_GROUPS["altimetry"],
        plot_file_name=plot_file_name,
    )
    # directory should exist
    assert Path(plot_file_path).parent.exists()
    # should be subpath of region & data_group
    region_data_group_path = path_helper.get_region_and_data_group_output_folder_path(
        region=region, data_group=GLAMBIE_DATA_GROUPS["altimetry"]
    )
    assert Path(plot_file_path).resolve().is_relative_to(Path(region_data_group_path).resolve())
    assert Path(plot_file_path).name == plot_file_name


def test_get_csv_output_file_path(path_helper: OutputPathHandler):
    region = REGIONS["svalbard"]
    plot_file_name = "test.csv"
    plot_file_path = path_helper.get_plot_output_file_path(
        region=region,
        data_group=GLAMBIE_DATA_GROUPS["altimetry"],
        plot_file_name=plot_file_name,
    )
    # directory should exist
    assert Path(plot_file_path).parent.exists()
    # should be subpath of region & data_group
    region_data_group_path = path_helper.get_region_and_data_group_output_folder_path(
        region=region, data_group=GLAMBIE_DATA_GROUPS["altimetry"]
    )
    assert Path(plot_file_path).resolve().is_relative_to(Path(region_data_group_path).resolve())
    assert Path(plot_file_path).name == plot_file_name


def test_get_config_output_folder_path(path_helper: OutputPathHandler, tmp_path: Path):
    config_path = path_helper.get_config_output_folder_path()
    assert Path(path_helper.base_path) == tmp_path
    assert Path(config_path).exists()
    assert tmp_path / "configs" == Path(config_path)
