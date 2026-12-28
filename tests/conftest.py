import numpy as np
import pytest

from glambie.data.timeseries import TimeseriesData


@pytest.fixture
def svalbard_combination_data() -> TimeseriesData:
    return TimeseriesData(
        start_dates=np.array([2010.0, 2011.0]),
        end_dates=np.array([2011.0, 2012.0]),
        changes=np.array([3.0, 4.0]),
        errors=np.array([0.9, 1.1]),
        glacier_area_reference=np.array([None, None]),
        glacier_area_observed=np.array([None, None]),
        hydrological_correction_value=None,
        remarks=None,
    )
