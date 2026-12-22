"""Provide helpers for identifying the current GlaMBIE version."""


def get_glambie_bucket_name(glambie_version: int) -> str:
    """Return the Google Cloud Storage bucket name for a GlaMBIE version.

    Parameters
    ----------
    glambie_version : int
        GlaMBIE submission-system version.

    Returns
    -------
    str
        Google Cloud Storage bucket name.

    Raises
    ------
    ValueError
        If the version is unsupported.
    """
    if glambie_version == 1:
        return "glambie-submissions"
    if glambie_version == 2:
        return "glambie2-submissions"
    raise ValueError(f"Invalid glambie_version: {glambie_version}")
