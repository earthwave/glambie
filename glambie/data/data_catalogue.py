"""Load, filter, and combine GlaMBIE timeseries datasets."""

from __future__ import annotations

import copy
import json
import warnings
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from glambie.const.data_groups import GLAMBIE_DATA_GROUPS, GlambieDataGroup
from glambie.const.regions import REGIONS, REGIONS_BY_SHORT_NAME, RGIRegion
from glambie.data.submission_system_interface import (
    fetch_all_submission_metadata_from_bucket,
    get_glambie_bucket_uri,
)
from glambie.data.timeseries import Timeseries, TimeseriesData


def _parse_uncertainty_level(
    metadata: dict[str, Any],
    field_name: str,
    default: int = 95,
) -> int:
    uncertainty_level = metadata.get(field_name, default)
    if uncertainty_level is None or pd.isna(uncertainty_level):
        return default

    if isinstance(uncertainty_level, str):
        uncertainty_level = uncertainty_level.strip().rstrip("%")

    if str(uncertainty_level) in {"68", "95"}:
        return int(uncertainty_level)

    raise ValueError(f"Unsupported uncertainty level in field '{field_name}': {uncertainty_level!r}")


class DataCatalogue:
    """Contain a catalogue of datasets.

    Parameters
    ----------
    base_path : str
        Base path used to load dataset files.
    datasets : list[Timeseries]
        Datasets held by the catalogue.
    """

    def __init__(self, base_path: str, datasets: list[Timeseries]) -> None:
        self._base_path = base_path
        self._datasets = datasets

    @staticmethod
    def from_glambie_submission_system(glambie_bucket_name: str) -> DataCatalogue:
        """
        Load a catalogue from the GlaMBIE submission system.

        Where a submission does not have an RGI Version
        (because we introduced this requirement partway through the process), we substitute 6.0.

        To get the unit, we need to load the file and check.

        Parameters
        ----------
        glambie_bucket_name : str
            Name or URI of the GlaMBIE submission bucket.

        Returns
        -------
        DataCatalogue
            Data catalogue (actually all of the data, not just metadata) containing data for GlaMBIE.
        """
        glambie_bucket_uri = get_glambie_bucket_uri(glambie_bucket_name)
        submission_system_metadata = fetch_all_submission_metadata_from_bucket(glambie_bucket_uri)

        datasets = []
        for metadata in submission_system_metadata:
            rgi_version_raw = metadata.get("rgi_version_select", "6.0")
            rgi_version_str = str(rgi_version_raw).strip().lower()
            if rgi_version_str.replace("_", " ") == "custom outlines":
                rgi_version = None
            else:
                rgi_version = int(float(rgi_version_raw))

            # create a reduced dict that only contains the metadata fields that this repo does not directly use.
            additional_metadata = {
                k: v
                for k, v in metadata.items()
                if k
                not in [
                    "region",
                    "observational_source",
                    "lead_author_name",
                    "user_group",
                    "rgi_version_select",
                ]
            }

            dataset = Timeseries(
                region=REGIONS_BY_SHORT_NAME[metadata["region"].upper()],
                data_group=GLAMBIE_DATA_GROUPS[
                    metadata["observational_source"]
                    .replace("dem_differencing", "demdiff")
                    .replace("combined", "hybrid")
                ],
                data_filepath=glambie_bucket_uri,
                user=metadata["lead_author_name"],
                user_group=metadata["user_group"],
                rgi_version=rgi_version,
                additional_metadata=additional_metadata,
                uncertainty_level=_parse_uncertainty_level(
                    metadata,
                    field_name="uncertainties_select",
                ),
            )
            dataset.load_data()
            datasets.append(dataset)

        return DataCatalogue(glambie_bucket_uri, datasets)

    @staticmethod
    def from_json_file(metadata_file_path: str | Path) -> DataCatalogue:
        """
        Load a catalogue from a JSON file.

        Parameters
        ----------
        metadata_file_path : str | Path
            full file path to json metadata catalogue file

        Returns
        -------
        DataCatalogue
            Data Catalogue for GlaMBIE.
            The data will be lazily loaded into the catalogue as required, gradually turning it into a full database.
        """
        with Path(metadata_file_path).open() as json_file:
            return DataCatalogue.from_dict(json.load(json_file))

    @staticmethod
    def from_dict(meta_data_dict: dict[str, Any]) -> DataCatalogue:
        """
        Load a catalogue from a dictionary.

        Parameters
        ----------
        meta_data_dict : dict[str, Any]
            dictionary of catalogue metadata

        Returns
        -------
        DataCatalogue
            Data Catalogue for GlaMBIE.
            The data will be lazily loaded into the catalogue as required, gradually turning it into a full database.
        """
        base_path = str(Path(*meta_data_dict["base_path"]))
        datasets_dict = meta_data_dict["datasets"]
        datasets = []
        for ds_dict in datasets_dict:
            fp = str(Path(base_path) / ds_dict["filename"])
            region = REGIONS[ds_dict["region"]]
            data_group = GLAMBIE_DATA_GROUPS[ds_dict["data_group"]]
            user_group = ds_dict["user_group"]
            unit = ds_dict["unit"]
            uncertainty_level = _parse_uncertainty_level(
                ds_dict,
                field_name="uncertainty_level",
            )
            datasets.append(
                Timeseries(
                    data_filepath=fp,
                    region=region,
                    data_group=data_group,
                    user_group=user_group,
                    unit=unit,
                    uncertainty_level=uncertainty_level,
                )
            )

        return DataCatalogue(base_path, datasets)

    @staticmethod
    def from_list(datasets_list: list[Timeseries], base_path: str | Path = "") -> DataCatalogue:
        """
        Load a catalogue from a list of Timeseries datasets.

        Parameters
        ----------
        datasets_list : list[Timeseries]
            list of Timeseries objects
        base_path : str | Path
            basepath for loading the actual data, default is an empty string ''
            Note that if the data is already loaded there is no need to set this parameter.

        Returns
        -------
        DataCatalogue
            Data Catalogue for GlaMBIE.
            The data will be lazily loaded into the catalogue as required, gradually turning it into a full database.
        """
        return DataCatalogue(str(base_path), datasets_list)

    @property
    def datasets(self) -> list[Timeseries]:
        """Return the catalogue's datasets."""
        return self._datasets

    @property
    def regions(self) -> list[RGIRegion]:
        """Return the unique regions represented in the catalogue."""
        return list({dataset.region for dataset in self._datasets if dataset.region is not None})

    @property
    def base_path(self) -> str:
        """Return the base path used to load dataset files."""
        return self._base_path

    def as_dataframe(self) -> pd.DataFrame:
        """Return the catalogue metadata as a dataframe.

        Returns
        -------
        pd.DataFrame
            Catalogue metadata as a dataframe.
        """
        metadata_list = [ds.metadata_as_dataframe() for ds in self._datasets]
        return pd.concat(metadata_list)

    def get_filtered_catalogue(
        self,
        region_name: str | None = None,
        data_group: str | None = None,
        user_group: str | None = None,
    ) -> DataCatalogue:
        """
        Filter a catalogue by region name, data group, or user group.

        Parameters
        ----------
        region_name : str | None
            region to filter by, by default None
        data_group : str | None
            data group to filter by, by default None
        user_group : str | None
            user group to filter by, by default None

        Returns
        -------
        DataCatalogue
            A filtered version of the input catalogue
        """
        datasets = self._datasets
        if region_name is not None:  # filter by region
            datasets = [s for s in datasets if s.region.name.lower() == region_name.lower()]
        if data_group is not None:  # filter by data group
            datasets = [s for s in datasets if s.data_group.name.lower() == data_group.lower()]
        if user_group is not None:  # filter by user group
            datasets = [s for s in datasets if s.user_group.lower() == user_group.lower()]
        return self.__class__(self.base_path, datasets)

    def copy(self) -> DataCatalogue:
        """
        Return a deep copy of the catalogue.

        Returns
        -------
        DataCatalogue
            Deep copy of the catalogue.
        """
        return copy.deepcopy(self)

    def load_all_data(self) -> None:
        """
        Load the timeseries data of all datasets in the catalogue.

        Load data only if it is not already loaded in a specific dataset.
        """
        for dataset in self.datasets:
            if not dataset.is_data_loaded:
                dataset.load_data()

    def is_all_data_loaded(self) -> bool:
        """
        Check whether all datasets in the catalogue have their data loaded.

        Note that this will also return True if the catalogue is empty.

        Returns
        -------
        bool
            True if all datasets have data loaded, False otherwise
        """
        return all(dataset.is_data_loaded for dataset in self.datasets)

    def datasets_are_same_unit(self) -> bool:
        """
        Check whether all datasets in the catalogue have the same unit.

        Returns
        -------
        bool
            True if all dataset units are the same, False otherwise
        """
        if len(self.datasets) > 0:
            unit = self.datasets[0].unit
            return all(dataset.unit == unit for dataset in self.datasets)
        return True

    def datasets_are_same_uncertainty_level(self, uncertainty_level: int | str) -> bool:
        """
        Check whether all datasets in the catalogue have the same uncertainty level.

        Parameters
        ----------
        uncertainty_level : int | str
            uncertainty level to compare against; supported values are 68, 95, "68%", and "95%".

        Returns
        -------
        bool
            True if all datasets have the same uncertainty level, False otherwise.
        """
        parsed_uncertainty_level = _parse_uncertainty_level(
            {"uncertainty_level": uncertainty_level},
            field_name="uncertainty_level",
        )
        if len(self.datasets) > 0:
            return all(dataset.uncertainty_level == parsed_uncertainty_level for dataset in self.datasets)
        return True

    def datasets_are_same_rgi_area_version(self) -> bool:
        """
        Check if all datasets within catalogue have the same RGI area version.

        Returns
        -------
        bool
            True if all datasets have the same RGI area version, False otherwise.
        """
        if len(self.datasets) > 0:
            rgi_version = self.datasets[0].rgi_version
            return all(dataset.rgi_version == rgi_version for dataset in self.datasets)
        return True

    def convert_all_datasets_to_rgi_area_version(self, target_rgi_version: int) -> DataCatalogue:
        """
        Convert all datasets in the catalogue to use the same RGI area version.

        Note: This is a placeholder implementation that reassigns all datasets to the
        target RGI version without performing actual area homogenisation. In future
        versions, this should include actual area conversion between RGI versions
        (e.g., using interpolation or area adjustment factors).

        Parameters
        ----------
        target_rgi_version : int
            Target RGI version to convert all datasets to (e.g., 5, 6, or 7)

        Returns
        -------
        DataCatalogue
            New data catalogue with all datasets set to the target RGI version
        """
        datasets = []
        for ds in self.datasets:
            # For now, just reassign the RGI version without changing the actual areas
            # TODO: Implement actual area homogenisation between RGI versions
            ds_copy = ds.copy()
            ds_copy.rgi_version = target_rgi_version
            datasets.append(ds_copy)
        return DataCatalogue.from_list(datasets, base_path=self._base_path)

    def get_common_period_of_datasets(self) -> tuple[np.ndarray, np.ndarray]:
        """
        Calculate arrays of the common period in all datasets in the catalogue.

        Include gaps within the timeseries.
        Note that all datasets should be at the same time resolution, e.g. annual for this operation.

        For example the two datasets ds_1 and ds_2:
        ds_1.start_dates = [2001, 2002, 2003, 2004]
        ds_1.end_dates = [2002, 2003, 2004, 2005]
        ds_2.start_dates = [2002, 2003, 2005]
        ds_2.end_dates = [2003, 2004, 2006]

        Would result in the following common period:
        >>> common_start_dates = [2002, 2003]
        >>> common_end_dates = [2003, 2004]

        Returns
        -------
        tuple[np.ndarray, np.ndarray]
            common_start_dates, common_end_dates
        """
        if len(self.datasets) > 0:
            # combine all datasets to calculate the common period
            dataset_start_dates = [ds.data.as_dataframe()["start_dates"] for ds in self.datasets]
            dataset_end_dates = [ds.data.as_dataframe()["end_dates"] for ds in self.datasets]
            return np.sort(np.array(list(set.intersection(*[set(dates) for dates in dataset_start_dates])))), np.sort(
                np.array(list(set.intersection(*[set(dates) for dates in dataset_end_dates])))
            )
        return np.array([]), np.array([])

    def get_time_span_of_datasets(self) -> tuple[float | None, float | None]:
        """
        Return the maximum time window covered by datasets in the catalogue.

        Returns
        -------
        tuple[float | None, float | None]
            minimum and maximum dates of all datasets combined in catalogue
            in the form of [min_start_date, max_end_date]
        """
        if len(self.datasets) > 0:
            min_dates = []
            max_dates = []

            for ds in self.datasets:
                min_dates.append(ds.data.min_start_date)
                max_dates.append(ds.data.max_end_date)
            return np.min(min_dates), np.max(max_dates)
        return None, None

    def average_timeseries_in_catalogue(
        self,
        remove_trend: bool = True,
        add_trend_after_averaging: bool = False,
        out_data_group: GlambieDataGroup = GLAMBIE_DATA_GROUPS["combination"],
        out_user_group: str = "combination",
    ) -> tuple[Timeseries, DataCatalogue]:
        """
        Calculate a simple average of all timeseries in the catalogue.

        Optionally remove trends and calculate the average on the anomalies.

        Parameters
        ----------
        remove_trend : bool
            if set to True, the trend over a shared time period is removed, by default True
        add_trend_after_averaging : bool
            this will add the average trends from all the input solutions in the catalogue to the averaged solution
            this flag is only active when remove_trend is set to True.
            by default False
        out_data_group : GlambieDataGroup
            data group to be assigned to combined output Timeseries metadata
            by default GLAMBIE_DATA_GROUPS["combination"]
        out_user_group : str
            user group to be assigned to combined output Timeseries metadata
            by default 'combination'


        Returns
        -------
        tuple[Timeseries, DataCatalogue]
            1. Timeseries object, containing the new combined solution
            2. DataCatalogue, containing the catalogue the operation was performed on.
               For remove_trend set to False, this is an exact copy of self.
               For remove_trend set to True, this contains the altered datasets with the trends removed

        Raises
        ------
        ValueError
            If timeseries within catalogue are not all the same unit.
        ValueError
            If timeseries within catalogue are not all provided at sigma-2 (95%) uncertainty level.
        ValueError
            If timeseries within catalogue are not all using the same RGI area version.
        ValueError
            If timeseries within catalogue have different area change adjustments.
        """
        if not self.datasets_are_same_unit():
            raise ValueError("Timeseries within catalogue need to be same unit before performing this operation.")
        if not self.datasets_are_same_uncertainty_level(95):
            raise ValueError(
                "Timeseries within catalogue need to be sigma-2 (95%) "
                "uncertainty level before performing this operation."
            )
        if not self.datasets_are_same_rgi_area_version():
            raise ValueError("All datasets must use the same RGI area version before averaging.")
        adjustments = [ds._area_change_adjustment for ds in self.datasets]
        if any(adjustment and adjustment[0] == "dynamic" for adjustment in adjustments) and (
            len(set(adjustments)) != 1 or not all(ds.area_change_applied for ds in self.datasets)
        ):
            raise ValueError("Cannot average timeseries with different area change adjustments.")

        # merge all dataframes
        catalogue_dfs = [ds.data.as_dataframe() for ds in self.datasets]

        data_catalogue_out = self.copy()  # DataCatalogue object for returning

        # remove trend / calculate beta instead of B
        if remove_trend:
            change_means_over_period = []  # keep track for adding back in case add_trend_after_averaging=True

            # get common period of all datasets in catalogue
            common_start_dates, common_end_dates = self.get_common_period_of_datasets()

            if len(common_start_dates) == 0:
                warnings.warn(
                    "Warning when removing trends. No common period detected.",
                    stacklevel=2,
                )
            for idx, df in enumerate(catalogue_dfs):
                # remove anything outside the common start and end dates
                df_sub = df[(df["start_dates"].isin(common_start_dates)) & (df["end_dates"].isin(common_end_dates))]
                df["changes"] = df["changes"] - df_sub["changes"].mean()
                data_catalogue_out.datasets[idx].data.changes = np.array(df["changes"])
                change_means_over_period.append(df_sub["changes"].mean())

        # join all catalogues by start and end dates
        # the resulting dataframe has a set of columns with repeating prefixes
        df_merged = pd.concat(
            [x.set_index(["start_dates", "end_dates"]) for x in catalogue_dfs],
            axis=1,
            keys=range(len(catalogue_dfs)),
        )
        df_merged.columns = df_merged.columns.map("{0[1]}_{0[0]}".format)
        df_merged = df_merged.sort_values(by="start_dates")
        df_merged = df_merged.reset_index()
        start_dates, end_dates = (
            np.array(df_merged["start_dates"]),
            np.array(df_merged["end_dates"]),
        )
        mean_changes = np.array(
            df_merged[df_merged.columns.intersection(df_merged.filter(regex=("changes_*")).columns.to_list())].mean(
                axis=1
            )
        )

        # UNCERTAINTIES -- more information is in GlaMBIE Assessment Algorithm document
        # 1 ) propagate observational uncertainties
        sigma_obs_uncertainty = ((df_merged.filter(regex=("errors*")) ** 2).sum(axis=1)) ** 0.5
        # divide by 1/n
        sigma_obs_uncertainty = (1 / df_merged.filter(regex=("errors*")).count(axis=1)) * sigma_obs_uncertainty

        # 2) variability of change between sources
        column_names = df_merged.columns.intersection(df_merged.filter(regex=("changes*")).columns.to_list())
        # calculate standard deviation of all differences from annual mean: TODO: what to do if rate is removed?
        df_diff_from_mean = df_merged[column_names].subtract(mean_changes, axis=0)
        arr_diff_from_mean = df_diff_from_mean[df_diff_from_mean != 0].values.flatten()
        arr_diff_from_mean = arr_diff_from_mean[~pd.isnull(arr_diff_from_mean)]  # remove nans
        stdev_differences = np.std(arr_diff_from_mean) if len(arr_diff_from_mean) > 0 else 0
        # divide stdev_differences by sqrt(N = number of different observations)
        # df_diff_from_mean.count(axis=1) this will give us the number of values that are not NaN per row
        # times 1.96 as we calculate sigma-2 uncertainties (95%), and standard deviation is sigma-1
        sigma_variability_uncertainty = 1.96 * np.array(stdev_differences / np.sqrt(df_diff_from_mean.count(axis=1)))

        # Combine two uncertainty sources assuming they are independent
        uncertainties = (sigma_obs_uncertainty**2 + sigma_variability_uncertainty**2) ** 0.5

        df_mean_annual = pd.DataFrame(
            pd.DataFrame(
                {
                    "start_dates": start_dates,
                    "end_dates": end_dates,
                    "changes": mean_changes,
                    "errors": uncertainties,
                }
            )
        )

        if add_trend_after_averaging and remove_trend:
            # add mean changes back which have been removed over the common period
            df_mean_annual["changes"] = df_mean_annual["changes"] + np.mean(change_means_over_period)

        # make Timeseries object with combined solution
        ts_data = TimeseriesData(
            start_dates=np.array(df_mean_annual["start_dates"]),
            end_dates=np.array(df_mean_annual["end_dates"]),
            changes=np.array(df_mean_annual["changes"]),
            errors=np.array(df_mean_annual["errors"]),
            glacier_area_reference=None,
            glacier_area_observed=None,
            hydrological_correction_value=None,
            remarks=None,
        )
        reference_dataset_for_metadata = self.datasets[0]  # use this as a reference for filling metadata

        combined_timeseries = Timeseries(
            region=reference_dataset_for_metadata.region,
            data_group=out_data_group,
            data=ts_data,
            unit=reference_dataset_for_metadata.unit,
            user_group=out_user_group,
            area_change_applied=reference_dataset_for_metadata.area_change_applied,
            uncertainty_level=reference_dataset_for_metadata.uncertainty_level,
            rgi_version=reference_dataset_for_metadata.rgi_version,
        )
        combined_timeseries._area_change_adjustment = reference_dataset_for_metadata._area_change_adjustment
        return combined_timeseries, data_catalogue_out

    def convert_all_datasets_to_uncertainty_level(self, target_uncertainty_level: int) -> DataCatalogue:
        """
        Convert the uncertainty values of all datasets in the catalogue to the target uncertainty level.

        Parameters
        ----------
        target_uncertainty_level : int
            Target uncertainty level to convert to. Must be 68 or 95.

        Returns
        -------
        DataCatalogue
            New data catalogue with all datasets converted to the target uncertainty level.
        """
        datasets = [ds.convert_timeseries_uncertainty_level(target_uncertainty_level) for ds in self._datasets]
        return DataCatalogue.from_list(datasets, base_path=self._base_path)

    def __len__(self) -> int:
        """Return the number of datasets in the catalogue.

        Returns
        -------
        int
            Number of datasets.
        """
        return len(self._datasets)

    def __str__(self) -> str:
        """Return a string representation of the catalogue.

        Returns
        -------
        str
            String representation of the catalogue.
        """
        return str([str(dataset) for dataset in self._datasets])
