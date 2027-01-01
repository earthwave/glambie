"""Combine regional results into global timeseries."""

import logging
from typing import Literal

import numpy as np
import pandas as pd

from glambie.config.config_classes import GlambieRunConfig
from glambie.const.constants import YearType
from glambie.const.data_groups import GLAMBIE_DATA_GROUPS
from glambie.const.regions import REGIONS
from glambie.data.data_catalogue import DataCatalogue
from glambie.data.timeseries import Timeseries, TimeseriesData
from glambie.plot.processing_plots import plot_combination_of_regions_to_global
from glambie.processing.path_handling import OutputPathHandler
from glambie.processing.processing_helpers import (
    convert_datasets_to_unit_gt,
    get_reduced_catalogue_to_date_window,
    prepare_seasonal_calibration_dataset,
)

log = logging.getLogger(__name__)


def run_global_results(
    glambie_run_config: GlambieRunConfig,
    regional_results_catalogue: DataCatalogue,
    original_data_catalogue: DataCatalogue,
    output_path_handler: OutputPathHandler,
) -> Timeseries:
    """
    Combine regional results into a global result.

    Parameters
    ----------
    glambie_run_config : GlambieRunConfig
        config object for the run
    regional_results_catalogue : DataCatalogue
        Data Catalogue containing the result datasets per region
    original_data_catalogue : DataCatalogue
        Data Catalogue of original data used to extract the seasonal calibration dataset for each region
    output_path_handler : OutputPathHandler
        object to handle output path. If set to None, no plots / other data will be saved

    Returns
    -------
    Timeseries
        Global timeseries
    """
    log.info("Starting to combine regional results into a global results.")
    regional_results_catalogue_homogenized = _homogenize_regional_results_to_calendar_year(
        glambie_run_config, regional_results_catalogue, original_data_catalogue
    )
    # remove any dates outside config time period:
    regional_results_catalogue_homogenized = get_reduced_catalogue_to_date_window(
        data_catalogue=regional_results_catalogue_homogenized,
        start_date=glambie_run_config.start_year,
        end_date=glambie_run_config.end_year + 1,
    )  # plus one to include until the end of the year, and not start

    global_timeseries_mwe = _combine_regional_results_into_global(
        regional_results_catalogue_homogenized,
        glambie_run_config.rgi_area_version,
        area_change_type=glambie_run_config.area_change_type,
    )

    # now convert to gigatonnes
    regional_results_catalogue_homogenized_gt = convert_datasets_to_unit_gt(
        regional_results_catalogue_homogenized,
        glambie_run_config.rgi_area_version,
        area_change_type=glambie_run_config.area_change_type,
    )
    global_timeseries_gt = _combine_regional_results_into_global(
        regional_results_catalogue_homogenized_gt,
        glambie_run_config.rgi_area_version,
        area_change_type=glambie_run_config.area_change_type,
    )

    # plot and save to csv
    if output_path_handler is not None:
        # 1 in mwe
        plot_output_file = output_path_handler.get_plot_output_file_path(
            region=REGIONS["global"],
            data_group=GLAMBIE_DATA_GROUPS["combination"],
            plot_file_name="1_global_picture_mwe.png",
        )
        plot_combination_of_regions_to_global(
            catalogue_region_results=regional_results_catalogue_homogenized,
            global_timeseries=global_timeseries_mwe,
            region=REGIONS["global"],
            output_filepath=plot_output_file,
        )
        csv_output_file = output_path_handler.get_csv_output_file_path(
            region=REGIONS["global"],
            data_group=GLAMBIE_DATA_GROUPS["combination"],
            csv_file_name="global_mwe.csv",
        )
        global_timeseries_mwe.save_data_as_csv(csv_output_file)
        # 2 in gigatonnes
        plot_output_file = output_path_handler.get_plot_output_file_path(
            region=REGIONS["global"],
            data_group=GLAMBIE_DATA_GROUPS["combination"],
            plot_file_name="2_global_picture_gt.png",
        )
        plot_combination_of_regions_to_global(
            catalogue_region_results=regional_results_catalogue_homogenized_gt,
            global_timeseries=global_timeseries_gt,
            region=REGIONS["global"],
            output_filepath=plot_output_file,
        )
        # plot without global timeseries
        plot_output_file = output_path_handler.get_plot_output_file_path(
            region=REGIONS["global"],
            data_group=GLAMBIE_DATA_GROUPS["combination"],
            plot_file_name="3_global_picture_gt_regional.png",
        )
        plot_combination_of_regions_to_global(
            catalogue_region_results=regional_results_catalogue_homogenized_gt,
            global_timeseries=None,
            region=REGIONS["global"],
            output_filepath=plot_output_file,
            plot_errors=False,
        )
        csv_output_file = output_path_handler.get_csv_output_file_path(
            region=REGIONS["global"],
            data_group=GLAMBIE_DATA_GROUPS["combination"],
            csv_file_name="global_gt.csv",
        )
        global_timeseries_gt.save_data_as_csv(csv_output_file)

        # save out regional results homogenized to calendar year (in mwe and in gt)
        for results in zip(
            regional_results_catalogue_homogenized.datasets,
            regional_results_catalogue_homogenized_gt.datasets,
            strict=True,
        ):
            for result in results:
                result.save_data_as_csv(
                    output_path_handler.get_csv_output_file_path(
                        region=result.region,
                        data_group=GLAMBIE_DATA_GROUPS["combination"],
                        csv_file_name=f"combination_calendar_year_{result.unit.lower()}_{result.region.name}.csv",
                    )
                )

    return global_timeseries_mwe


def _homogenize_regional_results_to_calendar_year(
    glambie_run_config: GlambieRunConfig,
    regional_results_catalogue: DataCatalogue,
    original_data_catalogue: DataCatalogue,
) -> DataCatalogue:
    """
    Homogenizes the regional results to calendar year using a seasonal calibration dataset.

    A high resolution timeseries with seasonal information is used to 'shift' and correct the current
    timesteps to calendar years.

    For more information check the Glambie algorithm description document.

    Parameters
    ----------
    glambie_run_config : GlambieRunConfig
        config object for the run
    regional_results_catalogue : DataCatalogue
        Data Catalogue containing the result datasets per region
    original_data_catalogue : DataCatalogue
        Data Catalogue of original data used to extract the seasonal calibration dataset for each region

    Returns
    -------
    DataCatalogue
        Data Catalogue with homogenized dataset. Has the same number of datasets as the 'regional_results_catalogue'
    """
    homogenized_regional_results = []

    for region_config in glambie_run_config.regions:
        # step 1: get seasonal calibration dataset
        data_catalogue = original_data_catalogue.get_filtered_catalogue(region_name=region_config.region_name)
        seasonal_calibration_dataset = prepare_seasonal_calibration_dataset(
            region_config,
            data_catalogue,
            glambie_run_config.rgi_area_version,
        )
        # step 2: homogenize to calendar year
        data_set = regional_results_catalogue.get_filtered_catalogue(region_name=region_config.region_name).datasets[0]
        homogenized_regional_results.append(
            data_set.shift_timeseries_to_annual_grid_with_seasonal_homogenization(
                seasonal_calibration_dataset=seasonal_calibration_dataset,
                year_type=YearType.CALENDAR,
                p_value=0,
            )
        )

    return DataCatalogue.from_list(homogenized_regional_results)


def _combine_regional_results_into_global(
    regional_results_catalogue: DataCatalogue,
    rgi_area_version: int,
    area_change_type: Literal["static", "dynamic"],
) -> Timeseries:
    """
    Combine regional results into one global timeseries.

    Assumes that timeseries are all in same grid and resolution temporally (e.g. calendar year) and of unit mwe or Gt.

    Parameters
    ----------
    regional_results_catalogue : DataCatalogue
        regional results (homogenized to the same year)
    rgi_area_version : int
        version of RGI area to use for area adjustment
    area_change_type : Literal["static", "dynamic"]
        Type of area adjustment used to weight regional results

    Returns
    -------
    Timeseries
        Globally aggregated timeseries in input unit

    Raises
    ------
    ValueError
        If the area_change_type is unsupported, if datasets don't use the same RGI
        area version, or if datasets don't match the expected RGI version.
    """
    unit = _validate_regional_results_for_global_combination(regional_results_catalogue)
    if area_change_type not in ("static", "dynamic"):
        raise ValueError(f"Unsupported area_change_type: {area_change_type}")
    if not regional_results_catalogue.datasets_are_same_rgi_area_version():
        raise ValueError("All datasets must use the same RGI area version")
    for ds in regional_results_catalogue.datasets:
        if ds.rgi_version != rgi_area_version:
            raise ValueError(
                f"Dataset ({ds.user}, {ds.data_group}) uses rgi_version={ds.rgi_version}, "
                f"but expected {rgi_area_version}"
            )

    # merge all dataframes
    catalogue_dfs = [ds.data.as_dataframe() for ds in regional_results_catalogue.datasets]

    for df, ds in zip(catalogue_dfs, regional_results_catalogue.datasets, strict=True):
        if unit.lower() == "mwe":
            # make list of adjusted areas
            if ds.region is None:
                raise ValueError("Regional results must have a region.")
            if area_change_type == "dynamic":
                adjusted_areas = ds.region.get_dynamic_adjusted_area(
                    df["start_dates"].to_numpy(), df["end_dates"].to_numpy(), rgi_area_version=rgi_area_version
                )
            else:
                adjusted_areas = ds.region.get_static_adjusted_area(
                    df["start_dates"].to_numpy(),
                    df["end_dates"].to_numpy(),
                    rgi_area_version=rgi_area_version,
                )
            # multiply changes and errors with area for each region
            df["changes"] = df["changes"] * adjusted_areas
            df["errors"] = df["errors"] * adjusted_areas  # apply weighted mean error propagation
            df["areas"] = adjusted_areas
        df["errors"] = df["errors"] ** 2  # square errors for error propagation

    # join all catalogues by start and end dates
    # the resulting dataframe has a set of columns with repeating prefixes
    df_merged_all = pd.concat(
        [x.set_index(["start_dates", "end_dates"]) for x in catalogue_dfs],
        axis=1,
        keys=range(len(catalogue_dfs)),
    )
    df_merged_all.columns = df_merged_all.columns.map("{0[1]}_{0[0]}".format)
    df_merged_all = df_merged_all.sort_values(by="start_dates")
    df_merged_all = df_merged_all.reset_index()
    start_dates, end_dates = (
        np.array(df_merged_all["start_dates"]),
        np.array(df_merged_all["end_dates"]),
    )

    # calculate sum of changes
    mean_changes = np.array(
        df_merged_all[
            df_merged_all.columns.intersection(df_merged_all.filter(regex=("changes*")).columns.to_list())
        ].sum(axis=1)
    )
    # calculate sum of areas
    total_area = np.array(
        df_merged_all[df_merged_all.columns.intersection(df_merged_all.filter(regex=("areas*")).columns.to_list())].sum(
            axis=1
        )
    )
    # apply sum and square root to (squared) errors
    mean_uncertainties = np.sqrt(
        np.array(
            df_merged_all[
                df_merged_all.columns.intersection(df_merged_all.filter(regex=("errors*")).columns.to_list())
            ].sum(axis=1)
        ).astype(np.float64)
    )

    if unit.lower() == "mwe":
        # divide results in mwe my total_area
        # total_area = np.sum([ds.region.rgi6_area for ds in regional_results_catalogue.datasets])
        mean_changes = mean_changes / total_area
        mean_uncertainties = mean_uncertainties / total_area

    # make timeseries object with combined solution
    ts_data = TimeseriesData(
        start_dates=start_dates,
        end_dates=end_dates,
        changes=mean_changes,
        errors=mean_uncertainties,
        glacier_area_reference=None,
        glacier_area_observed=None,
        hydrological_correction_value=None,
        remarks=None,
    )
    # use this as a reference for filling metadata
    reference_dataset_for_metadata = regional_results_catalogue.datasets[0]

    return Timeseries(
        region=REGIONS["global"],
        data_group=GLAMBIE_DATA_GROUPS["combination"],
        data=ts_data,
        unit=reference_dataset_for_metadata.unit,
        uncertainty_level=reference_dataset_for_metadata.uncertainty_level,
    )


def _validate_regional_results_for_global_combination(catalogue: DataCatalogue) -> str:
    """Validate regional results and return their common unit.

    Parameters
    ----------
    catalogue : DataCatalogue
        Catalogue of regional results to validate.

    Returns
    -------
    str
        Common data unit.

    Raises
    ------
    ValueError
        If the catalogue is empty or contains incompatible units or uncertainty levels.
    """
    if not catalogue.datasets:
        raise ValueError("At least one regional result is required to combine global results.")
    if not catalogue.datasets_are_same_unit():
        raise ValueError("Regional results must all have the same unit.")
    if not catalogue.datasets_are_same_uncertainty_level(95):
        raise ValueError("Regional results must all be sigma-2 (95%) uncertainty level before combining globally.")
    unit = catalogue.datasets[0].unit
    if not isinstance(unit, str) or (unit != "mwe" and unit.lower() != "gt"):
        raise ValueError(f"Regional results must use mwe or Gt units; received {unit!r}.")
    if unit == "mwe" and any(not dataset.area_change_applied for dataset in catalogue.datasets):
        raise ValueError("Regional results in mwe must have area change applied before combining globally.")
    return unit
