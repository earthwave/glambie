"""YAML representers for GLAMBIE configuration objects."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from enum import Enum

    import yaml

    from glambie.config.config_classes import GlambieRunConfig, RegionRunConfig
    from glambie.const.constants import YearType
    from glambie.const.data_groups import GlambieDataGroup


def enum_class_representer(yaml_dumper: yaml.dumper.Dumper, object_to_represent: Enum) -> yaml.nodes.Node:
    """Represent an Enum using its value.

    Parameters
    ----------
    yaml_dumper : yaml.dumper.Dumper
        YAML dumper used to create the node.
    object_to_represent : Enum
        Enum instance to serialize.

    Returns
    -------
    yaml.nodes.Node
        Node containing the enum value.
    """
    return yaml_dumper.represent_data(object_to_represent.value)


def glambie_data_group_representer(
    yaml_dumper: yaml.dumper.Dumper, object_to_represent: GlambieDataGroup
) -> yaml.nodes.Node:
    """Represent a data group using its name.

    Parameters
    ----------
    yaml_dumper : yaml.dumper.Dumper
        YAML dumper used to create the node.
    object_to_represent : GlambieDataGroup
        Data group to serialize.

    Returns
    -------
    yaml.nodes.Node
        Node containing the data group name.
    """
    return yaml_dumper.represent_data(object_to_represent.name)


def glambie_run_config_representer(
    yaml_dumper: yaml.dumper.Dumper, object_to_represent: GlambieRunConfig
) -> yaml.nodes.MappingNode:
    """Represent a GlambieRunConfig as a plain dict.

    Convert regions to
    minimal dicts (region_name + enable_this_region + config_file_path).

    Uses __dict__ (not dataclasses.asdict) so that registered representers
    for nested objects (GlambieDataGroup, Enum subclasses) are invoked.

    Parameters
    ----------
    yaml_dumper : yaml.dumper.Dumper
        YAML dumper used to create the node.
    object_to_represent : GlambieRunConfig
        Run configuration to serialize.

    Returns
    -------
    yaml.nodes.MappingNode
        Mapping node containing the configuration values.
    """
    d = dict(object_to_represent.__dict__)
    # Replace full RegionRunConfig objects with minimal reference dicts
    d["regions"] = [
        {
            "region_name": r.region_name,
            "enable_this_region": True,
            "config_file_path": f"{r.region_name}.yaml",
            **({"disable_data_groups": r.disable_data_groups} if r.disable_data_groups is not None else {}),
        }
        for r in object_to_represent.regions
    ]
    return yaml_dumper.represent_dict(d)


def year_type_class_representer(yaml_dumper: yaml.dumper.Dumper, object_to_represent: YearType) -> yaml.nodes.Node:
    """Represent a YearType as a YAML node.

    Parameters
    ----------
    yaml_dumper : yaml.dumper.Dumper
        yaml dumper
    object_to_represent : YearType
        YearType object to represent

    Returns
    -------
    yaml.nodes.Node
        Node containing the year type value.
    """
    return yaml_dumper.represent_data(object_to_represent.value)


def region_run_config_class_representer(
    yaml_dumper: yaml.dumper.Dumper, object_to_represent: RegionRunConfig
) -> yaml.nodes.MappingNode:
    """
    Represent a RegionRunConfig as a YAML mapping.

    Parameters
    ----------
    yaml_dumper : yaml.dumper.Dumper
        yaml dumper
    object_to_represent : RegionRunConfig
        RegionRunConfig object to represent

    Returns
    -------
    yaml.nodes.MappingNode
        yaml map
    """
    return yaml_dumper.represent_dict(object_to_represent.__dict__)
