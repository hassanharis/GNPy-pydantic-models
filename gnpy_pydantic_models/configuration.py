from decimal import Decimal
from typing import Literal, Self

from pydantic import StrictBool, model_validator

from ._common import (
    NoiseCoefficients,
    NonNegativeInt,
    NullableNumber,
    Number,
    PositiveNumber,
    WireModel,
)


class EdfaConfig(WireModel):
    """Default or advanced amplifier ripple and noise configuration."""

    f_min: PositiveNumber
    f_max: PositiveNumber
    nf_ripple: Number | list[Number] | None = None
    gain_ripple: Number | list[Number] | None = None
    dgt: list[Number] | None = None
    nf_fit_coeff: NoiseCoefficients | None = None


class EdfaFitRecipe(WireModel):
    """Text-table references for the bundled build_oa_json.py helper."""

    nf_fit_coeff: str
    nf_ripple: str
    gain_ripple: str
    dgt: str


class EdfaFitData(WireModel):
    """Numeric tables emitted by build_oa_json.py before adding frequency limits."""

    nf_fit_coeff: list[Number]
    nf_ripple: list[Number]
    gain_ripple: list[Number]
    dgt: list[Number]


class RamanParams(WireModel):
    flag: StrictBool | None = None
    order: NonNegativeInt | None = None
    method: Literal[
        "perturbative", "numerical", "gnpy-sim-params:perturbative", "gnpy-sim-params:numerical"
    ] | None = None
    result_spatial_resolution: PositiveNumber | None = None
    solver_spatial_resolution: PositiveNumber | None = None


class NliParams(WireModel):
    method: Literal[
        "gn_model_analytic", "ggn_approx", "ggn_spectrally_separated",
        "gnpy-sim-params:gn_model_analytic", "gnpy-sim-params:ggn_approx",
        "gnpy-sim-params:ggn_spectrally_separated",
    ] | None = None
    dispersion_tolerance: PositiveNumber | None = None
    phase_shift_tolerance: PositiveNumber | None = None
    computed_channels: list[NonNegativeInt] | None = None
    computed_number_of_channels: NonNegativeInt | None = None

    @model_validator(mode="after")
    def check_channel_selection(self) -> Self:
        if self.computed_channels is not None and self.computed_number_of_channels is not None:
            raise ValueError("choose computed_channels or computed_number_of_channels, not both")
        return self


class SimulationParams(WireModel):
    raman_params: RamanParams | None = None
    nli_params: NliParams | None = None


class SpectrumPartition(WireModel):
    f_min: PositiveNumber
    f_max: PositiveNumber
    slot_width: PositiveNumber
    baud_rate: PositiveNumber
    roll_off: NullableNumber
    delta_pdb: Number | None = None
    tx_osnr: Number | None = None
    tx_power_dbm: Number | None = None
    label: str | None = None

    @model_validator(mode="after")
    def check_frequency_range(self) -> Self:
        if Decimal(str(self.f_max)) < Decimal(str(self.f_min)):
            raise ValueError("f_max must be at least f_min")
        return self


class Spectrum(WireModel):
    spectrum: list[SpectrumPartition]
