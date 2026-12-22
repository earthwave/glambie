"""Shared Matplotlib utilities for GlaMBIE plots."""

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.lines import Line2D

from glambie.data.timeseries import Timeseries
from glambie.util.timeseries_helpers import resample_1d_array, timeseries_as_months

COLOURS = ["red", "blue", "gold", "green", "orange", "teal", "pink", "purple"]


def get_colours(number_of_colours: int) -> list[str]:
    """
    Calculate and return a list of Matplotlib colours using COLOURS.

    If more colours needed they are generated from the Spectral colour map.

    Parameters
    ----------
    number_of_colours : int
        number of colours needed

    Returns
    -------
    list[str]
        list with names and hex codes of colours
    """
    if number_of_colours > len(COLOURS):
        number_of_colours_needed = number_of_colours - len(COLOURS)
        cmap = mpl.pyplot.get_cmap("Spectral", number_of_colours_needed)
        colour_list_hex = [mpl.colors.rgb2hex(cmap(i)) for i in range(number_of_colours_needed)]
        return [*COLOURS, *colour_list_hex]
    return COLOURS[:number_of_colours]


def autoscale_y_axis(ax: Axes, margin: float = 0.1) -> None:
    """
    Rescale the y-axis to the data visible within the current x-axis limits.

    Call this function after changing the x-axis limits.

    Parameters
    ----------
    ax : Axes
        Matplotlib axes to rescale.
    margin : float
        the fraction of the total height of the y-data to pad the upper and lower ylims, by default 0.1
    """

    def get_bottom_top(line: Line2D) -> tuple[float, float]:
        xd = line.get_xdata()
        yd = line.get_ydata()
        lo, hi = ax.get_xlim()
        y_displayed = yd[((xd > lo) & (xd < hi))]
        h = np.max(y_displayed) - np.min(y_displayed)
        bot = np.min(y_displayed) - margin * h
        top = np.max(y_displayed) + margin * h
        return bot, top

    lines = ax.get_lines()
    bot, top = np.inf, -np.inf

    for line in lines:
        new_bot, new_top = get_bottom_top(line)
        if new_bot < bot:
            bot = new_bot
        if new_top > top:
            top = new_top

    ax.set_ylim(bot, top)


def apply_vertical_adjustment_for_cumulative_plot(
    timeseries_to_adjust: pd.DataFrame, reference_timeseries: pd.DataFrame
) -> pd.DataFrame:
    """
    Calculate a vertical adjustment for a cumulative series.

    Base the start of a timeseries on a reference dataset.

    Parameters
    ----------
    timeseries_to_adjust : pd.DataFrame
        DataFrame of the timeseries that should be vertically adjusted
    reference_timeseries : pd.DataFrame
        DataFrame of a reference timeseries for calculating vertical adjustment with cumulative timeseries

    Returns
    -------
    pd.DataFrame
        vertical adjusted cumulative timeseries
    """
    adjustment = None
    # get adjustment date onto monthly grid
    adjustment_date = timeseries_as_months([timeseries_to_adjust.dates.iloc[0]])[0]

    if (adjustment_date >= min(reference_timeseries.dates)) and (adjustment_date <= max(reference_timeseries.dates)):
        # this means we adjust the first date of the adjustment series to the change of the reference series
        # at the corresponding date

        # read adjustment at specific date
        row = reference_timeseries[reference_timeseries.dates == adjustment_date]
        if len(row) == 1:
            adjustment = row.iloc[0].changes
        # else need to upsample reference timeseries to monthly changes
        else:
            monthly_grid = timeseries_as_months(np.array(reference_timeseries.dates))
            changes = resample_1d_array(
                np.array(reference_timeseries.dates),
                np.array(reference_timeseries.changes),
                monthly_grid,
            )
            ts_new = pd.DataFrame({"dates": monthly_grid, "changes": changes})
            # handle Nan values, e.g. when there is a gap in the timeseries
            ts_new = ts_new.bfill()
            adjustment = ts_new[ts_new.dates == adjustment_date].iloc[0].changes
    else:
        # this means we adjust the adjustment series at the first date of the reference series
        adjustment_date = timeseries_as_months([reference_timeseries.dates.iloc[0]])[0]

        # read adjustment at specific date
        row = timeseries_to_adjust[timeseries_to_adjust.dates == adjustment_date]
        if len(row) >= 1:
            adjustment = -row.iloc[0].changes
        # else need to upsample reference timeseries to monthly changes
        else:
            monthly_grid = timeseries_as_months(np.array(timeseries_to_adjust.dates))
            changes = resample_1d_array(
                np.array(timeseries_to_adjust.dates),
                np.array(timeseries_to_adjust.changes),
                monthly_grid,
            )
            ts_new = pd.DataFrame({"dates": monthly_grid, "changes": changes})
            adjustment = -ts_new[ts_new.dates == adjustment_date].iloc[0].changes

    adjusted_timeseries = timeseries_to_adjust.copy()
    adjusted_timeseries.changes = adjusted_timeseries.changes + adjustment

    return adjusted_timeseries


def plot_non_cumulative_timeseries_on_axis(
    result_dataframe: pd.DataFrame,
    ax: Axes,
    colour: str,
    label: str = "",
    linestyle: str = "-",
    plot_errors: bool = True,
) -> None:
    """
    Plot a non-cumulative dataframe on an axis.

    Parameters
    ----------
    result_dataframe : pd.DataFrame
        Dataframe to be plotted
    ax : Axes
        matplotlib axis to be plotted on
    colour : str
        hex colour for plot
    label : str
        label of dataset, by default ""
    linestyle : str
        plot linestyle, by default "-" (solid)
    plot_errors : bool
        if true, uncertainty bounds are plotted, by default True
    """
    start_dates = result_dataframe["start_dates"].to_numpy()
    end_dates = result_dataframe["end_dates"].to_numpy()
    time_periods = end_dates - start_dates
    changes_per_year = result_dataframe["changes"].to_numpy() / time_periods
    segments = np.stack(
        (
            np.column_stack((start_dates, changes_per_year)),
            np.column_stack((end_dates, changes_per_year)),
        ),
        axis=1,
    )
    ax.add_collection(LineCollection(segments, colors=colour, linestyles=linestyle))

    if plot_errors:
        errors_per_year = result_dataframe["errors"].to_numpy() / time_periods
        polygons = np.stack(
            (
                np.column_stack((start_dates, changes_per_year - errors_per_year)),
                np.column_stack((start_dates, changes_per_year + errors_per_year)),
                np.column_stack((end_dates, changes_per_year + errors_per_year)),
                np.column_stack((end_dates, changes_per_year - errors_per_year)),
            ),
            axis=1,
        )
        ax.add_collection(PolyCollection(polygons, facecolors=colour, edgecolors="none", alpha=0.15))
    ax.autoscale_view()
    # plot label
    ax.plot([], [], label=label, color=colour)


def plot_cumulative_timeseries_on_axis(
    timeseries: Timeseries,
    ax: Axes,
    colour: str,
    timeseries_for_vertical_adjustment: Timeseries | None = None,
    label: str = "",
    linestyle: str = "-",
    plot_errors: bool = True,
) -> None:
    """
    Plot a Timeseries as a cumulative timeseries on an axis.

    Parameters
    ----------
    timeseries : Timeseries
        Timeseries object to be plotted
    ax : Axes
        matplotlib axis to be plotted on
    colour : str
        hex colour for plot
    timeseries_for_vertical_adjustment : Timeseries | None
        timeseries to do a vertical adjustment with, by default None
    label : str
        label of dataset, by default ""
    linestyle : str
        plot linestyle, by default "-" (solid)
    plot_errors : bool
        if true, uncertainty bounds are plotted, by default True
    """
    df_cum_trend = timeseries.data.as_cumulative_timeseries()
    if timeseries_for_vertical_adjustment is not None:
        df_combined_cum_trend = timeseries_for_vertical_adjustment.data.as_cumulative_timeseries()
        df_cum_trend["changes"] = apply_vertical_adjustment_for_cumulative_plot(
            df_cum_trend, df_combined_cum_trend
        ).changes
    ax.plot(
        df_cum_trend["dates"],
        df_cum_trend["changes"],
        label=label,
        color=colour,
        linestyle=linestyle,
    )
    if plot_errors:
        ax.fill_between(
            df_cum_trend["dates"],
            df_cum_trend["changes"] + df_cum_trend["errors"],
            df_cum_trend["changes"] - df_cum_trend["errors"],
            alpha=0.15,
            color=colour,
        )


def finalise_save_to_file_and_close_plot(output_filepath: str) -> None:
    """
    Apply tight_layout, save the figure, and close it.

    Parameters
    ----------
    output_filepath : str
        absolute path for output plot
    """
    plt.tight_layout()
    plt.savefig(output_filepath)
    plt.close()


def add_labels_axlines_and_title(
    axes: np.ndarray,
    unit: str,
    title: str,
    legend_fontsize: int = 9,
    legend_outside_plot: bool = True,
) -> None:
    """
    Add labels, a legend, and a title to the plot.

    Also add a horizontal line at zero.
    - Adds labels to axes with units
    - Adds title
    - Adds legend
    - Adds a horizontal axhline at 0

    Parameters
    ----------
    axes : np.ndarray
        axes object with two axis, axes[0] shows non-cumulative timeseries, axes[1] shows the cumulative timeseries
    unit : str
        unit for label description, e.g. 'Gt'
    title : str
        plot title
    legend_fontsize : int
        legend font size, by default 9
    legend_outside_plot : bool
        if True the legend is plotted outside the plot. good for when there are many datasets in on plot
        by default True
    """
    axes[0].set_title(title)
    axes[0].axhline(0, color="grey", linewidth=0.9, linestyle="--")
    axes[0].set_xlabel("Time")
    axes[0].set_ylabel(f"Change [{unit} per year]")
    axes[1].axhline(0, color="grey", linewidth=0.9, linestyle="--")
    if legend_outside_plot:
        axes[1].legend(bbox_to_anchor=(1.04, 1), borderaxespad=0, fontsize=legend_fontsize)
    else:
        axes[1].legend(fontsize=legend_fontsize)
    axes[1].set_xlabel("Time")
    axes[1].set_ylabel(f"Cumulative change [{unit}]")
