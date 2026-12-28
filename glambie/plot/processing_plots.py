"""Generate diagnostic plots for GlaMBIE processing results."""

import matplotlib.pyplot as plt

from glambie.const.data_groups import GlambieDataGroup
from glambie.const.regions import RGIRegion
from glambie.data.data_catalogue import DataCatalogue
from glambie.data.timeseries import Timeseries
from glambie.plot.plot_helpers import (
    add_labels_axlines_and_title,
    finalise_save_to_file_and_close_plot,
    get_colours,
    plot_cumulative_timeseries_on_axis,
    plot_non_cumulative_timeseries_on_axis,
)
from glambie.processing.path_handling import OutputPathHandler
from glambie.processing.processing_helpers import (
    convert_datasets_to_monthly_grid,
    convert_datasets_to_unit_mwe,
    get_reduced_catalogue_to_date_window,
)


def plot_all_plots_for_region_data_group_processing(
    output_path_handler: OutputPathHandler,
    region: RGIRegion,
    data_group: GlambieDataGroup,
    data_catalogue_annual_raw: DataCatalogue,
    data_catalogue_trends_raw: DataCatalogue,
    data_catalogue_annual_homogenized: DataCatalogue,
    data_catalogue_annual_anomalies: DataCatalogue,
    timeseries_annual_combined: Timeseries,
    data_catalogue_trends_homogenized: DataCatalogue,
    data_catalogue_calibrated_series: DataCatalogue,
    timeseries_trend_combined: Timeseries,
    min_date: float,
    max_date: float,
    rgi_area_version: int,
) -> None:
    """Create the diagnostic plots for one region and data group.

    Parameters
    ----------
    output_path_handler : OutputPathHandler
        Handler for the output paths.
    region : RGIRegion
        Region being processed.
    data_group : GlambieDataGroup
        Data group being processed.
    data_catalogue_annual_raw : DataCatalogue
        Raw annual datasets.
    data_catalogue_trends_raw : DataCatalogue
        Raw long-term trend datasets.
    data_catalogue_annual_homogenized : DataCatalogue
        Homogenized annual datasets.
    data_catalogue_annual_anomalies : DataCatalogue
        Annual variability datasets.
    timeseries_annual_combined : Timeseries
        Combined annual timeseries.
    data_catalogue_trends_homogenized : DataCatalogue
        Homogenized long-term trend datasets.
    data_catalogue_calibrated_series : DataCatalogue
        Annual datasets calibrated with long-term trends.
    timeseries_trend_combined : Timeseries
        Combined long-term trend timeseries.
    min_date : float
        Earliest date to include in the plots.
    max_date : float
        Latest date to include in the plots.
    rgi_area_version : int
        Glacier inventory area version used for unit conversion.
    """
    plot_fp = output_path_handler.get_plot_output_file_path(
        region=region, data_group=data_group, plot_file_name="1_annual_input_data.png"
    )
    # if not all datasets are the same unit they need to be converted to mwe for plotting
    # otherwise the plots are very confusing
    if not data_catalogue_annual_raw.datasets_are_same_unit():  # annual
        data_catalogue_annual_raw = convert_datasets_to_unit_mwe(
            data_catalogue_annual_raw, rgi_area_version=rgi_area_version
        )
    if not data_catalogue_trends_raw.datasets_are_same_unit():  # trends
        data_catalogue_trends_raw = convert_datasets_to_unit_mwe(
            data_catalogue_trends_raw, rgi_area_version=rgi_area_version
        )

    # clip raw datasets to minimum and maximum, so that the plotting focuses on the desired period
    data_catalogue_annual_raw = get_reduced_catalogue_to_date_window(
        data_catalogue=data_catalogue_annual_raw, start_date=min_date, end_date=max_date
    )
    data_catalogue_trends_raw = get_reduced_catalogue_to_date_window(
        data_catalogue=data_catalogue_trends_raw, start_date=min_date, end_date=max_date
    )
    data_catalogue_annual_homogenized = get_reduced_catalogue_to_date_window(
        data_catalogue=data_catalogue_annual_homogenized,
        start_date=min_date,
        end_date=max_date,
    )
    data_catalogue_annual_anomalies = get_reduced_catalogue_to_date_window(
        data_catalogue=data_catalogue_annual_anomalies,
        start_date=min_date,
        end_date=max_date,
    )
    timeseries_annual_combined = timeseries_annual_combined.reduce_to_date_window(
        start_date=min_date, end_date=max_date
    )

    plot_raw_input_data_of_data_group(
        catalogue_raw=data_catalogue_annual_raw,
        trend_combined=timeseries_trend_combined,
        data_group=data_group,
        region=region,
        category="annual",
        output_filepath=plot_fp,
        plot_errors=False,
    )
    # Convert to same unit as annual datasets now
    data_catalogue_annual_raw = convert_datasets_to_unit_mwe(
        data_catalogue_annual_raw, rgi_area_version=rgi_area_version
    )
    plot_fp = output_path_handler.get_plot_output_file_path(
        region=region,
        data_group=data_group,
        plot_file_name="2_annual_homogenize_data_2.png",
    )
    plot_raw_and_homogenized_input_data_of_data_group(
        catalogue_raw=data_catalogue_annual_raw,
        catalogue_homogenized=data_catalogue_annual_homogenized,
        trend_combined=timeseries_trend_combined,
        data_group=data_group,
        region=region,
        category="annual",
        output_filepath=plot_fp,
        plot_errors=False,
    )
    plot_fp = output_path_handler.get_plot_output_file_path(
        region=region,
        data_group=data_group,
        plot_file_name="3_annual_homogenize_data.png",
    )
    plot_homogenized_input_data_of_data_group(
        catalogue_annual=data_catalogue_annual_homogenized,
        trend_combined=timeseries_trend_combined,
        data_group=data_group,
        region=region,
        output_filepath=plot_fp,
        plot_errors=False,
    )
    plot_fp = output_path_handler.get_plot_output_file_path(
        region=region, data_group=data_group, plot_file_name="4_annual_variability.png"
    )
    plot_annual_variability_of_data_group(
        catalogue_annual_anomalies=data_catalogue_annual_anomalies,
        timeseries_combined_annual=timeseries_annual_combined,
        data_group=data_group,
        region=region,
        output_filepath=plot_fp,
        plot_errors=False,
    )
    plot_fp = output_path_handler.get_plot_output_file_path(
        region=region, data_group=data_group, plot_file_name="5_trends_input_data.png"
    )
    plot_raw_input_data_of_data_group(
        catalogue_raw=data_catalogue_trends_raw,
        trend_combined=timeseries_trend_combined,
        data_group=data_group,
        region=region,
        category="trends",
        output_filepath=plot_fp,
        plot_errors=False,
    )
    data_catalogue_trends_raw = convert_datasets_to_monthly_grid(data_catalogue_trends_raw)
    data_catalogue_trends_raw = convert_datasets_to_unit_mwe(
        data_catalogue_trends_raw, rgi_area_version=rgi_area_version
    )
    plot_fp = output_path_handler.get_plot_output_file_path(
        region=region,
        data_group=data_group,
        plot_file_name="6_trends_homogenize_data.png",
    )
    plot_raw_and_homogenized_input_data_of_data_group(
        catalogue_raw=data_catalogue_trends_raw,
        catalogue_homogenized=data_catalogue_trends_homogenized,
        trend_combined=timeseries_trend_combined,
        data_group=data_group,
        region=region,
        category="trends",
        output_filepath=plot_fp,
        plot_errors=False,
    )
    plot_fp = output_path_handler.get_plot_output_file_path(
        region=region,
        data_group=data_group,
        plot_file_name="7_trends_recalibration.png",
    )
    plot_recalibration_of_annual_variability_with_trends(
        catalogue_trends=data_catalogue_trends_homogenized,
        catalogue_calibrated_series=data_catalogue_calibrated_series,
        trend_combined=timeseries_trend_combined,
        data_group=data_group,
        region=region,
        output_filepath=plot_fp,
        plot_errors=False,
    )
    plot_fp = output_path_handler.get_plot_output_file_path(
        region=region, data_group=data_group, plot_file_name="8_combined_result.png"
    )
    plot_recalibrated_result_of_data_group(
        catalogue_trends=data_catalogue_trends_homogenized,
        catalogue_calibrated_series=data_catalogue_calibrated_series,
        trend_combined=timeseries_trend_combined,
        data_group=data_group,
        region=region,
        output_filepath=plot_fp,
        plot_errors=False,
    )


def plot_raw_input_data_of_data_group(
    catalogue_raw: DataCatalogue,
    trend_combined: Timeseries,
    data_group: GlambieDataGroup,
    region: RGIRegion,
    category: str,
    output_filepath: str,
    plot_errors: bool = True,
) -> None:
    """Plot raw input datasets and their cumulative timeseries.

    Parameters
    ----------
    catalogue_raw : DataCatalogue
        Raw input datasets.
    trend_combined : Timeseries
        Combined long-term trend timeseries.
    data_group : GlambieDataGroup
        Data group represented by the datasets.
    region : RGIRegion
        Region represented by the datasets.
    category : str
        Label describing the dataset category.
    output_filepath : str
        Path where the plot will be saved.
    plot_errors : bool
        Whether to show dataset uncertainties.
    """
    _, axes = plt.subplots(2, 1, figsize=(11, 6))
    colours = get_colours(len(catalogue_raw.datasets))

    # plot non-cumulative timeseries
    for count, ds in enumerate(catalogue_raw.datasets):
        plot_non_cumulative_timeseries_on_axis(
            result_dataframe=ds.data.as_dataframe(),
            ax=axes[0],
            colour=colours[count],
            plot_errors=plot_errors,
            label="Dataset: " + ds.user_group,
        )

    # plot cumulative timeseries
    for count, ds in enumerate(catalogue_raw.datasets):
        plot_cumulative_timeseries_on_axis(
            timeseries=ds,
            ax=axes[1],
            colour=colours[count],
            plot_errors=plot_errors,
            linestyle="-",
            timeseries_for_vertical_adjustment=trend_combined,
            label="Dataset: " + ds.user_group,
        )

    unit = catalogue_raw.datasets[0].unit if catalogue_raw.datasets else "unknown"

    add_labels_axlines_and_title(
        axes=axes,
        unit=unit,
        legend_fontsize=7,
        title=f"{region.long_name} - {data_group.long_name} - {category}: raw input data",
    )
    finalise_save_to_file_and_close_plot(output_filepath)


def plot_raw_and_homogenized_input_data_of_data_group(
    catalogue_raw: DataCatalogue,
    catalogue_homogenized: DataCatalogue,
    trend_combined: Timeseries,
    data_group: GlambieDataGroup,
    region: RGIRegion,
    category: str,
    output_filepath: str,
    plot_errors: bool = True,
) -> None:
    """Compare raw and homogenized input datasets.

    Parameters
    ----------
    catalogue_raw : DataCatalogue
        Raw input datasets.
    catalogue_homogenized : DataCatalogue
        Homogenized input datasets.
    trend_combined : Timeseries
        Combined long-term trend timeseries.
    data_group : GlambieDataGroup
        Data group represented by the datasets.
    region : RGIRegion
        Region represented by the datasets.
    category : str
        Label describing the dataset category.
    output_filepath : str
        Path where the plot will be saved.
    plot_errors : bool
        Whether to show dataset uncertainties.
    """
    _, axes = plt.subplots(2, 1, figsize=(10, 6))
    colours = get_colours(max([len(catalogue_raw.datasets), len(catalogue_homogenized.datasets)]))

    # plot non-cumulative timeseries
    for count, ds in enumerate(catalogue_raw.datasets):
        plot_non_cumulative_timeseries_on_axis(
            result_dataframe=ds.data.as_dataframe(),
            ax=axes[0],
            colour=colours[count],
            plot_errors=plot_errors,
            label="Raw: " + ds.user_group,
            linestyle=(0, (1, 1)),
        )

    for count, ds in enumerate(catalogue_homogenized.datasets):
        plot_non_cumulative_timeseries_on_axis(
            result_dataframe=ds.data.as_dataframe(),
            ax=axes[0],
            colour=colours[count],
            linestyle="-",
            plot_errors=plot_errors,
            label="Homog.: " + ds.user_group,
        )

    # plot cumulative timeseries
    for count, ds_raw in enumerate(catalogue_raw.datasets):
        plot_cumulative_timeseries_on_axis(
            timeseries=ds_raw,
            ax=axes[1],
            colour=colours[count],
            plot_errors=plot_errors,
            linestyle=(0, (1, 1)),
            timeseries_for_vertical_adjustment=trend_combined,
            label="Raw: " + ds_raw.user_group,
        )
    for count, ds_homog in enumerate(catalogue_homogenized.datasets):
        plot_cumulative_timeseries_on_axis(
            timeseries=ds_homog,
            ax=axes[1],
            colour=colours[count],
            plot_errors=plot_errors,
            linestyle="-",
            timeseries_for_vertical_adjustment=trend_combined,
            label="Homog.: " + ds_homog.user_group,
        )

    add_labels_axlines_and_title(
        axes=axes,
        unit=trend_combined.unit,
        legend_fontsize=7,
        title=f"{region.long_name} - {data_group.long_name} - {category}: raw input data",
    )
    finalise_save_to_file_and_close_plot(output_filepath)


def plot_homogenized_input_data_of_data_group(
    catalogue_annual: DataCatalogue,
    trend_combined: Timeseries,
    data_group: GlambieDataGroup,
    region: RGIRegion,
    output_filepath: str,
    plot_errors: bool = True,
) -> None:
    """Plot homogenized annual datasets and their cumulative timeseries.

    Parameters
    ----------
    catalogue_annual : DataCatalogue
        Homogenized annual datasets.
    trend_combined : Timeseries
        Combined long-term trend timeseries.
    data_group : GlambieDataGroup
        Data group represented by the datasets.
    region : RGIRegion
        Region represented by the datasets.
    output_filepath : str
        Path where the plot will be saved.
    plot_errors : bool
        Whether to show dataset uncertainties.
    """
    _, axes = plt.subplots(2, 1, figsize=(10, 6))
    colours = get_colours(len(catalogue_annual.datasets))

    # plot non-cumulative timeseries
    for count, ds in enumerate(catalogue_annual.datasets):
        plot_non_cumulative_timeseries_on_axis(
            result_dataframe=ds.data.as_dataframe(),
            ax=axes[0],
            colour=colours[count],
            plot_errors=plot_errors,
            label="Dataset: " + ds.user_group,
        )

    # plot cumulative timeseries
    for count, ds in enumerate(catalogue_annual.datasets):
        plot_cumulative_timeseries_on_axis(
            timeseries=ds,
            ax=axes[1],
            colour=colours[count],
            plot_errors=plot_errors,
            linestyle="-",
            timeseries_for_vertical_adjustment=trend_combined,
            label="Dataset: " + ds.user_group,
        )

    add_labels_axlines_and_title(
        axes=axes,
        unit=catalogue_annual.datasets[0].unit,
        legend_fontsize=7,
        title=f"{region.long_name} - {data_group.long_name}: homogenized input data",
    )
    finalise_save_to_file_and_close_plot(output_filepath)


def plot_annual_variability_of_data_group(
    catalogue_annual_anomalies: DataCatalogue,
    timeseries_combined_annual: Timeseries,
    data_group: GlambieDataGroup,
    region: RGIRegion,
    output_filepath: str,
    plot_errors: bool = True,
) -> None:
    """Plot annual variability datasets and their combined result.

    Parameters
    ----------
    catalogue_annual_anomalies : DataCatalogue
        Annual variability datasets.
    timeseries_combined_annual : Timeseries
        Combined annual variability timeseries.
    data_group : GlambieDataGroup
        Data group represented by the datasets.
    region : RGIRegion
        Region represented by the datasets.
    output_filepath : str
        Path where the plot will be saved.
    plot_errors : bool
        Whether to show dataset uncertainties.
    """
    _, axes = plt.subplots(2, 1, figsize=(10, 6))
    colours = get_colours(len(catalogue_annual_anomalies.datasets))

    # plot non-cumulative timeseries
    for count, ds in enumerate(catalogue_annual_anomalies.datasets):
        plot_non_cumulative_timeseries_on_axis(
            result_dataframe=ds.data.as_dataframe(),
            ax=axes[0],
            colour=colours[count],
            plot_errors=plot_errors,
            label="Dataset: " + ds.user_group,
        )

    # plot non-cumulative timeseries - combined solution
    plot_non_cumulative_timeseries_on_axis(
        result_dataframe=timeseries_combined_annual.data.as_dataframe(),
        ax=axes[0],
        colour="black",
        linestyle="--",
        plot_errors=plot_errors,
    )
    axes[0].plot(
        [],
        [],
        label=f"{data_group.long_name} - combined solution",
        color="black",
        linestyle="--",
    )

    # plot cumulative timeseries
    for count, ds in enumerate(catalogue_annual_anomalies.datasets):
        plot_cumulative_timeseries_on_axis(
            timeseries=ds,
            ax=axes[1],
            colour=colours[count],
            plot_errors=plot_errors,
            linestyle="-",
            timeseries_for_vertical_adjustment=timeseries_combined_annual,
            label="Dataset: " + ds.user_group,
        )

    plot_cumulative_timeseries_on_axis(
        timeseries=timeseries_combined_annual,
        ax=axes[1],
        colour="black",
        plot_errors=plot_errors,
        linestyle="--",
        timeseries_for_vertical_adjustment=None,
        label=f"{data_group.long_name} - combined solution",
    )

    add_labels_axlines_and_title(
        axes=axes,
        unit=catalogue_annual_anomalies.datasets[0].unit,
        legend_fontsize=7,
        title=f"{region.long_name} - {data_group.long_name}: annual anomalies",
    )
    finalise_save_to_file_and_close_plot(output_filepath)


def plot_recalibration_of_annual_variability_with_trends(
    catalogue_trends: DataCatalogue,
    catalogue_calibrated_series: DataCatalogue,
    trend_combined: Timeseries,
    data_group: GlambieDataGroup,
    region: RGIRegion,
    output_filepath: str,
    plot_errors: bool = True,
) -> None:
    """Plot annual variability recalibrated with long-term trends.

    Parameters
    ----------
    catalogue_trends : DataCatalogue
        Long-term trend datasets.
    catalogue_calibrated_series : DataCatalogue
        Annual datasets calibrated with long-term trends.
    trend_combined : Timeseries
        Combined long-term trend timeseries.
    data_group : GlambieDataGroup
        Data group represented by the datasets.
    region : RGIRegion
        Region represented by the datasets.
    output_filepath : str
        Path where the plot will be saved.
    plot_errors : bool
        Whether to show dataset uncertainties.
    """
    _, axes = plt.subplots(2, 1, figsize=(10, 6))
    colours = get_colours(len(catalogue_trends.datasets))

    # plot non-cumulative timeseries
    # Note: catalogue_trends and catalogue_calibrated_series may have different lengths
    # for gravimetry data where trend datasets are aggregated differently than annual datasets.
    # Only pair up datasets that exist in both catalogues.
    min_length = min(len(catalogue_trends.datasets), len(catalogue_calibrated_series.datasets))
    for count in range(min_length):
        ds_trend = catalogue_trends.datasets[count]
        ds_annual = catalogue_calibrated_series.datasets[count]
        plot_non_cumulative_timeseries_on_axis(
            result_dataframe=ds_trend.data.as_dataframe(),
            ax=axes[0],
            colour=colours[count],
            label="Trend: " + ds_trend.user_group,
            plot_errors=plot_errors,
        )
        plot_non_cumulative_timeseries_on_axis(
            result_dataframe=ds_annual.data.as_dataframe(),
            ax=axes[0],
            colour=colours[count],
            linestyle="--",
            label="Calibrated annual: " + ds_annual.user_group,
            plot_errors=plot_errors,
        )

    # plot cumulative
    for count in range(min_length):
        trends = catalogue_trends.datasets[count]
        annual = catalogue_calibrated_series.datasets[count]
        plot_cumulative_timeseries_on_axis(
            timeseries=trends,
            ax=axes[1],
            colour=colours[count],
            plot_errors=plot_errors,
            timeseries_for_vertical_adjustment=trend_combined,
            label="Trend: " + trends.user_group,
        )
        plot_cumulative_timeseries_on_axis(
            timeseries=annual,
            ax=axes[1],
            colour=colours[count],
            plot_errors=plot_errors,
            linestyle="--",
            timeseries_for_vertical_adjustment=trend_combined,
            label="Calibrated annual: " + annual.user_group,
        )

    add_labels_axlines_and_title(
        axes=axes,
        unit=catalogue_trends.datasets[0].unit,
        title=f"{region.long_name} - {data_group.long_name}: recalibration with trends",
        legend_fontsize=7,
    )

    add_labels_axlines_and_title(
        axes=axes,
        unit=catalogue_trends.datasets[0].unit,
        legend_fontsize=7,
        title=f"{region.long_name} - {data_group.long_name}: recalibration with trends",
    )
    finalise_save_to_file_and_close_plot(output_filepath)


def plot_recalibrated_result_of_data_group(
    catalogue_trends: DataCatalogue,
    catalogue_calibrated_series: DataCatalogue,
    trend_combined: Timeseries,
    data_group: GlambieDataGroup,
    region: RGIRegion,
    output_filepath: str,
    plot_errors: bool = True,
) -> None:
    """Plot the recalibrated result for one data group.

    Parameters
    ----------
    catalogue_trends : DataCatalogue
        Long-term trend datasets.
    catalogue_calibrated_series : DataCatalogue
        Annual datasets calibrated with long-term trends.
    trend_combined : Timeseries
        Combined long-term trend timeseries.
    data_group : GlambieDataGroup
        Data group represented by the datasets.
    region : RGIRegion
        Region represented by the datasets.
    output_filepath : str
        Path where the plot will be saved.
    plot_errors : bool
        Whether to show dataset uncertainties.
    """
    _, axes = plt.subplots(2, 1, figsize=(10, 6))
    colours = get_colours(len(catalogue_trends.datasets))

    # plot non-cumulative
    for count, ds in enumerate(catalogue_calibrated_series.datasets):
        plot_non_cumulative_timeseries_on_axis(
            result_dataframe=ds.data.as_dataframe(),
            ax=axes[0],
            colour=colours[count],
            linestyle="--",
            label="Calibrated annual series: " + ds.user_group + " (" + ds.data_group.name + ")",
            plot_errors=plot_errors,
        )

    plot_non_cumulative_timeseries_on_axis(
        result_dataframe=trend_combined.data.as_dataframe(),
        ax=axes[0],
        colour="black",
        linestyle="--",
        label="Reconciled solution",
        plot_errors=plot_errors,
    )

    # plot cumulative
    for count, timeseries in enumerate(catalogue_calibrated_series.datasets):
        plot_cumulative_timeseries_on_axis(
            timeseries=timeseries,
            ax=axes[1],
            colour=colours[count],
            plot_errors=plot_errors,
            linestyle="--",
            timeseries_for_vertical_adjustment=trend_combined,
            label=f"Calibrated annual series: {timeseries.user_group}",
        )

    plot_cumulative_timeseries_on_axis(
        timeseries=trend_combined,
        ax=axes[1],
        colour="black",
        plot_errors=plot_errors,
        linestyle="--",
        timeseries_for_vertical_adjustment=None,
        label="Reconciled solution",
    )

    add_labels_axlines_and_title(
        axes=axes,
        unit=catalogue_trends.datasets[0].unit,
        legend_fontsize=7,
        title=f"{region.long_name} - {data_group.long_name}: combined solution",
    )
    finalise_save_to_file_and_close_plot(output_filepath)


def plot_combination_of_sources_within_region(
    catalogue_results: DataCatalogue,
    combined_timeseries: Timeseries,
    region: RGIRegion,
    output_filepath: str,
    plot_errors: bool = True,
) -> None:
    """Plot regional source combinations and the combined estimate.

    Parameters
    ----------
    catalogue_results : DataCatalogue
        Regional source datasets.
    combined_timeseries : Timeseries
        Combined regional timeseries.
    region : RGIRegion
        Region represented by the datasets.
    output_filepath : str
        Path where the plot will be saved.
    plot_errors : bool
        Whether to show dataset uncertainties.
    """
    _, axes = plt.subplots(2, 1, figsize=(10, 6))
    colours = get_colours(len(catalogue_results.datasets))

    # plot non-cumulative
    for count, df in enumerate(catalogue_results.datasets):
        plot_non_cumulative_timeseries_on_axis(
            result_dataframe=df.data.as_dataframe(),
            ax=axes[0],
            colour=colours[count],
            label=f"{df.data_group.long_name}",
            plot_errors=plot_errors,
        )

    # plot non-cumulative combined solution
    plot_non_cumulative_timeseries_on_axis(
        result_dataframe=combined_timeseries.data.as_dataframe(),
        ax=axes[0],
        colour="black",
        linestyle="--",
        label="Reconciled estimate",
        plot_errors=plot_errors,
    )

    # plot cumulative timeseries
    for count, timeseries in enumerate(catalogue_results.datasets):
        plot_cumulative_timeseries_on_axis(
            timeseries=timeseries,
            ax=axes[1],
            colour=colours[count],
            plot_errors=plot_errors,
            linestyle="-",
            timeseries_for_vertical_adjustment=combined_timeseries,
            label=f"{timeseries.data_group.long_name} - solution",
        )

    # plot combined solution
    plot_cumulative_timeseries_on_axis(
        timeseries=combined_timeseries,
        ax=axes[1],
        colour="black",
        plot_errors=plot_errors,
        linestyle="-",
        timeseries_for_vertical_adjustment=None,
        label="Reconciled estimate",
    )

    add_labels_axlines_and_title(
        axes=axes,
        unit=combined_timeseries.unit,
        title=f"{region.long_name}: combined estimate",
        legend_fontsize=7,
    )
    finalise_save_to_file_and_close_plot(output_filepath)


def plot_combination_of_regions_to_global(
    catalogue_region_results: DataCatalogue,
    global_timeseries: Timeseries | None,
    region: RGIRegion,
    output_filepath: str,
    plot_errors: bool = True,
) -> None:
    """Plot regional inputs and the global estimate.

    Parameters
    ----------
    catalogue_region_results : DataCatalogue
        Regional result datasets.
    global_timeseries : Timeseries | None
        Combined global timeseries, if available.
    region : RGIRegion
        Region represented by the datasets.
    output_filepath : str
        Path where the plot will be saved.
    plot_errors : bool
        Whether to show dataset uncertainties.
    """
    _, axes = plt.subplots(2, 1, figsize=(10, 6))
    colours = get_colours(len(catalogue_region_results.datasets))

    for count, timeseries in enumerate(catalogue_region_results.datasets):
        plot_non_cumulative_timeseries_on_axis(
            result_dataframe=timeseries.data.as_dataframe(),
            ax=axes[0],
            colour=colours[count],
            label=timeseries.region.long_name,
            plot_errors=plot_errors,
        )

    # plot combined solution
    if global_timeseries is not None:
        plot_non_cumulative_timeseries_on_axis(
            result_dataframe=global_timeseries.data.as_dataframe(),
            ax=axes[0],
            colour="black",
            linestyle="--",
            label="Global estimate",
            plot_errors=plot_errors,
        )

    # plot cumulative timeseries
    for count, timeseries in enumerate(catalogue_region_results.datasets):
        plot_cumulative_timeseries_on_axis(
            timeseries=timeseries,
            ax=axes[1],
            colour=colours[count],
            plot_errors=plot_errors,
            linestyle="-",
            timeseries_for_vertical_adjustment=global_timeseries,
            label=f"{timeseries.region.long_name}",
        )

    # plot combined solution
    if global_timeseries is not None:
        plot_cumulative_timeseries_on_axis(
            timeseries=global_timeseries,
            ax=axes[1],
            colour="black",
            plot_errors=plot_errors,
            linestyle="-",
            timeseries_for_vertical_adjustment=None,
            label="Global estimate",
        )

    unit = global_timeseries.unit if global_timeseries is not None else catalogue_region_results.datasets[0].unit

    add_labels_axlines_and_title(
        axes=axes,
        unit=unit,
        title=f"{region.long_name}: combined estimate",
        legend_fontsize=7,
    )
    finalise_save_to_file_and_close_plot(output_filepath)
