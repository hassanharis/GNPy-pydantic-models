from pydantic import Field

from ._common import Identifier, WireModel
from .configuration import EdfaConfig, SimulationParams, Spectrum, SpectrumPartition
from .equipment import EquipmentLibrary
from .results import Responses
from .services import ServiceRequests
from .topology import Topology


class YangTopology(WireModel):
    topology: Topology = Field(alias="gnpy-network-topology:topology")


class YangEquipmentLibrary(WireModel):
    equipment: EquipmentLibrary = Field(alias="gnpy-eqpt-config:equipment")


class YangEdfaConfig(WireModel):
    edfa_config: EdfaConfig = Field(alias="gnpy-edfa-config:edfa-config")


class YangSimulationParams(WireModel):
    sim_params: SimulationParams = Field(alias="gnpy-sim-params:sim-params")


class YangSpectrum(WireModel):
    spectrum: list[SpectrumPartition] = Field(alias="gnpy-spectrum:spectrum")


class YangServiceRequests(WireModel):
    services: ServiceRequests = Field(alias="gnpy-path-computation:services")


class YangResponses(WireModel):
    responses: Responses = Field(alias="gnpy-path-computation:responses")


class NamedEquipmentLibrary(YangEquipmentLibrary):
    name: Identifier


class NamedEdfaConfig(YangEdfaConfig):
    name: Identifier


class ApiSections(WireModel):
    topology: Topology | None = Field(None, alias="gnpy-network-topology:topology")
    equipment: EquipmentLibrary | None = Field(None, alias="gnpy-eqpt-config:equipment")
    services: ServiceRequests | None = Field(None, alias="gnpy-path-computation:services")
    responses: Responses | None = Field(None, alias="gnpy-path-computation:responses")
    sim_params: SimulationParams | None = Field(None, alias="gnpy-sim-params:sim-params")
    extra_eqpts: list[NamedEquipmentLibrary] | None = Field(None, alias="extra-eqpts")
    extra_configs: list[NamedEdfaConfig] | None = Field(None, alias="extra-configs")


class ApiData(ApiSections):
    spectrum: list[SpectrumPartition] | None = Field(None, alias="gnpy-spectrum:spectrum")


class YangApi(WireModel):
    api: ApiData = Field(alias="gnpy-api:api")


class LegacyApi(ApiSections):
    """Decoded API data as exported by gnpy-convert-yang --yang-to-legacy."""

    spectrum: Spectrum = Field(alias="gnpy-spectrum:spectrum")
