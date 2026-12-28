"""Convert dates between fractional years and datetime values."""

import math
from datetime import datetime, timedelta
from typing import Literal

import numpy as np
import pandas as pd


def fractional_years_to_datetime_dates(fractional_year_list: list[float]) -> list[datetime]:
    """Convert fractional years to datetime values.

    Parameters
    ----------
    fractional_year_list : list[float]
        list of fractional years

    Returns
    -------
    list[datetime]
        Datetime values corresponding to the input fractional years.
    """
    return [year2datetime(year) for year in fractional_year_list]


def datetime_dates_to_fractional_years(datetime_dates_list: list[datetime]) -> list[float]:
    """Convert datetime values to fractional years.

    Parameters
    ----------
    datetime_dates_list : list[datetime]
        list of datetime date objects

    Returns
    -------
    list[float]
        Fractional years corresponding to the input datetimes.
    """
    return [datetime2year(date) for date in datetime_dates_list]


def datetime2year(datetime_date: datetime) -> float:
    """Convert a datetime value to a fractional year.

    Parameters
    ----------
    datetime_date : datetime
        Datetime value to convert.

    Returns
    -------
    float
        Date as a fractional year.
    """
    year_part = datetime_date - datetime(year=datetime_date.year, month=1, day=1)
    year_length = get_year_timedelta(datetime_date.year)
    return datetime_date.year + year_part / year_length


def year2datetime(fractional_year: float) -> datetime:
    """Convert a fractional year to a datetime value.

    Parameters
    ----------
    fractional_year: float
        year as decimal

    Returns
    -------
    datetime
        Converted datetime value.
    """
    year = int(fractional_year)
    year_length = datetime(year=year + 1, month=1, day=1) - datetime(year=year, month=1, day=1)
    days_within_year = timedelta(days=(fractional_year - year) * (year_length.days))
    day_one_of_year = datetime(year, 1, 1)
    return day_one_of_year + days_within_year


def get_year_timedelta(year: int) -> timedelta:
    """Return the length of a year as a time delta.

    Leap years have 366 days; other years have 365 days.

    Parameters
    ----------
    year : int
        Calendar year to measure.

    Returns
    -------
    timedelta
        Duration of the calendar year.
    """
    return datetime(year=year + 1, month=1, day=1) - datetime(year=year, month=1, day=1)


def get_years(
    desired_year_start: float,
    min_date: float,
    max_date: float,
    return_type: Literal["arrays", "dataframe"] = "arrays",
) -> tuple[np.ndarray, np.ndarray] | pd.DataFrame:
    """
    Return start and end dates of years within a timespan.

    Only full years within the min_date - max_date time period are included.

    Parameters
    ----------
    desired_year_start : float
        a floating point number of when the glaciological year should start (between 0 and 1), e.g. 0.75 for October
    min_date : float
        minimum date to be calculated for, in fractional years
    max_date : float
        maximum date to be calculated for, in fractional years
    return_type : Literal["arrays", "dataframe"]
        type in which the result is returned. Current options are: 'arrays' and 'dataframe', by default 'arrays'

    Returns
    -------
    tuple[np.ndarray, np.ndarray] | pd.DataFrame
        'arrays': (start_dates, end_dates)
        'dataframe': pd.DataFrame({'start_dates': start_dates, 'end_dates': end_dates})

    Raises
    ------
    ValueError
        If return_type is not 'arrays' or 'dataframe'.
    """
    years = list(range(math.floor(min_date), math.ceil(max_date)))

    start_dates = []
    end_dates = []
    for year in years:
        # if glaciological year is closer to the end of the year
        # the glaciological year is starting around the end of the previous year
        if round(desired_year_start) == 1:
            start_date = float(year - 1 + desired_year_start)
            end_date = float(year + desired_year_start)
            if (start_date >= min_date) & (end_date <= max_date):
                start_dates.append(start_date)
                end_dates.append(end_date)
        # if glaciological year is closer to the start of the year
        # the glaciological year is starting around start of the current year
        elif round(desired_year_start) == 0:
            start_date = float(year + desired_year_start)
            end_date = float(year + 1 + desired_year_start)
            if (start_date >= min_date) & (end_date <= max_date):
                start_dates.append(start_date)
                end_dates.append(end_date)
    if return_type == "dataframe":
        return pd.DataFrame({"start_dates": start_dates, "end_dates": end_dates})
    if return_type == "arrays":
        return np.array(start_dates), np.array(end_dates)
    raise ValueError(f"Unsupported return_type: {return_type!r}.")
