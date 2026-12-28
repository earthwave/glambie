"""Constants used within the GLAMBIE software."""

from enum import Enum

DENSITY_OF_WATER_KG_PER_M3 = 997
DENSITY_OF_ICE_KG_PER_M3 = 850  # Huss et al. (2013)
OCEAN_AREA_IN_KM2 = 3.625e8  # Cogley et al. (2012)
# Ratio of relative error for seasonal correction. for more info see the GlaMBIE Assessment Algorithm doc
SEASONAL_CORRECTION_ERROR_RATIO = 0.1


class YearType(Enum):
    """Available calendar conventions for annual data.

    Attributes
    ----------
    GLACIOLOGICAL :
        Hydrological year convention.
    CALENDAR :
        Calendar year convention.
    """

    GLACIOLOGICAL = "glaciological"
    CALENDAR = "calendar"


class ExtractTrendsMethod(Enum):
    """Describe methods used to extract trends from a higher-resolution timeseries.

    Attributes
    ----------
    REGRESSION :
        Fit a linear regression to the higher-resolution timeseries.
    START_VS_END :
        Calculate the difference between the start and end values.
    """

    # fitting a linear regression when extracting a trend from a higher resolution timeseries
    REGRESSION = "regression"
    # calculating end_date minus start_date value when extracting a trend from a higher resolution timeseries
    START_VS_END = "start_vs_end"


class SeasonalCorrectionMethod(Enum):
    """
    Describe methods used to correct long-term or annual trends outside the desired season.

    This applies when a timeseries does not follow the desired annual grid.

    Attributes
    ----------
    PROPORTIONAL :
        Apply proportional scaling to the lower-resolution timeseries.
    SEASONAL_HOMOGENIZATION :
        Use a high-resolution dataset for seasonal correction.
    """

    # using proportional scaling when converting a low resolution (annual or longer) timeseries to the annual grid
    PROPORTIONAL = "proportional"
    # using a high resolution seasonal correction dataset when converting a low resolution (annual or longer)
    # timeseries to the annual grid
    SEASONAL_HOMOGENIZATION = "seasonal_homogenization"


class GraceGap(Enum):
    """Describe the time gap between the GRACE and GRACE-FO gravimetry missions.

    Attributes
    ----------
    START_DATE :
        Start of the mission gap.
    END_DATE :
        End of the mission gap.
    """

    START_DATE = 2017.4
    END_DATE = 2018.6
