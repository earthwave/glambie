from dataclasses import dataclass


@dataclass
class RGIRegion:
    """Region areas and their RGI-version-specific reference years."""
    rgi_id: int
    name: str
    long_name: str
    short_name: str
    rgi5_area: float
    rgi6_area: float
    rgi7_area: float
    area_uncertainty_percentage: (
        float  # area uncertainty would be area_uncertainty_percentage * area
    )
    area_change: float  # glacier area change rate for a region (per year)
    rgi5_area_reference_year: int | None
    rgi6_area_reference_year: int | None
    rgi7_area_reference_year: int | None
    glaciological_year_start: float  # decimal of when the glaciological year starts, e.g. 0.75 would be October

    def get_adjusted_area(
        self, start_date: float, end_date: float, rgi_area_version: int
    ) -> float:
        """
        Calculates the area of a region adjusted with the area change to the given time period

        Parameters
        ----------
        start_date : float
            start date of time period to be considered
        end_date : float
            end date of time period to be considered
        rgi_area_version : int
            version of RGI area, currently implemented are 5, 6 and 7

        Returns
        -------
        float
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
            raise ValueError(
                f"Area change or RGI{rgi_area_version} reference year is unavailable for {self.name}"
            )
        time_period_mean = (start_date + end_date) / 2
        static_area = getattr(self, "rgi{}_area".format(str(rgi_area_version)))
        adjusted_area = (
            static_area
            + (time_period_mean - reference_year)
            * (self.area_change / 100)
            * static_area
        )
        return adjusted_area

    def __str__(self):
        return str(self.rgi_id) + "; " + self.name + "; " + self.long_name

    def __hash__(self):  # Make hashable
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
        rgi5_area_reference_year=2001,
        rgi6_area_reference_year=2001,
        rgi7_area_reference_year=2001,
        glaciological_year_start=0.75,
    ),
}

REGIONS_BY_ID = {r.rgi_id: r for r in REGIONS.values()}
REGIONS_BY_SHORT_NAME = {r.short_name: r for r in REGIONS.values()}
