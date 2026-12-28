"""Convert between ice elevation, mass, water-equivalent, and sea-level units."""

from collections.abc import Iterable

from glambie.const import constants


def meters_to_gigatonnes(
    variables: Iterable[float],
    area_km2: float,
    density_of_ice: float = constants.DENSITY_OF_ICE_KG_PER_M3,
) -> list[float]:
    """Convert surface elevation changes in meters to ice mass in gigatonnes.

    Use the area of a region and the density of ice.

    Parameters
    ----------
    variables : Iterable[float]
        A list of measurements in meters
    area_km2 : float
        The area of a region in km2
    density_of_ice : float
        The density of ice in kg per m3, by default constants.DENSITY_OF_ICE_KG_PER_M3

    Returns
    -------
    list[float]
        Measurements in gigatonnes.
    """
    return [i * density_of_ice * (area_km2 / 1e6) for i in variables]  # 1e6 to convert area from km2 to m2


def gigatonnes_to_meters(
    variables: Iterable[float],
    area_km2: float,
    density_of_ice: float = constants.DENSITY_OF_ICE_KG_PER_M3,
) -> list[float]:
    """Convert ice mass in gigatonnes to surface elevation change in meters.

    Use the area of the region and the density of ice.

    Parameters
    ----------
    variables : Iterable[float]
        A list of measurements in gigatonnes
    area_km2 : float
        The area of the region in km2
    density_of_ice : float
        The density of ice in kg per m3, by default constants.DENSITY_OF_ICE_KG_PER_M3

    Returns
    -------
    list[float]
        Measurements in meters.
    """
    return [(1e6 * variable) / (area_km2 * density_of_ice) for variable in variables]


def meters_to_meters_water_equivalent(
    variables: Iterable[float],
    density_of_water: float = constants.DENSITY_OF_WATER_KG_PER_M3,
    density_of_ice: float = constants.DENSITY_OF_ICE_KG_PER_M3,
) -> list[float]:
    """Convert surface elevation changes in meters to meters water equivalent.

    Parameters
    ----------
    variables : Iterable[float]
        A list of measurements in meters
    density_of_water : float
        The density of water in kg per m3, by default constants.DENSITY_OF_WATER_KG_PER_M3
    density_of_ice : float
        The density of ice in kg per m3, by default constants.DENSITY_OF_ICE_KG_PER_M3

    Returns
    -------
    list[float]
        Measurements in meters water equivalent.
    """
    return [(variable / density_of_water) * density_of_ice for variable in variables]


def meters_water_equivalent_to_meters(
    variables: Iterable[float],
    density_of_water: float = constants.DENSITY_OF_WATER_KG_PER_M3,
    density_of_ice: float = constants.DENSITY_OF_ICE_KG_PER_M3,
) -> list[float]:
    """Convert surface elevation changes in meters water equivalent to meters.

    Parameters
    ----------
    variables : Iterable[float]
        A list of measurements in meters water equivalent
    density_of_water : float
        The density of water in kg per m3, by default constants.DENSITY_OF_WATER_KG_PER_M3
    density_of_ice : float
        The density of ice in kg per m3, by default constants.DENSITY_OF_ICE_KG_PER_M3

    Returns
    -------
    list[float]
        Measurements in meters.
    """
    return [(variable * density_of_water) / density_of_ice for variable in variables]


def meters_water_equivalent_to_gigatonnes(
    variables: Iterable[float],
    area_km2: float,
    density_of_water: float = constants.DENSITY_OF_WATER_KG_PER_M3,
) -> list[float]:
    """Convert ice mass loss in meters water equivalent to gigatonnes.

    Parameters
    ----------
    variables : Iterable[float]
        A list of measurements in meters water equivalent
    area_km2 : float
        The area of the region in km2
    density_of_water : float
        The density of water in kg per m3, by default constants.DENSITY_OF_WATER_KG_PER_M3

    Returns
    -------
    list[float]
        Measurements in gigatonnes.
    """
    return [i * density_of_water * (area_km2 / 1e6) for i in variables]  # 1e6 to convert area from km2 to m2


def gigatonnes_to_meters_water_equivalent(
    variables: Iterable[float],
    area_km2: float,
    density_of_water: float = constants.DENSITY_OF_WATER_KG_PER_M3,
) -> list[float]:
    """Convert ice mass loss in gigatonnes to meters water equivalent.

    Parameters
    ----------
    variables : Iterable[float]
        A list of measurements in gigatonnes
    area_km2 : float
        The area of the region in km2
    density_of_water : float
        The density of water in kg per m3, by default constants.DENSITY_OF_WATER_KG_PER_M3

    Returns
    -------
    list[float]
        Measurements in meters water equivalent.
    """
    return [(1e6 * variable) / (area_km2 * density_of_water) for variable in variables]


def gigatonnes_to_sea_level_rise(
    variables: Iterable[float], ocean_area_km2: float = constants.OCEAN_AREA_IN_KM2
) -> list[float]:
    """Convert ice mass loss in gigatonnes to sea level rise in millimeters.

    Assume all measured mass loss contributes to sea level change.

    Parameters
    ----------
    variables : Iterable[float]
        A List of measurements in gigatonnes
    ocean_area_km2 : float
        The assumed area of the ocean in km2, by default constants.OCEAN_AREA_IN_KM2

    Returns
    -------
    list[float]
        Sea level rise measurements in millimeters.
    """
    return [abs(variable / ocean_area_km2) * 1e6 for variable in variables]  # 1e6 to convert area from km2 to m2
