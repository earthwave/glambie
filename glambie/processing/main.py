import logging
from glambie.config.config_classes import GlambieRunConfig
from glambie.data.data_catalogue import DataCatalogue
from glambie.processing.process_regional_results import (
    run_one_region,
    combine_within_one_region,
)
from glambie.processing.process_regional_results import (
    convert_and_save_one_region_to_gigatonnes,
)
from glambie.processing.path_handling import OutputPathHandler
from glambie.processing.process_global_results import run_global_results
from typing import Tuple

from glambie.util.version_helpers import get_glambie_bucket_name

log = logging.getLogger(__name__)


def run_glambie_assessment(
    glambie_run_config: GlambieRunConfig, output_path_handler: OutputPathHandler
):
    """
    Runs the glambie assessment algorithm

    Parameters
    ----------
    glambie_run_config : GlambieRunConfig
        Glambie run config object, which specifies the run parameters
    output_path_handler : OutputPathHandler
        Run output handler. If None, no plots/csvs etc. will be saved out.
    """
    glambie_bucket_name = get_glambie_bucket_name(glambie_run_config.glambie_version)
    # save out configs
    if output_path_handler is not None:
        glambie_run_config.save_to_yaml(
            output_path_handler.get_config_output_folder_path()
        )

    # load catalogue
    data_catalogue_original = DataCatalogue.from_glambie_submission_system(glambie_bucket_name=glambie_bucket_name)
    data_catalogue_original.load_all_data()

    # Initial homogenisation of datasets in data catalogue
    # Convert all datasets to sigma 2 (95%) uncertainty level
    data_catalogue = data_catalogue_original.convert_all_datasets_to_uncertainty_level(95)

    # Spatial homogenisation: Convert all datasets to the same RGI area version, as specified in the config file
    data_catalogue = data_catalogue.convert_all_datasets_to_rgi_area_version(
        glambie_run_config.rgi_area_version
    )

    # run regional results
    results_catalogue_combined_per_region_mwe, _ = _run_regional_results(
        glambie_run_config,
        data_catalogue,
        output_path_handler=output_path_handler,
    )

    # run global results
    if len(results_catalogue_combined_per_region_mwe.datasets) > 0:
        run_global_results(
            glambie_run_config=glambie_run_config,
            regional_results_catalogue=results_catalogue_combined_per_region_mwe,
            original_data_catalogue=data_catalogue_original,
            output_path_handler=output_path_handler,
        )


def _run_regional_results(
    glambie_run_config: GlambieRunConfig,
    data_catalogue: DataCatalogue,
    output_path_handler: OutputPathHandler,
) -> Tuple[DataCatalogue, DataCatalogue]:
    """
    Runs the algorithm within each individual region

    Parameters
    ----------
    glambie_run_config : GlambieRunConfig
        Glambie run config object, which specifies the run parameters
    data_catalogue : DataCatalogue
        Data Catalogue with all input datasets
    output_path_handler : OutputPathHandler
        Run output handler. If None, no plots/csvs etc. will be saved out.

    Returns
    -------
    Tuple[DataCatalogue, DataCatalogue]
        - Data Catalogue with regional results. Contains one timeseries per region specified to run within the config.
        First element is in unit mwe, second element is in unit Gt
    """
    # Run per region
    combined_regional_results_mwe = []
    combined_regional_results_gt = []
    for region_config in glambie_run_config.regions:
        log.info("Starting to process region=%s", region_config.region_name)
        results_one_region = run_one_region(
            glambie_run_config=glambie_run_config,
            region_config=region_config,
            data_catalogue=data_catalogue,
            output_path_handler=output_path_handler,
        )

        # get combined regional results combining the individual data group results
        if len(results_one_region) > 0:
            # results in mwe
            combined_results_mwe = combine_within_one_region(
                results_one_region, output_path_handler
            )
            combined_regional_results_mwe.append(combined_results_mwe)
            # results in gt
            _, combined_results_gt = convert_and_save_one_region_to_gigatonnes(
                catalogue_data_group_results=results_one_region,
                combined_region_timeseries=combined_results_mwe,
                output_path_handler=output_path_handler,
                rgi_area_version=glambie_run_config.rgi_area_version,
                area_change_type=glambie_run_config.area_change_type,
            )
            combined_regional_results_gt.append(combined_results_gt)

    catalogue_combined_regional_results_mwe = DataCatalogue.from_list(
        combined_regional_results_mwe
    )
    catalogue_combined_regional_results_gt = DataCatalogue.from_list(
        combined_regional_results_gt
    )

    return (
        catalogue_combined_regional_results_mwe,
        catalogue_combined_regional_results_gt,
    )
