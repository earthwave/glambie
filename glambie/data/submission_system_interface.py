"""
Interface to the GlaMBIE data submission system.

The submission system standardises the data recieved by GlaMBIE in
a number of different ways and presents the output within a Google Bucket.

This module provides access functions for that bucket.
"""

import json
import re
from io import BytesIO
from pathlib import Path
from typing import Any

import pandas as pd
from google.cloud.storage import Client

from glambie.const.data_groups import GlambieDataGroup
from glambie.const.regions import RGIRegion

_storage_client: Client | None = None


def get_glambie_bucket_uri(glambie_bucket_name: str) -> str:
    """Construct a gs:// URI for the GlaMBIE bucket.

    Parameters
    ----------
    glambie_bucket_name : str
        Bucket name or gs:// URI.

    Returns
    -------
    str
        Fully qualified gs:// URI.
    """
    if glambie_bucket_name.startswith("gs://"):
        return glambie_bucket_name
    return f"gs://{glambie_bucket_name}"


def _instantiate_storage_client_if_needed() -> Client:
    """
    Instantiate the storage client, if needed.

    We do not do this immediately because that makes it impossible to import the module without Google Credentials.
    We use a module-scoped variable to prevent unecessarily repeatedly instantiating the client as the code runs.

    Returns
    -------
    Client
        Cached or newly created Google Cloud Storage client.
    """
    global _storage_client
    if _storage_client is None:
        _storage_client = Client(project="glambie")
    return _storage_client


def _download_blob(blob_uri: str) -> pd.DataFrame | dict[str, Any]:
    """
    Download a Binary Large Object (BLOB) from a google bucket and return it as an in-memory object.

    Parameters
    ----------
    blob_uri : str
        The URI for the blob to download

    Returns
    -------
    pd.DataFrame | dict[str, Any]
        The downloaded CSV dataframe or JSON object.

    Raises
    ------
    ValueError
        If the URI does not use the GCS scheme.
    NotImplementedError
        If the blob is neither a CSV nor a JSON file.
    """
    if not blob_uri.startswith("gs://"):
        raise ValueError(f"Expected a GCS URI, got {blob_uri!r}.")
    storage_client = _instantiate_storage_client_if_needed()
    with BytesIO() as buffer:
        storage_client.download_blob_to_file(blob_uri, buffer)
        buffer.seek(0)
        if blob_uri.endswith(".csv"):
            return pd.read_csv(buffer)
        if blob_uri.endswith(".json"):
            return json.load(buffer)
        raise NotImplementedError(f"download logic for blob uri {blob_uri} not implemented.")


def fetch_timeseries_dataframe_from_bucket(
    user_group: str,
    region: RGIRegion,
    data_group: GlambieDataGroup,
    glambie_bucket_uri: str,
) -> pd.DataFrame:
    """
    Download a particular timeseries from the submission system.

    Parameters
    ----------
    user_group : str
        The user group for the submission (called "group_name" within the submission system)
    region : RGIRegion
        The RGIRegion for the submission
    data_group : GlambieDataGroup
        The GlambieDataGroup for the submission.
        Note that 'demdiff_and_glaciological' and 'combination' Data Groups never appear in the submission system.
    glambie_bucket_uri : str
        GlaMBIE GCP bucket URI (e.g. gs://glambie2-submissions)

    Returns
    -------
    pd.DataFrame
        A dataframe containing the loaded submission data. Will have a different format per data_group.

    Raises
    ------
    TypeError
        If the bucket response is not a CSV dataframe.
    """
    submission_system_data_group_name = (
        data_group.name.lower().replace("demdiff", "dem_differencing").replace("hybrid", "combined")
    )

    csv_name_in_bucket = (
        "_".join(
            [
                region.short_name.lower(),
                submission_system_data_group_name,
                user_group.replace(" ", "_").lower(),
            ]
        )
        + ".csv"
    )

    timeseries = _download_blob(f"{glambie_bucket_uri}/{csv_name_in_bucket}")
    if not isinstance(timeseries, pd.DataFrame):
        raise TypeError(f"Expected a CSV response for {csv_name_in_bucket!r}.")
    return timeseries


def fetch_all_submission_metadata_from_bucket(glambie_bucket_uri: str) -> list[dict[str, Any]]:
    """
    Download the metadata for all submissions provided to GlaMBIE.

    This fuses the content of both the top-level meta.json and the individual submission metadata
    files within the submission system, but does not load the Dataset Information File PDF.

    Parameters
    ----------
    glambie_bucket_uri: str
        GlaMBIE GCP bucket URI (e.g. gs://glambie2-submissions)

    Returns
    -------
    list[dict[str, Any]]
        A list of dictionaries containing the metadata for each GlaMBIE submission.
        The field values provided for each submission are repeated for each individual Timeseries.

    Raises
    ------
    TypeError
        If a metadata response is not a JSON object or a list of dataset objects.
    """
    # note that here, a "dataset" is a single csv file.
    metadata = _download_blob(glambie_bucket_uri + "/meta.json")
    if not isinstance(metadata, dict):
        raise TypeError("Expected the submission metadata response to be a JSON object.")
    datasets = metadata["datasets"]
    if not isinstance(datasets, list) or not all(isinstance(dataset, dict) for dataset in datasets):
        raise TypeError("Expected the submission metadata to contain a list of dataset objects.")

    # load the other submission metadata.
    # to save effort, download each submission metadata file only once,
    # even though we duplicate the information within the Timeseries objects.
    submission_metadata_buffer: dict[str, dict[str, Any]] = {}
    for dataset in datasets:
        metadata_filename = dataset["submission_metadata_filename"]
        if metadata_filename not in submission_metadata_buffer:
            submission_metadata = _download_blob(glambie_bucket_uri + "/" + metadata_filename)
            if not isinstance(submission_metadata, dict):
                raise TypeError(f"Expected {metadata_filename!r} to contain a JSON object.")
            submission_metadata_buffer[metadata_filename] = submission_metadata
        dataset.update(submission_metadata_buffer[metadata_filename])
        # submission_metadata_filename no longer matters, so we can remove it.
        del dataset["submission_metadata_filename"]
        # we now have two copies of the group name, so remove one.
        # We keep group_name because the submission system internals mean that group_name contains
        # case information that user_group does not. We need that case information to correctly
        # identify the files within the submission system bucket.
        dataset["user_group"] = dataset["group_name"]
        del dataset["group_name"]

    return datasets


def download_dataset_information_file_to_disk(
    user_group: str,
    data_group: GlambieDataGroup,
    glambie_bucket_name: str,
    target_directory: str | Path | None = ".",
) -> None:
    """
    Download a dataset information file from the submission system.

    The file will be downloaded to a specified target directory.

    Parameters
    ----------
    user_group : str
        The user group for the submission (called "group_name" within the submission system)
    data_group : GlambieDataGroup
        The GlambieDataGroup for the submission.
        Note that 'demdiff_and_glaciological' and 'combination' Data Groups never appear in the submission system.
    glambie_bucket_name : str
        Name or URI of the GlaMBIE submission bucket.
    target_directory : str | Path | None
        The directory into which to download the file, by default the current working directory.

    Raises
    ------
    ValueError
        If no target directory is provided.
    FileNotFoundError
        If the target directory does not exist.
    """
    storage_client = _instantiate_storage_client_if_needed()
    submission_system_data_group_name = (
        data_group.name.lower().replace("demdiff", "dem_differencing").replace("hybrid", "combined")
    )

    dataset_information_filename = (
        "_".join(
            [
                submission_system_data_group_name,
                "dataset_information",
                re.sub(r"[^0-9a-zA-Z]+", "-", user_group),
            ]
        )
        + ".pdf"
    )

    if target_directory is None:
        raise ValueError("A target directory is required to download the dataset information file.")
    target_path = Path(target_directory)
    if not target_path.exists():
        raise FileNotFoundError(
            f"Cannot download dataset information file to directory {target_path} because it does not exist."
        )
    with (target_path / dataset_information_filename).open("wb") as fh:
        glambie_bucket_uri = get_glambie_bucket_uri(glambie_bucket_name)
        storage_client.download_blob_to_file(f"{glambie_bucket_uri}/{dataset_information_filename}", fh)
