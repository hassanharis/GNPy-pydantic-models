"""Pydantic contracts for GNPy 3.0.1 input and output files."""

from .configuration import EdfaConfig, EdfaFitData, EdfaFitRecipe, SimulationParams, Spectrum
from .csv_results import EquipmentTemplate, OmsSummaryRow, PathResultRow, SpectrumGraph
from .documents import (
    LegacyApi,
    YangApi,
    YangEdfaConfig,
    YangEquipmentLibrary,
    YangResponses,
    YangServiceRequests,
    YangSimulationParams,
    YangSpectrum,
    YangTopology,
)
from .equipment import EquipmentLibrary
from .results import Responses
from .services import ServiceRequests
from .topology import Topology
from ._descriptions import apply_field_descriptions

apply_field_descriptions(__import__(__name__, fromlist=[""]))

__all__ = [
    "EdfaConfig",
    "EdfaFitData",
    "EdfaFitRecipe",
    "EquipmentLibrary",
    "EquipmentTemplate",
    "LegacyApi",
    "OmsSummaryRow",
    "PathResultRow",
    "Responses",
    "ServiceRequests",
    "SimulationParams",
    "Spectrum",
    "SpectrumGraph",
    "Topology",
    "YangApi",
    "YangEdfaConfig",
    "YangEquipmentLibrary",
    "YangResponses",
    "YangServiceRequests",
    "YangSimulationParams",
    "YangSpectrum",
    "YangTopology",
]
