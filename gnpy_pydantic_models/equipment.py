from typing import Literal, Self

from pydantic import Field, StrictBool, model_validator

from ._common import (
    Equalization,
    Identifier,
    NoiseCoefficients,
    NonNegativeInt,
    NullableNumber,
    NullableText,
    Number,
    PositiveNumber,
    RamanGainVector,
    Restrictions,
    WireModel,
    YangEmpty,
    YangRamanCoefficient,
)


class LibraryRevision(WireModel):
    date: str
    description: str | None = None


class ContentSchema(WireModel):
    module: list[str] | None = None


class LibraryInformation(WireModel):
    name: str | None = None
    content_schema: ContentSchema | None = Field(None, alias="content-schema")
    description: list[str] | None = None
    contact: list[str] | None = None
    organization: str | None = None
    revision: list[LibraryRevision] | None = None


EdfaType = Literal[
    "variable_gain", "fixed_gain", "openroadm", "openroadm_preamp", "openroadm_booster",
    "dual_stage", "multi_band", "advanced_model",
    "gnpy-eqpt-config:variable_gain", "gnpy-eqpt-config:fixed_gain",
    "gnpy-eqpt-config:openroadm", "gnpy-eqpt-config:openroadm_preamp",
    "gnpy-eqpt-config:openroadm_booster", "gnpy-eqpt-config:dual_stage",
    "gnpy-eqpt-config:multi_band", "gnpy-eqpt-config:advanced_model",
]


class EdfaEquipment(WireModel):
    type_variety: Identifier
    type_def: EdfaType = "variable_gain"
    other_name: list[str] | None = None
    f_min: PositiveNumber | None = None
    f_max: PositiveNumber | None = None
    gain_flatmax: Number | None = None
    gain_min: Number | None = None
    extended_gain_range: Number | None = None
    p_max: Number | None = None
    allowed_for_design: StrictBool | None = None
    raman: StrictBool | None = None
    out_voa_auto: StrictBool | None = None
    in_voa_auto: StrictBool | None = None
    voa_step: Number | None = None
    pmd: Number | None = None
    pdl: Number | None = None
    nf_min: Number | None = None
    nf_max: Number | None = None
    nf0: Number | None = None
    nf_coef: NoiseCoefficients | None = None
    preamp_variety: NullableText = None
    booster_variety: NullableText = None
    amplifiers: list[Identifier] | None = None
    default_config_from_json: str | None = None
    advanced_config_from_json: str | None = None

    @model_validator(mode="after")
    def check_model_parameters(self) -> Self:
        required = {
            "variable_gain": ("gain_min", "gain_flatmax", "nf_min", "nf_max"),
            "fixed_gain": ("nf0",),
            "openroadm": ("nf_coef",),
            "dual_stage": ("preamp_variety", "booster_variety"),
            "multi_band": ("amplifiers",),
            "advanced_model": ("advanced_config_from_json",),
        }
        kind = self.type_def.split(":")[-1]
        missing = [field for field in required.get(kind, ()) if getattr(self, field) is None]
        if missing:
            raise ValueError(f"{kind} EDFA requires {', '.join(missing)}")
        return self


class LossRipplePoint(WireModel):
    frequency: PositiveNumber
    loss_coef_ripple_value: Number


class FiberEquipment(WireModel):
    type_variety: Identifier
    dispersion: Number | None = None
    gamma: Number | None = None
    pmd_coef: Number | None = None
    effective_area: Number | None = None
    ref_frequency: PositiveNumber | None = None
    ref_wavelength: PositiveNumber | None = None
    loss_coef_ripple: list[LossRipplePoint] | None = None


class RamanEfficiencyVector(WireModel):
    cr: list[Number]
    frequency_offset: list[Number]


class RamanEfficiencyPoint(WireModel):
    frequency_offset: Number
    cr: Number


class RamanFiberEquipment(FiberEquipment):
    raman_efficiency: (
        RamanEfficiencyVector | RamanGainVector | list[RamanEfficiencyPoint] | None
    ) = None
    raman_coefficient: RamanGainVector | YangRamanCoefficient | None = None


class PowerRange(WireModel):
    min_value: Number | None = None
    max_value: Number | None = None
    step: Number | None = None


class SpanEquipment(WireModel):
    power_mode: StrictBool | None = None
    delta_power_range_db: tuple[Number, Number, Number] | YangEmpty | None = None
    delta_power_range_dict_db: PowerRange | None = None
    max_length: PositiveNumber | None = None
    max_loss: NullableNumber = None
    max_fiber_lineic_loss_for_raman: Number | None = None
    target_extended_gain: Number | None = None
    length_units: str | None = None
    padding: Number | None = None
    EOL: Number | None = None
    con_in: Number | None = None
    con_out: Number | None = None
    span_loss_ref: Number | None = None
    power_slope: Number | None = None
    voa_margin: Number | None = None
    voa_step: Number | None = None


class SpectralInformation(WireModel):
    f_min: PositiveNumber | None = None
    f_max: PositiveNumber | None = None
    baud_rate: PositiveNumber | None = None
    spacing: PositiveNumber | None = None
    power_dbm: Number | None = None
    power_range_db: tuple[Number, Number, PositiveNumber] | None = None
    power_range_dict_db: PowerRange | None = None
    type_variety: str | None = None
    roll_off: NullableNumber = None
    tx_osnr: Number | None = None
    sys_margins: Number | None = None
    tx_power_dbm: NullableNumber = None
    use_si_channel_count_for_design: StrictBool | None = None


class ImpairmentFrequencyRange(WireModel):
    lower_frequency: NullableNumber = Field(None, alias="lower-frequency")
    upper_frequency: NullableNumber = Field(None, alias="upper-frequency")


class RoadmImpairment(WireModel):
    frequency_range: ImpairmentFrequencyRange | None = Field(None, alias="frequency-range")
    roadm_pmd: NullableNumber = Field(None, alias="roadm-pmd")
    roadm_cd: NullableNumber = Field(None, alias="roadm-cd")
    roadm_pdl: NullableNumber = Field(None, alias="roadm-pdl")
    roadm_inband_crosstalk: NullableNumber = Field(None, alias="roadm-inband-crosstalk")
    roadm_maxloss: NullableNumber = Field(None, alias="roadm-maxloss")
    roadm_minloss: NullableNumber = Field(None, alias="roadm-minloss")
    roadm_typloss: NullableNumber = Field(None, alias="roadm-typloss")
    roadm_pmin: NullableNumber = Field(None, alias="roadm-pmin")
    roadm_pmax: NullableNumber = Field(None, alias="roadm-pmax")
    roadm_ptyp: NullableNumber = Field(None, alias="roadm-ptyp")
    roadm_osnr: NullableNumber = Field(None, alias="roadm-osnr")
    roadm_noise_figure: NullableNumber = Field(None, alias="roadm-noise-figure")


class RoadmPathImpairment(WireModel):
    impairment_id: NonNegativeInt = Field(alias="roadm-path-impairments-id")
    express: list[RoadmImpairment] | None = Field(None, alias="roadm-express-path")
    add: list[RoadmImpairment] | None = Field(None, alias="roadm-add-path")
    drop: list[RoadmImpairment] | None = Field(None, alias="roadm-drop-path")

    @model_validator(mode="after")
    def check_path_type(self) -> Self:
        if sum(path is not None for path in (self.express, self.add, self.drop)) != 1:
            raise ValueError("a ROADM impairment must describe one of express, add, or drop")
        return self


class RoadmEquipment(Equalization):
    type_variety: str | None = None
    add_drop_osnr: Number | None = None
    pmd: Number | None = None
    pdl: Number | None = None
    restrictions: Restrictions | None = None
    roadm_path_impairments: list[RoadmPathImpairment] | None = Field(
        None, alias="roadm-path-impairments"
    )

    @model_validator(mode="after")
    def check_target(self) -> Self:
        targets = (self.target_pch_out_db, self.target_psd_out_mWperGHz,
                   self.target_out_mWperSlotWidth)
        if sum(target is not None for target in targets) != 1:
            raise ValueError("ROADM equipment must specify exactly one equalization target")
        return self


class TransceiverFrequency(WireModel):
    min: PositiveNumber
    max: PositiveNumber


class Penalty(WireModel):
    chromatic_dispersion: Number | None = None
    pmd: Number | None = None
    pdl: Number | None = None
    penalty_value: Number


class DetailedReceiver(WireModel):
    k1: Number
    k2: Number
    rx_ref_channel_power_dbm: Number = Field(alias="rx-ref-channel-power-dbm")
    ber_threshold: PositiveNumber = Field(alias="BER-threshold")
    snr_trx_db_01nm: Number = Field(alias="snr_trx_db_0.1nm")
    snr_prx_db_01nm: Number = Field(alias="snr_prx_db_0.1nm")


class TransceiverMode(WireModel):
    format: Identifier
    other_name: list[str] | None = None
    OSNR: Number | None = None
    min_spacing: PositiveNumber | None = None
    bit_rate: PositiveNumber | None = None
    cost: Number | None = None
    baud_rate: PositiveNumber | None = None
    tx_osnr: Number | None = None
    roll_off: NullableNumber = None
    tx_power_dbm: NullableNumber = None
    penalties: list[Penalty] | None = None
    detailed_rx: DetailedReceiver | None = None
    equalization_offset_db: Number | None = None
    tx_channel_power_min_dbm: Number | None = Field(None, alias="tx-channel-power-min-dbm")
    tx_channel_power_max_dbm: Number | None = Field(None, alias="tx-channel-power-max-dbm")
    rx_channel_power_min_dbm: Number | None = Field(None, alias="rx-channel-power-min-dbm")
    rx_channel_power_max_dbm: Number | None = Field(None, alias="rx-channel-power-max-dbm")


class TransceiverEquipment(WireModel):
    type_variety: Identifier
    other_name: list[str] | None = None
    comment: str | None = None
    frequency: TransceiverFrequency | None = None
    mode: list[TransceiverMode] | None = None


class EquipmentLibrary(WireModel):
    """An equipment library or an extra-equipment overlay."""

    edfa: list[EdfaEquipment] | None = Field(None, alias="Edfa")
    fiber: list[FiberEquipment] | None = Field(None, alias="Fiber")
    raman_fiber: list[RamanFiberEquipment] | None = Field(None, alias="RamanFiber")
    span: list[SpanEquipment] | None = Field(None, alias="Span")
    roadm: list[RoadmEquipment] | None = Field(None, alias="Roadm")
    si: list[SpectralInformation] | None = Field(None, alias="SI")
    transceiver: list[TransceiverEquipment] | None = Field(None, alias="Transceiver")
    library_information: LibraryInformation | None = Field(None, alias="library-information")
