"""Generate output directories and file paths for GlaMBIE processing."""

import datetime
from pathlib import Path

from glambie.const.data_groups import GlambieDataGroup
from glambie.const.regions import RGIRegion


class OutputPathHandler:
    """Manage output paths for GlaMBIE processing.

    Parameters
    ----------
    base_path : str
        Base path for outputs.
    """

    def __init__(self, base_path: str) -> None:
        self.base_path = base_path
        Path(self.base_path).mkdir(parents=True, exist_ok=True)

    def get_region_output_folder_path(self, region: RGIRegion) -> str:
        """
        Return the folder path for saving region outputs.

        If a folder dosen't exist it is iteratively created on the fly.

        Parameters
        ----------
        region : RGIRegion
            RGI Region of outputs

        Returns
        -------
        str
            output folder path
        """
        folder_path = Path(self.base_path) / f"{region.rgi_id!s}_{region.name}"
        folder_path.mkdir(parents=True, exist_ok=True)
        return str(folder_path)

    def get_config_output_folder_path(self) -> str:
        """
        Return the folder path for saving run configs.

        If a folder dosen't exist it is iteratively created on the fly.

        Returns
        -------
        str
            output folder path
        """
        folder_path = Path(self.base_path) / "configs"
        folder_path.mkdir(parents=True, exist_ok=True)
        return str(folder_path)

    def get_logs_output_folder_path(self) -> str:
        """
        Return the folder path for saving logs.

        If a folder doesn't exist it is iteratively created on the fly.

        Returns
        -------
        str
            output folder path
        """
        folder_path = Path(self.base_path) / "logs"
        folder_path.mkdir(parents=True, exist_ok=True)
        return str(folder_path)

    def get_region_and_data_group_output_folder_path(self, region: RGIRegion, data_group: GlambieDataGroup) -> str:
        """
        Return the folder path for saving region and data-group outputs.

        If a folder dosen't exist it is iteratively created on the fly.

        Parameters
        ----------
        region : RGIRegion
            RGI Region of outputs
        data_group : GlambieDataGroup
            Glambie Data Group of outputs

        Returns
        -------
        str
            output folder path
        """
        folder_path = Path(self.get_region_output_folder_path(region)) / data_group.name
        folder_path.mkdir(parents=True, exist_ok=True)
        return str(folder_path)

    def get_plot_output_file_path(self, region: RGIRegion, data_group: GlambieDataGroup, plot_file_name: str) -> str:
        """
        Return the file path for saving an output plot.

        If a folder doesn't exist it is iteratively created on the fly.

        Parameters
        ----------
        region : RGIRegion
            RGI Region of outputs
        data_group : GlambieDataGroup
            Glambie Data Group of outputs
        plot_file_name : str
            filename of the plot

        Returns
        -------
        str
            output file path of plot
        """
        folder_path = Path(self.get_region_output_folder_path(region)) / data_group.name / "plots"
        folder_path.mkdir(parents=True, exist_ok=True)
        return str(folder_path / plot_file_name)

    def get_csv_output_file_path(
        self,
        region: RGIRegion,
        data_group: GlambieDataGroup,
        csv_file_name: str,
        subfolder: str = "",
    ) -> str:
        """
        Return the file path for saving an output CSV.

        If a folder doesn't exist it is iteratively created on the fly.

        Parameters
        ----------
        region : RGIRegion
            RGI Region of outputs
        data_group : GlambieDataGroup
            Glambie Data Group of outputs
        csv_file_name : str
            filename of the plot
        subfolder : str
            subfolder in which to save the plot, default ''

        Returns
        -------
        str
            output file path of csv
        """
        folder_path = Path(self.get_region_output_folder_path(region)) / data_group.name / "csvs" / subfolder
        folder_path.mkdir(parents=True, exist_ok=True)
        return str(folder_path / csv_file_name)


def get_output_path_handler_with_timestamped_subfolder(
    base_output_dir: str,
) -> OutputPathHandler:
    """
    Create an OutputPathHandler with a timestamped subfolder.

    E.g. for a base_output_dir of '/output/path'
    the OutputPathHandler objects base_path would be '/output/path/2023-05-11_12-54'
    using the timestamp when calling the function as in YYYY-mm-dd-HH-MM

    Parameters
    ----------
    base_output_dir : str
        base path of outputs

    Returns
    -------
    OutputPathHandler
        Output Path Handler object
    """
    timestamped_path = Path(base_output_dir) / datetime.datetime.now().strftime("%Y-%m-%d_%H-%M")
    return OutputPathHandler(str(timestamped_path))
