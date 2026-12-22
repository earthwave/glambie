import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.collections import LineCollection, PolyCollection

from glambie.data.timeseries import TimeseriesData
from glambie.plot.plot_helpers import (
    COLOURS,
    apply_vertical_adjustment_for_cumulative_plot,
    get_colours,
    plot_non_cumulative_timeseries_on_axis,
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
):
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
):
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
):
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
):
    reference_timeseries = timeseries_data_example1.as_cumulative_timeseries()
    timeseries_to_adjust = timeseries_data_example2.as_cumulative_timeseries()
    timeseries_to_adjust.dates = timeseries_to_adjust.dates - 3.0  # shift so it starts earlier than reference series

    adjusted_series = apply_vertical_adjustment_for_cumulative_plot(
        timeseries_to_adjust=timeseries_to_adjust,
        reference_timeseries=reference_timeseries,
    )
    expected_changes = timeseries_to_adjust.changes + (-3.0)
    assert all(a == pytest.approx(b) for a, b in zip(expected_changes, adjusted_series.changes, strict=True))


def test_get_colours():
    colours = get_colours(2)
    assert len(colours) == 2
    assert colours[0] == COLOURS[0]
    colours = get_colours(100)
    assert len(colours) == 100


def test_plot_non_cumulative_timeseries_on_axis():
    data = pd.DataFrame(
        {
            "start_dates": [2000.0, 2002.0],
            "end_dates": [2001.0, 2004.0],
            "changes": [2.0, 6.0],
            "errors": [0.5, 2.0],
        }
    )
    figure, axis = plt.subplots()
    try:
        plot_non_cumulative_timeseries_on_axis(data, axis, colour="red", label="Annual")

        line_collection = next(item for item in axis.collections if isinstance(item, LineCollection))
        error_collection = next(item for item in axis.collections if isinstance(item, PolyCollection))
        np.testing.assert_array_equal(
            line_collection.get_segments(),
            [[[2000.0, 2.0], [2001.0, 2.0]], [[2002.0, 3.0], [2004.0, 3.0]]],
        )
        assert len(error_collection.get_paths()) == 2
        assert axis.get_xlim()[0] <= 2000.0
        assert axis.get_xlim()[1] >= 2004.0
        assert axis.get_legend_handles_labels()[1] == ["Annual"]
    finally:
        plt.close(figure)
