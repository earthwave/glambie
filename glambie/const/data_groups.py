"""Metadata for the GLAMBIE observation data groups."""

from dataclasses import dataclass


@dataclass
class GlambieDataGroup:
    """Describe a source category used in GLAMBIE processing.

    Attributes
    ----------
    name : str
        Short name of the source category.
    long_name : str
        Descriptive name of the source category.
    """

    name: str
    long_name: str  # might add some more here later


# Note that these are related to but are not exactly the same as
# the "Observational Sources" within ew_glambie_data_cleaner.
GLAMBIE_DATA_GROUPS = {
    "altimetry": GlambieDataGroup(name="altimetry", long_name="Altimetry"),
    "demdiff": GlambieDataGroup(name="demdiff", long_name="DEM differencing"),
    "gravimetry": GlambieDataGroup(name="gravimetry", long_name="Gravimetry"),
    "glaciological": GlambieDataGroup(name="glaciological", long_name="Glaciological"),
    "hybrid": GlambieDataGroup(name="hybrid", long_name="Hybrid of different data groups"),
    "demdiff_and_glaciological": GlambieDataGroup(name="demdiff_and_glaciological", long_name="DEM diff. & glaciol."),
    "combination": GlambieDataGroup(name="combination", long_name="Combination of multiple data sets"),
    "model": GlambieDataGroup(name="model", long_name="Model-based estimates"),
}
