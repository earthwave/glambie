"""Regional glacier area metadata and lookup tables."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass
class RGIRegion:
    """Describe a glacier region and its area-change parameters.

    Attributes
    ----------
    rgi_id : int
        RGI identifier for the region.
    name : str
        Machine-readable region name.
    long_name : str
        Full region name.
    short_name : str
        Abbreviated region name.
    rgi5_area : float
        Area from RGI version 5, in square kilometers.
    rgi6_area : float
        Area from RGI version 6, in square kilometers.
    rgi7_area : float
        Area from RGI version 7, in square kilometers.
    area_uncertainty_percentage : float | None
        Relative uncertainty in the regional area.
    area_change : float | None
        Annual glacier area change rate.
    rgi5_area_reference_year : int | None
        Reference year for RGI version 5 area.
    rgi6_area_reference_year : int | None
        Reference year for RGI version 6 area.
    rgi7_area_reference_year : int | None
        Reference year for RGI version 7 area.
    glaciological_year_start : float
        Fractional year when the glaciological year begins.
    """

    rgi_id: int
    name: str
    long_name: str
    short_name: str
    rgi5_area: float
    rgi6_area: float
    rgi7_area: float
    area_uncertainty_percentage: float | None
    area_change: float | None
    rgi5_area_reference_year: int | None
    rgi6_area_reference_year: int | None
    rgi7_area_reference_year: int | None
    glaciological_year_start: float  # decimal of when the glaciological year starts, e.g. 0.75 would be October

    def get_static_adjusted_area(
        self,
        start_date: float | np.ndarray,
        end_date: float | np.ndarray,
        rgi_area_version: int,
    ) -> float | np.ndarray:
        """
        Calculate the area adjusted using a static regional area-change rate.

        Parameters
        ----------
        start_date : float | np.ndarray
            start date of time period to be considered
        end_date : float | np.ndarray
            end date of time period to be considered
        rgi_area_version : int
            version of RGI area, currently implemented are 5, 6 and 7

        Returns
        -------
        float | np.ndarray
            adjusted area to time period given in km2

        Raises
        ------
        ValueError
            If the RGI version is unsupported or the reference year or area
            change is unavailable.
        """
        if rgi_area_version not in (5, 6, 7):
            raise ValueError(f"Unsupported RGI area version: {rgi_area_version}")
        reference_year = getattr(self, f"rgi{rgi_area_version}_area_reference_year")
        if reference_year is None or self.area_change is None:
            raise ValueError(f"Area change or RGI{rgi_area_version} reference year is unavailable for {self.name}")
        time_period_mean = (start_date + end_date) / 2
        static_area = getattr(self, f"rgi{rgi_area_version!s}_area")
        return static_area + (time_period_mean - reference_year) * (self.area_change / 100) * static_area

    def _convert_to_closest_glaciological_year(self, year: float | np.ndarray) -> float | np.ndarray:
        """Convert a calendar year to the closest glaciological year start.

        Parameters
        ----------
        year : float | np.ndarray
            Calendar year(s) as integers or decimals.

        Returns
        -------
        float | np.ndarray
            Year(s) adjusted to the closest glaciological year start.
            For example, if glaciological_year_start = 0.75:
            - 2000 -> 1999.75 (since 1999.75 is 0.25 away, closer than 2000.75 which is 0.75 away)
            For glaciological_year_start = 0.25:
            - 2000 -> 2000.25 (since 2000.25 is 0.25 away, closer than 1999.25 which is 0.75 away)
        """
        year_array = np.asarray(year, dtype=float)
        year_int = np.floor(year_array).astype(int)

        # For a given integer year N, the two candidate glaciological year starts are:
        # Option 1: (N - 1) + glaciological_year_start  (e.g., 1999.75)
        # Option 2: N + glaciological_year_start         (e.g., 2000.75)
        # We pick the one closest to the original year

        glac_year_1 = (year_int - 1) + self.glaciological_year_start
        glac_year_2 = year_int + self.glaciological_year_start

        # Distance from the original year to each candidate
        dist_1 = np.abs(year_array - glac_year_1)
        dist_2 = np.abs(year_array - glac_year_2)

        # Choose the closer one
        result = np.where(dist_1 <= dist_2, glac_year_1, glac_year_2)

        return float(result) if result.ndim == 0 else result

    def get_dynamic_adjusted_area(
        self, start_date: float | np.ndarray, end_date: float | np.ndarray, rgi_area_version: int
    ) -> float | np.ndarray:
        """Calculate dynamically adjusted areas from annual regional data.

        Parameters
        ----------
        start_date : float | np.ndarray
            Start date of each interval, as decimal years.
        end_date : float | np.ndarray
            End date of each interval, as decimal years.
        rgi_area_version : int
            RGI version (5, 6, or 7).

        Returns
        -------
        float | np.ndarray
            Area in km2, interpolated at each midpoint between each start and end date.

        Raises
        ------
        ValueError
            If the region or area data are unavailable or invalid, or a
            midpoint requires extrapolation more than two years beyond the data.
        """
        if rgi_area_version not in (5, 6, 7):
            raise ValueError(f"Unsupported RGI area version: {rgi_area_version}")

        # Determine which file to use
        if rgi_area_version in (5, 6):
            data_filename = "dynamic_rgi6_area_km2.csv"
            version_label = "RGI6/5"
        else:
            data_filename = "dynamic_rgi7_area_km2.csv"
            version_label = "RGI7"

        data_path = Path(__file__).with_name(data_filename)
        areas = pd.read_csv(data_path, index_col="region_no")
        if not areas.index.is_unique:
            raise ValueError(f"Dynamic {version_label} area data contains duplicate regions")
        if self.rgi_id not in areas.index:
            raise ValueError(f"No dynamic {version_label} area data for region {self.name}")

        years = areas.columns.to_numpy(dtype=float)
        # Convert integer years from CSV to closest glaciological year starts
        years = np.asarray(self._convert_to_closest_glaciological_year(years))

        values = areas.loc[self.rgi_id].to_numpy(dtype=float)
        if (
            len(years) < 2
            or not np.all(np.isfinite(years))
            or not np.all(np.diff(years) > 0)
            or not np.all(np.isfinite(values))
            or np.any(values <= 0)
        ):
            raise ValueError(f"Invalid dynamic {version_label} area data for region {self.name}")

        dates = (np.asarray(start_date) + np.asarray(end_date)) / 2
        if not np.all(np.isfinite(dates)):
            raise ValueError("Dynamic area adjustment requires finite interval midpoints")
        if np.any((dates < years[0] - 2) | (dates > years[-1] + 2)):
            raise ValueError("Dynamic area adjustment cannot extrapolate more than two years")

        result = np.interp(dates, years, values)
        result = np.where(
            dates < years[0],
            values[0] + (dates - years[0]) * (values[1] - values[0]) / (years[1] - years[0]),
            result,
        )
        result = np.where(
            dates > years[-1],
            values[-1] + (dates - years[-1]) * (values[-1] - values[-2]) / (years[-1] - years[-2]),
            result,
        )
        if np.any(result <= 0):
            raise ValueError(f"Dynamic {version_label} area is not positive for region {self.name}")
        return float(result) if result.ndim == 0 else result

    def __str__(self) -> str:
        """Return the region's identifiers as a string.

        Returns
        -------
        str
            Region ID, short name, and full name.
        """
        return str(self.rgi_id) + "; " + self.name + "; " + self.long_name

    def __hash__(self) -> int:
        """Return a hash based on the region name.

        Returns
        -------
        int
            Hash value for the region name.
        """
        return hash(self.name)


# Version-specific years are placeholders copied from the original regional
# reference year until verified RGI 5, 6 and 7 reference years are available.
REGIONS = {
    "global": RGIRegion(
        rgi_id=0,
        name="global",
        long_name="Global",
        short_name="N/A",
        rgi5_area=705569,
        rgi6_area=705644,
        rgi7_area=706744,
        area_uncertainty_percentage=None,
        area_change=None,
        rgi5_area_reference_year=None,
        rgi6_area_reference_year=None,
        rgi7_area_reference_year=None,
        glaciological_year_start=0,
    ),
    "alaska": RGIRegion(
        rgi_id=1,
        name="alaska",
        long_name="Alaska",
        short_name="ALA",
        rgi5_area=86725,
        rgi6_area=86725,
        rgi7_area=86708,
        area_uncertainty_percentage=0.05,  # 5% defined in GlamBIE Assessment Algorithm
        area_change=-0.48,
        rgi5_area_reference_year=2008,
        rgi6_area_reference_year=2008,
        rgi7_area_reference_year=2009,
        glaciological_year_start=0.75,
    ),
    "western_canada_us": RGIRegion(
        rgi_id=2,
        name="western_canada_us",
        long_name="Western Canada & USA",
        short_name="WNA",
        rgi5_area=14556,
        rgi6_area=14524,
        rgi7_area=14521,
        area_uncertainty_percentage=0.05,
        area_change=-0.54,
        rgi5_area_reference_year=2001,
        rgi6_area_reference_year=2001,
        rgi7_area_reference_year=2003,
        glaciological_year_start=0.75,
    ),
    "arctic_canada_north": RGIRegion(
        rgi_id=3,
        name="arctic_canada_north",
        long_name="Arctic Canada North",
        short_name="ACN",
        rgi5_area=105128,
        rgi6_area=105111,
        rgi7_area=105370,
        area_uncertainty_percentage=0.05,
        area_change=-0.07,
        rgi5_area_reference_year=1999,
        rgi6_area_reference_year=1999,
        rgi7_area_reference_year=2000,
        glaciological_year_start=0.75,
    ),
    "arctic_canada_south": RGIRegion(
        rgi_id=4,
        name="arctic_canada_south",
        long_name="Arctic Canada South",
        short_name="ACS",
        rgi5_area=40888,
        rgi6_area=40888,
        rgi7_area=40538,
        area_uncertainty_percentage=0.05,
        area_change=-0.08,
        rgi5_area_reference_year=2000,
        rgi6_area_reference_year=2000,
        rgi7_area_reference_year=2001,
        glaciological_year_start=0.75,
    ),
    "greenland_periphery": RGIRegion(
        rgi_id=5,
        name="greenland_periphery",
        long_name="Greenland Periphery",
        short_name="GRL",
        rgi5_area=89717,
        rgi6_area=89717,
        rgi7_area=90482,
        area_uncertainty_percentage=0.05,
        area_change=-0.82,
        rgi5_area_reference_year=1999,
        rgi6_area_reference_year=1999,
        rgi7_area_reference_year=2000,
        glaciological_year_start=0.75,
    ),
    "iceland": RGIRegion(
        rgi_id=6,
        name="iceland",
        long_name="Iceland",
        rgi5_area=11060,
        rgi6_area=11060,
        rgi7_area=11060,
        short_name="ISL",
        area_uncertainty_percentage=0.05,  # 5% defined in GlamBIE Assessment Algorithm
        area_change=-0.36,
        rgi5_area_reference_year=2001,
        rgi6_area_reference_year=2001,
        rgi7_area_reference_year=2001,
        glaciological_year_start=0.75,
    ),
    "svalbard": RGIRegion(
        rgi_id=7,
        name="svalbard",
        long_name="Svalbard & Jan Mayen",
        short_name="SJM",
        rgi5_area=33959,
        rgi6_area=33959,
        rgi7_area=33959,
        area_uncertainty_percentage=0.05,  # 5% defined in GlamBIE Assessment Algorithm
        area_change=-0.26,
        rgi5_area_reference_year=2006,
        rgi6_area_reference_year=2006,
        rgi7_area_reference_year=2007,
        glaciological_year_start=0.75,
    ),
    "scandinavia": RGIRegion(
        rgi_id=8,
        name="scandinavia",
        long_name="Scandinavia",
        short_name="SCA",
        rgi5_area=2851,
        rgi6_area=2949,
        rgi7_area=2948,
        area_uncertainty_percentage=0.05,
        area_change=-0.27,
        rgi5_area_reference_year=2002,
        rgi6_area_reference_year=2002,
        rgi7_area_reference_year=2003,
        glaciological_year_start=0.75,
    ),
    "russian_arctic": RGIRegion(
        rgi_id=9,
        name="russian_arctic",
        long_name="Russian Arctic",
        short_name="RUA",
        rgi5_area=51592,
        rgi6_area=51592,
        rgi7_area=51595,
        area_uncertainty_percentage=0.05,
        area_change=-0.08,
        rgi5_area_reference_year=2001,
        rgi6_area_reference_year=2001,
        rgi7_area_reference_year=2005,
        glaciological_year_start=0.75,
    ),
    "north_asia": RGIRegion(
        rgi_id=10,
        name="north_asia",
        long_name="North Asia",
        short_name="ASN",
        rgi5_area=2410,
        rgi6_area=2410,
        rgi7_area=2643,
        area_uncertainty_percentage=0.05,
        area_change=-0.43,
        rgi5_area_reference_year=2008,
        rgi6_area_reference_year=2008,
        rgi7_area_reference_year=2003,
        glaciological_year_start=0.75,
    ),
    "central_europe": RGIRegion(
        rgi_id=11,
        name="central_europe",
        long_name="Central Europe",
        short_name="CEU",
        rgi5_area=2075,
        rgi6_area=2092,
        rgi7_area=2124,
        area_uncertainty_percentage=0.05,
        area_change=-0.93,
        rgi5_area_reference_year=2003,
        rgi6_area_reference_year=2003,
        rgi7_area_reference_year=2004,
        glaciological_year_start=0.75,
    ),
    "caucasus_middle_east": RGIRegion(
        rgi_id=12,
        name="caucasus_middle_east",
        long_name="Caucasus & Middle East",
        short_name="CAU",
        rgi5_area=1295,
        rgi6_area=1307,
        rgi7_area=1407,
        area_uncertainty_percentage=0.05,
        area_change=-0.53,
        rgi5_area_reference_year=1997,
        rgi6_area_reference_year=1997,
        rgi7_area_reference_year=2000,
        glaciological_year_start=0.75,
    ),
    "central_asia": RGIRegion(
        rgi_id=13,
        name="central_asia",
        long_name="Central Asia",
        short_name="ASC",
        rgi5_area=49303,
        rgi6_area=49303,
        rgi7_area=50344,
        area_uncertainty_percentage=0.05,  # 5% defined in GlamBIE Assessment Algorithm
        area_change=-0.18,
        rgi5_area_reference_year=2001,
        rgi6_area_reference_year=2001,
        rgi7_area_reference_year=2001,
        glaciological_year_start=0.75,
    ),
    "south_asia_west": RGIRegion(
        rgi_id=14,
        name="south_asia_west",
        long_name="South Asia West",
        short_name="ASW",
        rgi5_area=33568,
        rgi6_area=33568,
        rgi7_area=33075,
        area_uncertainty_percentage=0.05,
        area_change=-0.36,
        rgi5_area_reference_year=2005,
        rgi6_area_reference_year=2005,
        rgi7_area_reference_year=2001,
        glaciological_year_start=0.75,
    ),
    "south_asia_east": RGIRegion(
        rgi_id=15,
        name="south_asia_east",
        long_name="South Asia East",
        short_name="ASE",
        rgi5_area=14734,
        rgi6_area=14734,
        rgi7_area=16049,
        area_uncertainty_percentage=0.05,
        area_change=-0.47,
        rgi5_area_reference_year=2000,
        rgi6_area_reference_year=2000,
        rgi7_area_reference_year=2001,
        glaciological_year_start=0.75,
    ),
    "low_latitudes": RGIRegion(
        rgi_id=16,
        name="low_latitudes",
        long_name="Low Latitudes",
        short_name="TRP",
        rgi5_area=2346,
        rgi6_area=2341,
        rgi7_area=1929,
        area_uncertainty_percentage=0.05,
        area_change=-1.19,
        rgi5_area_reference_year=2001,
        rgi6_area_reference_year=2001,
        rgi7_area_reference_year=1999,
        glaciological_year_start=0.0,
    ),
    "southern_andes": RGIRegion(
        rgi_id=17,
        name="southern_andes",
        long_name="Southern Andes",
        short_name="SAN",
        rgi5_area=29333,
        rgi6_area=29429,
        rgi7_area=27674,
        area_uncertainty_percentage=0.05,
        area_change=-0.18,
        rgi5_area_reference_year=2000,
        rgi6_area_reference_year=2000,
        rgi7_area_reference_year=2002,
        glaciological_year_start=0.25,
    ),
    "new_zealand": RGIRegion(
        rgi_id=18,
        name="new_zealand",
        long_name="New Zealand",
        short_name="NZL",
        rgi5_area=1162,
        rgi6_area=1162,
        rgi7_area=886,
        area_uncertainty_percentage=0.05,
        area_change=-0.69,
        rgi5_area_reference_year=1978,
        rgi6_area_reference_year=1978,
        rgi7_area_reference_year=2001,
        glaciological_year_start=0.25,
    ),
    "antarctic_and_subantarctic": RGIRegion(
        rgi_id=19,
        name="antarctic_and_subantarctic",
        long_name="Antarctic & Subantarctic Islands",
        short_name="ANT",
        rgi5_area=132867,
        rgi6_area=132867,
        rgi7_area=133432,
        area_uncertainty_percentage=0.05,
        area_change=-0.27,
        rgi5_area_reference_year=1986,
        rgi6_area_reference_year=1986,
        rgi7_area_reference_year=1991,
        glaciological_year_start=0.25,
    ),
    "high_mountain_asia": RGIRegion(
        rgi_id=20,
        name="high_mountain_asia",
        long_name="High Mountain Asia",
        short_name="HMA",
        rgi5_area=97605,
        rgi6_area=97605,
        rgi7_area=99468,
        area_uncertainty_percentage=0.05,
        area_change=-0.34,
        rgi5_area_reference_year=2002,
        rgi6_area_reference_year=2002,
        rgi7_area_reference_year=2001,
        glaciological_year_start=0.75,
    ),
}

REGIONS_BY_ID = {r.rgi_id: r for r in REGIONS.values()}
REGIONS_BY_SHORT_NAME = {r.short_name: r for r in REGIONS.values()}
