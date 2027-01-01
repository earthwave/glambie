"""Handy functions to help making plots."""

import matplotlib as mpl
import matplotlib.axes
import matplotlib.figure
import matplotlib.lines
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from glambie.data.timeseries import Timeseries
from glambie.util.timeseries_helpers import resample_1d_array, timeseries_as_months

COLOURS = ["red", "blue", "gold", "green", "orange", "teal", "pink", "purple"]

TITLE_FONTSIZE = 16
LABEL_FONTSIZE = 12
TICK_LABEL_FONTSIZE = 11
ANNUAL_VARIABILITY_MIN_PERIOD = 0.75


def get_colours(number_of_colours: int) -> list[str]:
    """
    Return a list of colours for matplotlib using 'COLOURS'.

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


def autoscale_y_axis(ax: mpl.axes.Axes, margin: float = 0.1) -> None:
    """
    Rescale the y-axis based on visible data.

    This function rescales the y-axis based on the data that is visible given
    the current xlim of the axis. Can be used after changing x-axis to rescale
    y-axis.

    Parameters
    ----------
    ax : mpl.axes.Axes
        a matplotlib axes object
    margin : float
        the fraction of the total height of the y-data to pad the upper and
        lower ylims, by default 0.1
    """

    def get_bottom_top(line: mpl.lines.Line2D) -> tuple[float, float]:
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


def create_three_panel_plot(
    figsize: tuple[float, float] = (12, 11.5),
    height_ratios: tuple[float, float, float] = (1.25, 1.05, 1.6),
) -> tuple[mpl.figure.Figure, np.ndarray]:
    """
    Create a taller three-panel plot with a shared x-axis and no gap between panels.

    Parameters
    ----------
    figsize : tuple[float, float]
        matplotlib figure size, by default (12, 11.5)
    height_ratios : tuple[float, float, float]
        relative panel heights, by default (1.25, 1.05, 1.6)

    Returns
    -------
    tuple[mpl.figure.Figure, np.ndarray]
        figure and three stacked axes
    """
    figure, axes = plt.subplots(
        3,
        1,
        figsize=figsize,
        sharex=True,
        gridspec_kw={"height_ratios": height_ratios},
    )
    figure.patch.set_facecolor("white")
    for ax in axes:
        ax.patch.set_facecolor("white")
    figure.subplots_adjust(hspace=0.0)
    return figure, axes


def create_two_panel_plot(
    figsize: tuple[float, float] = (12, 8.8),
    height_ratios: tuple[float, float] = (1.1, 1.45),
) -> tuple[mpl.figure.Figure, np.ndarray]:
    """
    Create a two-panel plot with a shared x-axis and no gap between panels.

    Parameters
    ----------
    figsize : tuple[float, float]
        matplotlib figure size, by default (12, 8.8)
    height_ratios : tuple[float, float]
        relative panel heights, by default (1.1, 1.45)

    Returns
    -------
    tuple[mpl.figure.Figure, np.ndarray]
        figure and two stacked axes
    """
    figure, axes = plt.subplots(
        2,
        1,
        figsize=figsize,
        sharex=True,
        gridspec_kw={"height_ratios": height_ratios},
    )
    figure.patch.set_facecolor("white")
    for ax in axes:
        ax.patch.set_facecolor("white")
    figure.subplots_adjust(hspace=0.0)
    return figure, axes


def get_annual_variability_ylim(
    dataframes: list[pd.DataFrame],
    min_period: float = ANNUAL_VARIABILITY_MIN_PERIOD,
    min_padding: float = 1.0,
    padding_fraction: float = 0.15,
) -> tuple[float, float] | None:
    """
    Estimate rate-axis limits representative of annual variability.

    Parameters
    ----------
    dataframes : list[pd.DataFrame]
        timeseries dataframes to inspect
    min_period : float
        minimum interval length to treat as annual-scale variability, by default 0.75
    min_padding : float
        minimum padding to add around the focus range, by default 1.0
    padding_fraction : float
        fractional padding relative to the focus span, by default 0.15

    Returns
    -------
    tuple[float, float] | None
        y-limits for the zoomed annual-variability panel
    """
    focus_rates = []
    fallback_rates = []

    for dataframe in dataframes:
        if len(dataframe) == 0:
            continue
        time_period = dataframe["end_dates"] - dataframe["start_dates"]
        valid_mask = np.isfinite(time_period) & (time_period != 0) & np.isfinite(dataframe["changes"])
        if not valid_mask.any():
            continue
        rates = dataframe.loc[valid_mask, "changes"] / time_period.loc[valid_mask]
        fallback_rates.extend(rates.tolist())
        annual_mask = valid_mask & (time_period >= min_period)
        if annual_mask.any():
            focus_rates.extend((dataframe.loc[annual_mask, "changes"] / time_period.loc[annual_mask]).tolist())

    selected_rates = focus_rates if focus_rates else fallback_rates
    if not selected_rates:
        return None

    focus_min = min(selected_rates)
    focus_max = max(selected_rates)
    focus_span = focus_max - focus_min
    focus_padding = max(min_padding, focus_span * padding_fraction)
    return focus_min - focus_padding, focus_max + focus_padding


def add_vertical_year_lines(
    axes: mpl.axes.Axes | np.ndarray | list[mpl.axes.Axes],
    start_date: float,
    end_date: float,
    colour: str = "0.72",
    linewidth: float = 0.6,
    linestyle: str = "--",
) -> None:
    """
    Add vertical divider lines at major x-tick positions across one or more axes.

    Parameters
    ----------
    axes : mpl.axes.Axes | np.ndarray | list[mpl.axes.Axes]
        one axis or an iterable of axes
    start_date : float
        lower x-limit used to determine year divider placement
    end_date : float
        upper x-limit used to determine year divider placement
    colour : str
        line colour, by default "0.6"
    linewidth : float
        line width, by default 0.8
    linestyle : str
        line style, by default "--"
    """
    if isinstance(axes, np.ndarray):
        axes_iterable = axes.flat
    elif isinstance(axes, (list, tuple)):
        axes_iterable = axes
    else:
        axes_iterable = [axes]

    reference_axis = list(axes_iterable)[-1]
    tick_positions = reference_axis.get_xticks()
    for axis in axes_iterable:
        for tick_position in tick_positions:
            if tick_position <= start_date or tick_position >= end_date:
                continue
            axis.axvline(
                tick_position,
                color=colour,
                linewidth=linewidth,
                linestyle=linestyle,
                zorder=0,
            )


def split_cumulative_points_by_gap(
    points: list[dict],
) -> list[list[dict]]:
    """Split a cumulative series into contiguous segments around missing-data gaps.

    For cumulative plots, a gap in the underlying measurement period should not
    connect the end of one valid section to the start of the next. This keeps the
    next segment visually anchored at the last valid level while leaving a real
    line gap in the plot.

    Parameters
    ----------
    points : list[dict]
        list of point dictionaries with x and y values

    Returns
    -------
    list[list[dict]]
        list of segments, where each segment is a list of contiguous points
    """
    segments: list[list[dict]] = []
    current_segment: list[dict] = []

    for point in points:
        if point is None:
            if current_segment:
                segments.append(current_segment)
                current_segment = []
            continue

        x_value = point.get("x")
        y_value = point.get("y")
        is_finite = x_value is not None and y_value is not None and np.isfinite(x_value) and np.isfinite(y_value)

        if is_finite:
            current_segment.append(point)
        elif current_segment:
            segments.append(current_segment)
            current_segment = []

    if current_segment:
        segments.append(current_segment)

    return segments


def _adjust_cumulative_segment(
    segment_timeseries: pd.DataFrame,
    reference_timeseries: pd.DataFrame,
    previous_end_value: float | None,
    align_after_gaps: bool,
    is_first_segment: bool,
) -> pd.DataFrame:
    """
    Apply vertical adjustment to a single cumulative segment.

    Parameters
    ----------
    segment_timeseries : pd.DataFrame
        Cumulative segment data to adjust
    reference_timeseries : pd.DataFrame
        Reference timeseries for alignment
    previous_end_value : float | None
        End value of the previous segment for seamless connection
    align_after_gaps : bool
        If True, re-align to reference at segment start. If False, connect seamlessly.
    is_first_segment : bool
        Whether this is the first segment in the timeseries

    Returns
    -------
    pd.DataFrame
        Adjusted segment
    """
    if align_after_gaps and not is_first_segment:
        # Re-align to reference value at segment start date
        segment_start_date = segment_timeseries["dates"].iloc[0]

        if pd.notna(segment_start_date) and len(reference_timeseries) > 0:
            nearest_ref_idx = (reference_timeseries["dates"] - segment_start_date).abs().idxmin()
            ref_value_at_gap = reference_timeseries.loc[nearest_ref_idx, "changes"]
            adjustment_offset = ref_value_at_gap - segment_timeseries["changes"].iloc[0]
            segment_timeseries["changes"] = segment_timeseries["changes"] + adjustment_offset
    else:
        # Connect seamlessly from previous segment
        segment_timeseries["changes"] = segment_timeseries["changes"] - segment_timeseries["changes"].iloc[0]
        if previous_end_value is not None:
            segment_timeseries["changes"] = segment_timeseries["changes"] + previous_end_value

        adjusted_segment = _apply_vertical_adjustment_to_cumulative_segment(
            timeseries_to_adjust=segment_timeseries,
            reference_timeseries=reference_timeseries,
        )
        if previous_end_value is not None:
            adjusted_segment["changes"] = (
                adjusted_segment["changes"] - adjusted_segment["changes"].iloc[0]
            ) + previous_end_value
        segment_timeseries["changes"] = adjusted_segment["changes"].to_numpy()

    return segment_timeseries


def apply_vertical_adjustment_for_cumulative_plot(
    timeseries_to_adjust: pd.DataFrame,
    reference_timeseries: pd.DataFrame,
    align_after_gaps: bool = False,
) -> pd.DataFrame:
    """
    Calculate vertical adjustment for plotting a cumulative series.

    Real gaps are identified from the cumulative series itself: the first valid
    value after a missing row or a date jump is treated as a new segment. Each
    segment is then aligned to the previous valid cumulative value before the gap
    so the post-gap segment continues seamlessly from the prior level.

    Parameters
    ----------
    timeseries_to_adjust : pd.DataFrame
        DataFrame of the timeseries that should be vertically adjusted
    reference_timeseries : pd.DataFrame
        DataFrame of a reference timeseries for calculating vertical adjustment with cumulative timeseries
    align_after_gaps : bool
        If True, re-align each segment after gaps to the reference timeseries at that
        segment's start date. If False, segments continue seamlessly from the
        previous segment's end value, by default False

    Returns
    -------
    pd.DataFrame
        vertical adjusted cumulative timeseries
    """
    adjusted_timeseries = timeseries_to_adjust.copy()
    valid_mask = adjusted_timeseries["changes"].notna()

    if not valid_mask.any():
        return adjusted_timeseries

    valid_indices = np.flatnonzero(valid_mask.to_numpy())
    if valid_indices.size == 0:
        return adjusted_timeseries

    segment_bounds: list[tuple[int, int]] = []
    segment_start = valid_indices[0]
    for idx in range(1, valid_indices.size):
        current_index = valid_indices[idx]
        previous_index = valid_indices[idx - 1]
        if current_index != previous_index + 1:
            segment_bounds.append((segment_start, previous_index))
            segment_start = current_index
    segment_bounds.append((segment_start, valid_indices[-1]))

    previous_end_value = None
    for segment_idx, (segment_start_idx, segment_end_idx) in enumerate(segment_bounds):
        segment_mask = pd.Series(False, index=adjusted_timeseries.index)
        segment_mask.iloc[segment_start_idx : segment_end_idx + 1] = True
        segment_mask &= valid_mask

        if not segment_mask.any():
            continue

        segment_timeseries = adjusted_timeseries.loc[segment_mask].copy()

        adjusted_segment = _adjust_cumulative_segment(
            segment_timeseries=segment_timeseries,
            reference_timeseries=reference_timeseries,
            previous_end_value=previous_end_value,
            align_after_gaps=align_after_gaps,
            is_first_segment=(segment_idx == 0),
        )

        adjusted_timeseries.loc[segment_mask, "changes"] = adjusted_segment["changes"].to_numpy()
        previous_end_value = adjusted_timeseries.loc[segment_mask, "changes"].iloc[-1]

    return adjusted_timeseries


def _apply_vertical_adjustment_to_cumulative_segment(
    timeseries_to_adjust: pd.DataFrame, reference_timeseries: pd.DataFrame
) -> pd.DataFrame:
    """
    Calculate the vertical adjustment for a single contiguous cumulative segment.

    Parameters
    ----------
    timeseries_to_adjust : pd.DataFrame
        DataFrame of the cumulative segment that should be vertically adjusted
    reference_timeseries : pd.DataFrame
        DataFrame of a reference timeseries for calculating cumulative alignment

    Returns
    -------
    pd.DataFrame
        vertically adjusted cumulative segment
    """

    def _get_change_at_date_or_nearest(timeseries: pd.DataFrame, target_date: float) -> float:
        matching_rows = timeseries[np.isclose(timeseries.dates, target_date)]
        if len(matching_rows) >= 1:
            return matching_rows.iloc[0].changes

        nearest_index = (timeseries.dates - target_date).abs().idxmin()
        return timeseries.loc[nearest_index, "changes"]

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
            adjustment = _get_change_at_date_or_nearest(ts_new, adjustment_date)
    else:
        # this means we adjust the adjustment series at the first date of the reference series
        adjustment_date = timeseries_as_months([reference_timeseries.dates.iloc[0]])[0]

        # read adjustment at specific date
        row = timeseries_to_adjust[np.isclose(timeseries_to_adjust.dates, adjustment_date)]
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
            adjustment = -_get_change_at_date_or_nearest(ts_new, adjustment_date)

    adjusted_timeseries = timeseries_to_adjust.copy()
    adjusted_timeseries.changes = adjusted_timeseries.changes + adjustment

    return adjusted_timeseries


def plot_non_cumulative_timeseries_on_axis(
    result_dataframe: pd.DataFrame,
    ax: mpl.axes.Axes,
    colour: str,
    label: str = "",
    linestyle: str | tuple = "-",
    plot_errors: bool = True,
) -> None:
    """
    Plot a non-cumulative dataframe on a given axis.

    Parameters
    ----------
    result_dataframe : pd.DataFrame
        Dataframe to be plotted
    ax : mpl.axes.Axes
        matplotlib axis to be plotted on
    colour : str
        hex colour for plot
    label : str
        label of dataset, by default ""
    linestyle : str | tuple
        plot linestyle, by default "-" (solid). Can be a string like "-", "--", "-.", ":"
        or a tuple (offset, (on_pixels, off_pixels)) for custom dashes
    plot_errors : bool
        if true, uncertainty bounds are plotted, by default True
    """
    from matplotlib.collections import LineCollection, PolyCollection

    if len(result_dataframe) == 0:
        ax.plot([], [], label=label, color=colour, linestyle=linestyle)
        return

    time_period = result_dataframe["end_dates"] - result_dataframe["start_dates"]
    changes_per_year = np.array(result_dataframe["changes"]) / time_period

    # Vectorized line segments
    segments = np.array(
        [
            [[start, rate], [end, rate]]
            for start, end, rate in zip(
                result_dataframe["start_dates"], result_dataframe["end_dates"], changes_per_year, strict=False
            )
        ]
    )

    line_collection = LineCollection(segments, colors=colour, linestyles=linestyle)
    ax.add_collection(line_collection)

    if plot_errors:
        errors_per_year = np.array(result_dataframe["errors"]) / time_period
        upper_bounds = changes_per_year + errors_per_year
        lower_bounds = changes_per_year - errors_per_year

        # Vectorized uncertainty bands
        poly_verts = [
            [[start, lower], [start, upper], [end, upper], [end, lower]]
            for start, end, lower, upper in zip(
                result_dataframe["start_dates"],
                result_dataframe["end_dates"],
                lower_bounds,
                upper_bounds,
                strict=False,
            )
        ]

        poly_collection = PolyCollection(poly_verts, facecolors=colour, edgecolors="none", alpha=0.15)
        ax.add_collection(poly_collection)

    # plot label
    ax.plot([], [], label=label, color=colour, linestyle=linestyle)


def plot_cumulative_timeseries_on_axis(
    timeseries: Timeseries,
    ax: mpl.axes.Axes,
    colour: str,
    timeseries_for_vertical_adjustment: Timeseries | None = None,
    label: str = "",
    linestyle: str = "-",
    plot_errors: bool = True,
    align_after_gaps: bool = True,
) -> None:
    """
    Plot a Timeseries as cumulative timeseries on a given axis.

    Parameters
    ----------
    timeseries : Timeseries
        Timeseries object to be plotted
    ax : mpl.axes.Axes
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
    align_after_gaps : bool
        if True, re-align to reference timeseries after gaps, by default True
    """
    df_cum_trend = timeseries.data.as_cumulative_timeseries()
    if timeseries_for_vertical_adjustment is not None:
        df_combined_cum_trend = timeseries_for_vertical_adjustment.data.as_cumulative_timeseries()
        df_cum_trend["changes"] = apply_vertical_adjustment_for_cumulative_plot(
            df_cum_trend, df_combined_cum_trend, align_after_gaps=align_after_gaps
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
    Apply tight_layout, save figure and close figure.

    Parameters
    ----------
    output_filepath : str
        absolute path for output plot
    """
    current_figure = plt.gcf()
    extra_artists = getattr(current_figure, "_glambie_extra_artists", [])
    plt.tight_layout(pad=0.35, h_pad=0.0)
    current_figure.subplots_adjust(hspace=0.0)
    current_figure.canvas.draw()
    if current_figure.axes:
        reference_axis = current_figure.axes[-1]
        x_limits = reference_axis.get_xlim()
        add_vertical_year_lines(
            current_figure.axes,
            start_date=x_limits[0],
            end_date=x_limits[1],
        )
    plt.savefig(
        output_filepath,
        bbox_inches="tight",
        bbox_extra_artists=extra_artists,
        transparent=False,
        facecolor="white",
        edgecolor="none",
    )
    plt.close()


def add_labels_axlines_and_title(
    axes: np.ndarray,
    unit: str,
    title: str,
    legend_fontsize: int = 9,
    legend_outside_plot: bool = True,
    rate_axis_labels: list[str] | None = None,
    plotting_info_text: str | None = None,
    plotting_info_title: str = "Info on plotting:",
) -> None:
    """
    Extend plot with labels, legend etc.

    - Adds labels to axes with units
    - Adds title
    - Adds legend
    - Adds a horizontal axhline at 0.

    Parameters
    ----------
    axes : np.ndarray
        axes object with two or three stacked axes. The first axis shows the
        non-cumulative timeseries, an optional middle axis shows a zoom of that
        same rate plot, and the last axis shows the cumulative timeseries.
    unit : str
        unit for label description, e.g. 'Gt'
    title : str
        plot title
    legend_fontsize : int
        legend font size, by default 9
    legend_outside_plot : bool
        if True the legend is plotted outside the plot. good for when there are many datasets in on plot
        by default True
    rate_axis_labels : list[str] | None
        custom y-axis labels for the rate panels, in top-to-bottom order,
        by default None
    plotting_info_text : str | None
        optional explanatory text shown in a small bottom-right figure box,
        by default None
    plotting_info_title : str
        heading for the optional plotting info box, by default "Info on plotting"
    """
    from matplotlib.offsetbox import AnchoredOffsetbox, TextArea, VPacker

    rate_axes = axes[:-1]
    cumulative_axis = axes[-1]

    if rate_axis_labels is None:
        rate_axis_labels = [f"Change\n[{unit} per year]"] * len(rate_axes)
        if len(rate_axes) > 1:
            rate_axis_labels[1] = f"Change (zoomed in)\n[{unit} per year]"

    axes[0].set_title(title, fontsize=TITLE_FONTSIZE)
    for rate_axis, rate_axis_label in zip(rate_axes, rate_axis_labels, strict=False):
        rate_axis.axhline(0, color="grey", linewidth=0.9, linestyle="--")
        rate_axis.set_ylabel(rate_axis_label, fontsize=LABEL_FONTSIZE)
        rate_axis.tick_params(axis="both", labelsize=TICK_LABEL_FONTSIZE)
    for rate_axis in rate_axes[:-1]:
        rate_axis.tick_params(axis="x", labelbottom=False)

    cumulative_axis.figure.subplots_adjust(hspace=0.0)

    cumulative_axis.axhline(0, color="grey", linewidth=0.9, linestyle="--")
    if legend_outside_plot:
        figure = cumulative_axis.figure
        legend = cumulative_axis.legend(
            bbox_to_anchor=(1.005, 0.982),
            bbox_transform=figure.transFigure,
            loc="upper left",
            borderaxespad=0,
            fontsize=legend_fontsize,
        )
        legend.set_in_layout(False)
        existing_extra_artists = getattr(figure, "_glambie_extra_artists", [])
        figure._glambie_extra_artists = [*existing_extra_artists, legend]
    else:
        cumulative_axis.legend(fontsize=legend_fontsize)

    if plotting_info_text:
        figure = cumulative_axis.figure
        info_heading_area = TextArea(
            plotting_info_title,
            textprops={"fontsize": legend_fontsize, "fontweight": "bold"},
        )
        info_body_area = TextArea(
            plotting_info_text,
            textprops={"fontsize": legend_fontsize},
        )
        info_box = VPacker(
            children=[info_heading_area, info_body_area],
            align="left",
            pad=0,
            sep=2,
        )
        if legend_outside_plot:
            info_box_location = "upper left"
            info_box_anchor = (1.005, 0.20)
        else:
            info_box_location = "lower right"
            info_box_anchor = (0.975, 0.045)
        info_anchored_box = AnchoredOffsetbox(
            loc=info_box_location,
            child=info_box,
            bbox_to_anchor=info_box_anchor,
            bbox_transform=figure.transFigure,
            frameon=True,
            borderpad=0.35,
            pad=0.25,
        )
        info_anchored_box.patch.set_boxstyle("round")
        info_anchored_box.patch.set_facecolor("white")
        info_anchored_box.patch.set_alpha(0.8)
        info_anchored_box.patch.set_edgecolor("0.6")
        figure.add_artist(info_anchored_box)
        existing_extra_artists = getattr(figure, "_glambie_extra_artists", [])
        figure._glambie_extra_artists = [
            *existing_extra_artists,
            info_anchored_box,
        ]

    cumulative_axis.set_xlabel("Time", fontsize=LABEL_FONTSIZE)
    cumulative_axis.set_ylabel(f"Cumulative change\n[{unit}]", fontsize=LABEL_FONTSIZE)
    cumulative_axis.tick_params(axis="both", labelsize=TICK_LABEL_FONTSIZE)
