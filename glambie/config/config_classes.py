"""Configuration control dataclasses for GlaMBIE."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import MISSING, dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Literal, Self

import yaml

from glambie.config.yaml_helpers import (
    enum_class_representer,
    glambie_data_group_representer,
    glambie_run_config_representer,
    region_run_config_class_representer,
    year_type_class_representer,
)
from glambie.const.constants import (
    ExtractTrendsMethod,
    SeasonalCorrectionMethod,
    YearType,
)
from glambie.const.data_groups import GLAMBIE_DATA_GROUPS, GlambieDataGroup

log = logging.getLogger(__name__)


class Config(ABC):
    """Abstract base class for configuration classes."""

    @classmethod
    def _validate_dict(cls: type[Config], config_dict: dict[str, Any]) -> None:
        config_dict_key_set = set(config_dict.keys())
        # All dataclass fields that may appear in input dictionaries.
        reference_dict_key_set = {k for k, v in cls.__dataclass_fields__.items() if v.init}
        # Only fields without defaults are mandatory; fields with defaults are optional.
        required_dict_key_set = {
            k
            for k, v in cls.__dataclass_fields__.items()
            if v.init and v.default is MISSING and v.default_factory is MISSING
        }

        unexpected_keys = sorted(config_dict_key_set - reference_dict_key_set)
        # Missing optional fields are allowed; only enforce truly required keys.
        missing_keys = sorted(required_dict_key_set - config_dict_key_set)
        if unexpected_keys or missing_keys:
            error_msg = f"The config dictionary is not in the correct format for {cls}. "
            if unexpected_keys:
                error_msg += f"The config dictionary contains the following unexpected keys: {unexpected_keys}. "
            if missing_keys:
                error_msg += f"The config dictionary is missing the following keys: {missing_keys}. "
            log.error(error_msg)
            raise KeyError(error_msg)

    @classmethod
    def from_yaml(cls: type[Self], yaml_abspath: str | Path) -> Self:
        """Load a configuration from a YAML file.

        Parameters
        ----------
        yaml_abspath : str | Path
            Path to the YAML file.

        Returns
        -------
        Self
            The configuration instance.
        """
        # validate we get expected values
        with Path(yaml_abspath).open(encoding="utf-8") as fh:
            config_dict = yaml.safe_load(fh)
            return cls.from_params(**config_dict)

    @classmethod
    @abstractmethod
    def from_params(cls: type[Self], **_kwargs: object) -> Self:
        """Create a configuration from parsed values.

        Parameters
        ----------
        **_kwargs : object
            Configuration values.

        Returns
        -------
        Self
            The configuration instance.
        """
        ...


@dataclass
class RegionRunConfig(Config):
    """Configuration for processing an individual region.

    Attributes
    ----------
    region_name : str
        Name of the configured region.
    year_type : YearType
        Calendar convention used for the region.
    seasonal_correction_dataset : list
        Datasets used for seasonal correction.
    region_run_settings : list
        Processing settings for the region.
    disable_data_groups : list[GlambieDataGroup] | None
        Data groups to exclude for this region.
    """

    region_name: str
    year_type: YearType
    seasonal_correction_dataset: list
    region_run_settings: list
    disable_data_groups: list[GlambieDataGroup] | None = None

    @classmethod
    def from_params(cls: type[Self], **config: object) -> Self:
        """Create a region configuration from parsed values.

        Parameters
        ----------
        **config : object
            Configuration values.

        Returns
        -------
        Self
            The region configuration.
        """
        # validate we get expected values
        cls._validate_dict(config)
        config_obj = cls(**config)
        config_obj._init_year_type()
        config_obj._init_disable_data_groups()
        return config_obj

    def _init_year_type(self) -> None:
        if not isinstance(self.year_type, YearType):
            self.year_type = YearType(self.year_type)

    def _init_disable_data_groups(self) -> None:
        if self.disable_data_groups is None:
            return

        new_datagroup_list: list[GlambieDataGroup] = []
        for group in self.disable_data_groups:
            if isinstance(group, GlambieDataGroup):
                new_datagroup_list.append(group)
            else:
                new_datagroup_list.append(GLAMBIE_DATA_GROUPS[group])
        self.disable_data_groups = new_datagroup_list

    def save_to_yaml(self, out_path: str | Path) -> None:
        """Write this region configuration to a YAML file.

        Parameters
        ----------
        out_path : str | Path
            Destination for the YAML file.
        """

        class _RegionConfigDumper(yaml.SafeDumper):
            pass

        _RegionConfigDumper.add_representer(RegionRunConfig, region_run_config_class_representer)
        _RegionConfigDumper.add_representer(GlambieDataGroup, glambie_data_group_representer)
        _RegionConfigDumper.add_representer(YearType, year_type_class_representer)
        _RegionConfigDumper.add_multi_representer(Enum, enum_class_representer)

        with Path(out_path).open("w", encoding="utf-8") as outfile:
            yaml.dump(self, outfile, Dumper=_RegionConfigDumper, default_flow_style=False, sort_keys=False)


@dataclass
class GlambieRunConfig(Config):
    """Configuration for a complete GlaMBIE processing run.

    Attributes
    ----------
    glambie_version : Literal[1, 2]
        Version of the GlaMBIE processing configuration.
    config_folder : str
        Folder name suffix for versioned region configurations.
    result_base_path : str
        Base path for processing results.
    region_config_base_path : str
        Base path for region configuration files.
    datagroups_to_calculate : list[GlambieDataGroup]
        Data groups to include in the run.
    regions : list[RegionRunConfig]
        Region configurations for the run.
    start_year : float
        First year included in the run.
    end_year : float
        Last year included in the run.
    rgi_area_version : int
        RGI area version to use.
    method_to_extract_trends : str
        Method used to extract trends.
    seasonal_correction_method : str
        Method used for seasonal correction.
    area_change_type : Literal["static", "dynamic"]
        Method used to adjust glacier area over time.
    """

    glambie_version: Literal[1, 2]
    config_folder: str
    result_base_path: str
    region_config_base_path: str
    datagroups_to_calculate: list[GlambieDataGroup]
    regions: list[RegionRunConfig]
    start_year: float
    end_year: float
    rgi_area_version: int
    method_to_extract_trends: str
    seasonal_correction_method: str
    area_change_type: Literal["static", "dynamic"]

    @classmethod
    def from_params(cls: type[Self], **config_obj: object) -> Self:
        """Create a run configuration from parsed values.

        Parameters
        ----------
        **config_obj : object
            Configuration values.

        Returns
        -------
        Self
            The run configuration.
        """
        # validate we get expected values
        cls._validate_dict(config_obj)
        config_obj = cls(**config_obj)
        config_obj._init_area_change_type()
        config_obj._init_datagroups()
        config_obj._init_method_to_extract_trends()
        config_obj._init_seasonal_correction_method()
        config_obj._init_glambie_region_run_settings()
        return config_obj

    def _init_datagroups(self) -> None:
        new_datagroup_list: list[GlambieDataGroup] = []
        for group in self.datagroups_to_calculate:  # in case already initiated
            if isinstance(group, GlambieDataGroup):
                new_datagroup_list.append(group)
            else:
                new_datagroup_list.append(GLAMBIE_DATA_GROUPS[group])
        self.datagroups_to_calculate = new_datagroup_list

    def _init_method_to_extract_trends(self) -> None:
        if not isinstance(self.method_to_extract_trends, ExtractTrendsMethod):
            self.method_to_extract_trends = ExtractTrendsMethod(self.method_to_extract_trends)

    def _init_seasonal_correction_method(self) -> None:
        if not isinstance(self.seasonal_correction_method, SeasonalCorrectionMethod):
            self.seasonal_correction_method = SeasonalCorrectionMethod(self.seasonal_correction_method)

    def _init_area_change_type(self) -> None:
        if self.area_change_type not in ("static", "dynamic"):
            error_msg = f"Unsupported area_change_type: {self.area_change_type}"
            log.error(error_msg)
            raise ValueError(error_msg)

    def _init_glambie_region_run_settings(self) -> None:
        new_regions = []
        for region in self.regions:
            if isinstance(region, RegionRunConfig):  # in case already initiated
                new_regions.append(region)
            else:
                if region["enable_this_region"]:  # else we don't include it in the config
                    config_file_path = (
                        Path(self.region_config_base_path)
                        / f"{self.config_folder}{self.glambie_version}"
                        / region["config_file_path"]
                    )
                    region_config = RegionRunConfig.from_yaml(config_file_path)
                    # check that region name is the same in both configs, throw error if not
                    if region_config.region_name != region["region_name"]:
                        error_msg = f"""The config region name from the GlambieRunConfig and the GlambieRegionConfig
                        do not match up: {region_config.region_name} != {region["region_name"]}."""
                        log.error(error_msg)
                        raise ValueError(error_msg)

                    # Parent config can optionally disable datagroups for this specific region.
                    if "disable_data_groups" in region:
                        region_config.disable_data_groups = region["disable_data_groups"]
                        region_config._init_disable_data_groups()
                    new_regions.append(region_config)
        self.regions = new_regions

    def save_to_yaml(self, output_folder_path: str | Path) -> None:
        """Write this run configuration and its region configurations to YAML.

        Parameters
        ----------
        output_folder_path : str | Path
            Destination directory for the YAML files.
        """

        class _GlambieConfigDumper(yaml.SafeDumper):
            pass

        _GlambieConfigDumper.add_representer(GlambieRunConfig, glambie_run_config_representer)
        _GlambieConfigDumper.add_representer(GlambieDataGroup, glambie_data_group_representer)
        _GlambieConfigDumper.add_multi_representer(Enum, enum_class_representer)

        output_folder = Path(output_folder_path)
        parent_outfile = output_folder / "0_parent.yaml"
        with parent_outfile.open("w", encoding="utf-8") as fh:
            yaml.dump(self, fh, Dumper=_GlambieConfigDumper, default_flow_style=False, sort_keys=False)
        # Save out the region configs as well
        for region in self.regions:
            outfile = output_folder / f"{region.region_name}.yaml"
            region.save_to_yaml(outfile)
