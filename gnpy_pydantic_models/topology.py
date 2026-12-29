from typing import Annotated, Literal, Self

from pydantic import Field, JsonValue, model_validator

from ._common import (
    Equalization,
    Identifier,
    NonNegativeInt,
    NullableNumber,
    NullableText,
    Number,
    PositiveNumber,
    RamanCoefficient,
    Restrictions,
    WireModel,
)


class Location(WireModel):
    latitude: Number | None = None
    longitude: Number | None = None
    city: NullableText = None
    region: NullableText = None


class ElementMetadata(WireModel):
    location: Location | None = None


class Element(WireModel):
    uid: Identifier
    type_variety: str | None = None
    metadata: ElementMetadata | None = None


class DesignBand(WireModel):
    f_min: PositiveNumber
    f_max: PositiveNumber | None = None
    spacing: PositiveNumber | None = None
    number_of_channels: NonNegativeInt | None = Field(None, alias="number-of-channels")


class DegreeDesignBands(WireModel):
    degree_uid: Identifier
    design_bands: list[DesignBand]


class DesignParams(WireModel):
    design_bands: list[DesignBand] | None = None
    per_degree_design_bands: dict[str, list[DesignBand]] | None = None
    per_degree_design_bands_targets: list[DegreeDesignBands] | None = None


class TransceiverElement(Element):
    type: Literal["Transceiver", "gnpy-network-topology:Transceiver"]
    params: DesignParams | None = None


class LumpedLoss(WireModel):
    position: Number
    loss: Number


class FrequencyVector(WireModel):
    frequency: list[Number]
    value: list[Number]

    @model_validator(mode="after")
    def check_lengths(self) -> Self:
        if len(self.frequency) != len(self.value):
            raise ValueError("frequency and value arrays must have the same length")
        return self


class LossCoefficientPoint(WireModel):
    frequency: Number
    loss_coef_value: Number


class DispersionPoint(WireModel):
    frequency: Number
    dispersion: Number


class FiberParams(WireModel):
    length: PositiveNumber
    length_units: Literal["km", "m", "gnpy-network-topology:km", "gnpy-network-topology:m"]
    loss_coef: Number | FrequencyVector | None = None
    loss_coef_per_frequency: list[LossCoefficientPoint] | None = None
    dispersion: Number | None = None
    dispersion_slope: Number | None = None
    dispersion_per_frequency: FrequencyVector | list[DispersionPoint] | None = None
    effective_area: Number | None = None
    gamma: Number | None = None
    pmd_coef: Number | None = None
    ref_frequency: PositiveNumber | None = None
    ref_wavelength: PositiveNumber | None = None
    att_in: Number | None = None
    con_in: NullableNumber = None
    con_out: NullableNumber = None
    lumped_losses: list[LumpedLoss] | None = None
    raman_coefficient: RamanCoefficient | None = None

    @model_validator(mode="after")
    def check_loss_coefficient(self) -> Self:
        if (self.loss_coef is None) == (not self.loss_coef_per_frequency):
            raise ValueError("provide either loss_coef or nonempty loss_coef_per_frequency")
        return self


class FiberElement(Element):
    type: Literal["Fiber", "gnpy-network-topology:Fiber"]
    params: FiberParams


class RamanPump(WireModel):
    frequency: PositiveNumber
    power: PositiveNumber
    propagation_direction: Literal[
        "coprop", "counterprop", "gnpy-network-topology:coprop", "gnpy-network-topology:counterprop"
    ]


class RamanOperational(WireModel):
    temperature: PositiveNumber
    raman_pumps: list[RamanPump]


class RamanFiberElement(Element):
    type: Literal["RamanFiber", "gnpy-network-topology:RamanFiber"]
    params: FiberParams
    operational: RamanOperational | None = None


class DegreeImpairment(WireModel):
    from_degree: Identifier
    to_degree: Identifier
    impairment_id: NonNegativeInt | None = None


class DegreePowerTarget(WireModel):
    degree_uid: Identifier
    per_degree_pch_out_db: Number | None = None
    per_degree_psd_out_mWperGHz: Number | None = None
    per_degree_psd_out_mWperSlotWidth: Number | None = None


class RoadmParams(DesignParams, Equalization):
    loss: Number | None = None
    restrictions: Restrictions | None = None
    per_degree_impairments: list[DegreeImpairment] | None = None
    per_degree_power_targets: list[DegreePowerTarget] | None = None
    per_degree_pch_out_db: dict[str, Number] | None = None
    per_degree_psd_out_mWperGHz: dict[str, Number] | None = None
    per_degree_psd_out_mWperSlotWidth: dict[str, Number] | None = None


class RoadmElement(Element):
    type: Literal["Roadm", "gnpy-network-topology:Roadm"]
    params: RoadmParams | None = None


class FusedParams(WireModel):
    loss: NullableNumber = None


class FusedElement(Element):
    type: Literal["Fused", "gnpy-network-topology:Fused"]
    params: FusedParams | None = None


class EdfaOperational(WireModel):
    gain_target: NullableNumber = None
    tilt_target: NullableNumber = None
    out_voa: NullableNumber = None
    in_voa: NullableNumber = None
    delta_p: NullableNumber = None
    f_min: PositiveNumber | None = None
    f_max: PositiveNumber | None = None


class EdfaElement(Element):
    type: Literal["Edfa", "gnpy-network-topology:Edfa"]
    operational: EdfaOperational | None = None


class BandAmplifier(WireModel):
    type_variety: str
    operational: EdfaOperational | None = None


class MultibandParams(WireModel):
    variety_list: list[str] | None = None


class MultibandElement(Element):
    type: Literal["Multiband_amplifier", "gnpy-network-topology:Multiband_amplifier"]
    amplifiers: list[BandAmplifier] | None = None
    params: MultibandParams | None = None


NetworkElement = Annotated[
    TransceiverElement | FiberElement | RamanFiberElement | RoadmElement
    | FusedElement | EdfaElement | MultibandElement,
    Field(discriminator="type"),
]


class Connection(WireModel):
    from_node: Identifier
    to_node: Identifier


class Topology(WireModel):
    """A network input or a saved network before/after autodesign."""

    elements: list[NetworkElement]
    connections: list[Connection]
    network_name: str | None = None
    metadata: dict[str, JsonValue] | list[JsonValue] | None = None

    @model_validator(mode="after")
    def check_connections(self) -> Self:
        uids = {element.uid for element in self.elements}
        if len(uids) != len(self.elements):
            raise ValueError("topology element UIDs must be unique")
        seen: set[tuple[str, str]] = set()
        for connection in self.connections:
            edge = connection.from_node, connection.to_node
            for uid in edge:
                if uid not in uids:
                    raise ValueError(f"connection refers to unknown element {uid!r}")
            if edge in seen:
                raise ValueError(f"duplicate connection {edge!r}")
            seen.add(edge)
        return self
