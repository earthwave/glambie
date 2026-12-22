"""Density uncertainty in relation to the survey period."""


def get_density_uncertainty_over_survey_period(
    time_period_in_fractional_years: float,
) -> int | None:
    """
    Return estimated density uncertainty for a survey period.

    The values approximate Huss (2013, Fig. 4d). See the GlaMBIE Assessment
    Algorithm document for more information.

    Parameters
    ----------
    time_period_in_fractional_years : float
        time period of desired density uncertainty

    Returns
    -------
    int | None
        Density uncertainty in kg/m^3, or None for a non-comparable period.
    """
    if time_period_in_fractional_years < 1:
        return 480
    if time_period_in_fractional_years >= 1 and time_period_in_fractional_years < 5:
        return 240
    if time_period_in_fractional_years >= 5 and time_period_in_fractional_years < 10:
        return 120
    if time_period_in_fractional_years >= 10:
        return 60
    return None
