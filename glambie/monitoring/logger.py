"""Configure application logging."""

import logging
import sys
from pathlib import Path

log = logging.getLogger(__name__)


def setup_logging(
    log_file_path: str | Path | None = None,
    log_level: str = "INFO",
    write_to_file_and_std_out: bool = True,
) -> logging.Logger:
    """
    Set up the logging for the app. A rotating file handler is used to cap the overall size of the logs.

    Parameters
    ----------
    log_file_path : str | Path | None
        The path to log to. If not set will write to stdout.
    log_level : str
        The level at which to log, as a string. There are 6 available values,
        listed at https://docs.python.org/3/library/logging.html#logging-levels
    write_to_file_and_std_out: bool
        If set True will write to file and std_out

    Returns
    -------
    logging.Logger
        The configured package logger.
    """
    if log_file_path is not None:
        log_file_path = Path(log_file_path)
        log_file_path.parent.mkdir(parents=True, exist_ok=True)

        logging.basicConfig(
            filename=str(log_file_path),
            level=log_level,
            filemode="a",
            format="[%(levelname)6s %(asctime)s, %(filename)17s, ln%(lineno)4s, in %(funcName)25s()] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )  # add timezone to date format
    else:
        logging.basicConfig(
            level=log_level,
            format="[%(levelname)6s %(asctime)s, %(filename)17s, ln%(lineno)4s, in %(funcName)25s()] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )  # add timezone to date format

    # disable debug logging for matplotlib, as they generate a large number of unecessary logs
    if log_level == "DEBUG":
        logging.getLogger("matplotlib.backends.backend_pdf").setLevel(logging.INFO)
        logging.getLogger("matplotlib.colorbar").setLevel(logging.INFO)
        logging.getLogger("matplotlib.font_manager").setLevel(logging.INFO)
        logging.getLogger("matplotlib.ticker").setLevel(logging.INFO)

    if write_to_file_and_std_out and log_file_path is not None:  # enable writing to std_out if file specified
        logging.getLogger().addHandler(logging.StreamHandler(sys.stdout))

    if log_file_path is not None and not log_file_path.exists():
        with log_file_path.open("a"):
            pass
        # chmod the log file in order to ensure that it can be appended to by other users
        log_file_path.chmod(0o666)

    log.info("Logging setup complete.")
    return log
