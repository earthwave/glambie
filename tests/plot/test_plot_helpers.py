import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from glambie.data.timeseries import TimeseriesData
from glambie.plot.plot_helpers import (
    COLOURS,
    apply_vertical_adjustment_for_cumulative_plot,
    get_colours,
    split_cumulative_points_by_gap,
)


@pytest.fixture
def timeseries_data_example1():
    return TimeseriesData(
        start_dates=[2010, 2011],
        end_dates=[2011, 2012],
        changes=np.array([2.0, 5.0]),
        errors=np.array([1.0, 1.2]),
        glacier_area_reference=np.array([10000, 10000]),
        glacier_area_observed=np.array([10000, 10000]),
        hydrological_correction_value=None,
        remarks=np.array(["thunder", "lightning"]),
    )


@pytest.fixture
def timeseries_data_example2():
    return TimeseriesData(
        start_dates=[2012, 2013],
        end_dates=[2013, 2014],
        changes=np.array([3.0, 6.0]),
        errors=np.array([1.0, 1.2]),
        glacier_area_reference=np.array([10000, 10000]),
        glacier_area_observed=np.array([10000, 10000]),
        hydrological_correction_value=None,
        remarks=np.array(["thunder", "lightning"]),
    )


def test_apply_vertical_adjustment_for_cumulative_plot(
    timeseries_data_example1: TimeseriesData, timeseries_data_example2: TimeseriesData
) -> None:
    reference_timeseries = timeseries_data_example1.as_cumulative_timeseries()
    timeseries_to_adjust = timeseries_data_example2.as_cumulative_timeseries()
    adjusted_series = apply_vertical_adjustment_for_cumulative_plot(
        timeseries_to_adjust=timeseries_to_adjust,
        reference_timeseries=reference_timeseries,
    )
    assert all(a == b for a, b in zip(timeseries_to_adjust.dates, adjusted_series.dates, strict=True))
    assert all(a == b for a, b in zip(timeseries_to_adjust.changes + 7.0, adjusted_series.changes, strict=True))


def test_apply_vertical_adjustment_for_cumulative_plot_not_on_monthly_grid(
    timeseries_data_example1: TimeseriesData, timeseries_data_example2: TimeseriesData
) -> None:
    reference_timeseries = timeseries_data_example1.as_cumulative_timeseries()
    timeseries_to_adjust = timeseries_data_example2.as_cumulative_timeseries()
    adjusted_series = apply_vertical_adjustment_for_cumulative_plot(
        timeseries_to_adjust=timeseries_to_adjust,
        reference_timeseries=reference_timeseries,
    )
    timeseries_to_adjust.dates = timeseries_to_adjust.dates + 0.01
    adjusted_series_off_grid = apply_vertical_adjustment_for_cumulative_plot(
        timeseries_to_adjust=timeseries_to_adjust,
        reference_timeseries=reference_timeseries,
    )
    assert all(a == b for a, b in zip(adjusted_series.changes, adjusted_series_off_grid.changes, strict=True))


def test_apply_vertical_adjustment_for_cumulative_plot_with_interpolation(
    timeseries_data_example1: TimeseriesData, timeseries_data_example2: TimeseriesData
) -> None:
    reference_timeseries = timeseries_data_example1.as_cumulative_timeseries()
    timeseries_to_adjust = timeseries_data_example2.as_cumulative_timeseries()
    timeseries_to_adjust.dates = timeseries_to_adjust.dates - 11.0 / 12.0

    adjusted_series = apply_vertical_adjustment_for_cumulative_plot(
        timeseries_to_adjust=timeseries_to_adjust,
        reference_timeseries=reference_timeseries,
    )
    expected_changes = timeseries_to_adjust.changes + (2.0 + 5.0 / 12.0)
    assert all(a == pytest.approx(b) for a, b in zip(expected_changes, adjusted_series.changes, strict=True))


def test_apply_vertical_adjustment_for_cumulative_plot_outside_reference_dataset(
    timeseries_data_example1: TimeseriesData, timeseries_data_example2: TimeseriesData
) -> None:
    reference_timeseries = timeseries_data_example1.as_cumulative_timeseries()
    timeseries_to_adjust = timeseries_data_example2.as_cumulative_timeseries()
    timeseries_to_adjust.dates = timeseries_to_adjust.dates - 3.0  # shift so it starts earlier than reference series

    adjusted_series = apply_vertical_adjustment_for_cumulative_plot(
        timeseries_to_adjust=timeseries_to_adjust,
        reference_timeseries=reference_timeseries,
    )
    expected_changes = timeseries_to_adjust.changes + (-3.0)
    assert all(a == pytest.approx(b) for a, b in zip(expected_changes, adjusted_series.changes, strict=True))


def test_split_cumulative_points_by_gap():
    points = [
        {"x": 1.0, "y": 0.0},
        {"x": 2.0, "y": 1.0},
        {"x": None, "y": None},
        {"x": 4.0, "y": 1.0},
        {"x": 5.0, "y": 2.0},
    ]

    segments = split_cumulative_points_by_gap(points)

    assert len(segments) == 2
    assert [point["x"] for point in segments[0]] == [1.0, 2.0]
    assert [point["x"] for point in segments[1]] == [4.0, 5.0]
    assert segments[1][0]["y"] == 1.0


def test_apply_vertical_adjustment_for_cumulative_plot_keeps_post_gap_continuity():
    reference_timeseries = np.array([1.0, 2.0, 3.0])
    reference_changes = np.array([0.0, 2.0, 4.0])
    reference_df = __import__("pandas").DataFrame({"dates": reference_timeseries, "changes": reference_changes})

    adjusted_df = __import__("pandas").DataFrame(
        {
            "dates": [1.0, 2.0, np.nan, 4.0, 5.0],
            "changes": [0.0, 2.0, np.nan, 3.0, 5.0],
        }
    )

    adjusted_series = apply_vertical_adjustment_for_cumulative_plot(
        adjusted_df,
        reference_df,
    )

    assert adjusted_series["changes"].iloc[3] == pytest.approx(2.0)


def test_get_colours():
    colours = get_colours(2)
    assert len(colours) == 2
    assert colours[0] == COLOURS[0]
    colours = get_colours(100)
    assert len(colours) == 100


def test_create_three_panel_plot():
    """Test that create_three_panel_plot returns figure with 3 axes and white background."""
    from glambie.plot.plot_helpers import create_three_panel_plot

    fig, axes = create_three_panel_plot()

    try:
        assert fig is not None
        assert len(axes) == 3
        assert all(hasattr(ax, "plot") for ax in axes)

        # Check axes share x-axis
        assert axes[0].get_shared_x_axes().joined(axes[0], axes[1])
        assert axes[1].get_shared_x_axes().joined(axes[1], axes[2])

        # Check background color is white
        assert fig.patch.get_facecolor() == (1.0, 1.0, 1.0, 1.0)
        for ax in axes:
            assert ax.patch.get_facecolor() == (1.0, 1.0, 1.0, 1.0)
    finally:
        plt.close(fig)


def test_create_three_panel_plot_with_custom_figsize():
    """Test create_three_panel_plot with custom figsize."""
    from glambie.plot.plot_helpers import create_three_panel_plot

    fig, _axes = create_three_panel_plot(figsize=(10, 8))

    try:
        assert fig.get_figwidth() == 10
        assert fig.get_figheight() == 8
        assert fig.patch.get_facecolor() == (1.0, 1.0, 1.0, 1.0)
    finally:
        plt.close(fig)


def test_create_three_panel_plot_with_custom_height_ratios():
    """Test create_three_panel_plot with custom height ratios."""
    from glambie.plot.plot_helpers import create_three_panel_plot

    custom_ratios = (1.0, 1.0, 1.0)
    fig, axes = create_three_panel_plot(height_ratios=custom_ratios)

    try:
        assert len(axes) == 3
        assert fig.patch.get_facecolor() == (1.0, 1.0, 1.0, 1.0)
    finally:
        plt.close(fig)


def test_create_two_panel_plot():
    """Test that create_two_panel_plot returns figure with 2 axes and white background."""
    from glambie.plot.plot_helpers import create_two_panel_plot

    fig, axes = create_two_panel_plot()

    try:
        assert fig is not None
        assert len(axes) == 2
        assert all(hasattr(ax, "plot") for ax in axes)

        # Check axes share x-axis
        assert axes[0].get_shared_x_axes().joined(axes[0], axes[1])

        # Check background color is white
        assert fig.patch.get_facecolor() == (1.0, 1.0, 1.0, 1.0)
        for ax in axes:
            assert ax.patch.get_facecolor() == (1.0, 1.0, 1.0, 1.0)
    finally:
        plt.close(fig)


def test_create_two_panel_plot_with_custom_figsize():
    """Test create_two_panel_plot with custom figsize."""
    from glambie.plot.plot_helpers import create_two_panel_plot

    fig, _axes = create_two_panel_plot(figsize=(12, 6))

    try:
        assert fig.get_figwidth() == 12
        assert fig.get_figheight() == 6
        assert fig.patch.get_facecolor() == (1.0, 1.0, 1.0, 1.0)
    finally:
        plt.close(fig)


def test_get_annual_variability_ylim_basic():
    """Test get_annual_variability_ylim with basic dataframe."""
    from glambie.plot.plot_helpers import get_annual_variability_ylim

    df = pd.DataFrame(
        {
            "start_dates": [2000.0, 2001.0, 2002.0, 2003.0, 2004.0],
            "end_dates": [2001.0, 2002.0, 2003.0, 2004.0, 2005.0],
            "changes": [1.0, 2.0, 3.0, 4.0, 5.0],
            "errors": [0.1, 0.1, 0.1, 0.1, 0.1],
        }
    )

    result = get_annual_variability_ylim([df])
    assert result is not None
    assert isinstance(result, tuple)
    assert len(result) == 2
    assert result[0] < result[1]


def test_get_annual_variability_ylim_multiple_dataframes():
    """Test get_annual_variability_ylim with multiple dataframes."""
    from glambie.plot.plot_helpers import get_annual_variability_ylim

    df1 = pd.DataFrame(
        {
            "start_dates": [2000.0, 2001.0, 2002.0],
            "end_dates": [2001.0, 2002.0, 2003.0],
            "changes": [1.0, 2.0, 3.0],
            "errors": [0.1, 0.1, 0.1],
        }
    )
    df2 = pd.DataFrame(
        {
            "start_dates": [2003.0, 2004.0, 2005.0],
            "end_dates": [2004.0, 2005.0, 2006.0],
            "changes": [5.0, 6.0, 7.0],
            "errors": [0.2, 0.2, 0.2],
        }
    )

    result = get_annual_variability_ylim([df1, df2])
    assert result is not None
    assert isinstance(result, tuple)


def test_add_vertical_year_lines():
    """Test that add_vertical_year_lines adds lines to axis."""
    from glambie.plot.plot_helpers import add_vertical_year_lines

    fig, ax = plt.subplots()

    try:
        ax.set_xlim(2000, 2010)
        ax.set_xticks([2000, 2002, 2004, 2006, 2008, 2010])
        add_vertical_year_lines(ax, start_date=2000, end_date=2010)

        lines = ax.get_lines()
        assert len(lines) > 0
    finally:
        plt.close(fig)


def test_autoscale_y_axis():
    """Test autoscale_y_axis functionality."""
    from glambie.plot.plot_helpers import autoscale_y_axis

    fig, ax = plt.subplots()

    try:
        x = np.array([1.0, 2.0, 3.0, 4.0])
        y = np.array([2.0, 3.0, 4.0, 5.0])
        ax.plot(x, y)

        # Set initial xlim wider than needed
        ax.set_xlim(0, 5)
        initial_ylim = ax.get_ylim()

        # Restrict to visible data range
        ax.set_xlim(1, 4)
        autoscale_y_axis(ax)

        # After autoscale, y-axis should be tighter around visible data
        new_ylim = ax.get_ylim()
        # The span should be reduced
        initial_span = initial_ylim[1] - initial_ylim[0]
        new_span = new_ylim[1] - new_ylim[0]
        assert new_span <= initial_span
    finally:
        plt.close(fig)
