from typing import Annotated, Literal

from pydantic import Field

from ._common import Identifier, NonNegativeInt, NullableNumber, NullableText, WireModel
from .services import FrequencySlot

BlockingReason = Literal[
    "NO_PATH", "NO_PATH_WITH_CONSTRAINT", "NO_FEASIBLE_BAUDRATE_WITH_SPACING",
    "NO_COMPUTED_SNR", "MODE_NOT_FEASIBLE", "NO_FEASIBLE_MODE",
    "NO_SPECTRUM", "NOT_ENOUGH_RESERVED_SPECTRUM",
]
MetricValue = NullableNumber | Literal["Infinity"]


class PerLabelAverage(WireModel):
    label: str
    average: NullableNumber


class PerLabelMetric(WireModel):
    label: str
    accumulative_value: MetricValue = Field(alias="accumulative-value")


class ScalarPathMetric(WireModel):
    metric_type: Identifier = Field(alias="metric-type")
    accumulative_value: MetricValue = Field(alias="accumulative-value")


class LabeledPathMetric(WireModel):
    metric_type: Identifier = Field(alias="metric-type")
    per_label_accumulative_value: list[PerLabelMetric] = Field(alias="per-label-accumulative-value")


PathMetric = ScalarPathMetric | LabeledPathMetric


class Transponder(WireModel):
    transponder_type: NullableText = Field(None, alias="transponder-type")
    transponder_mode: NullableText = Field(None, alias="transponder-mode")


class TransceiverDetails(Transponder):
    type: Literal["Transceiver", "gnpy-path-computation:Transceiver"]
    type_variety: str | None = Field(None, alias="type-variety")
    gsnr_01nm_db: list[PerLabelAverage] | None = Field(None, alias="gsnr-0.1nm-db")
    gsnr_signal_bw_db: list[PerLabelAverage] | None = Field(None, alias="gnsr-signal-bw-db")
    osnr_ase_01nm_db: list[PerLabelAverage] | None = Field(None, alias="osnr-ase-0.1nm-db")
    osnr_ase_signal_bw_db: list[PerLabelAverage] | None = Field(None, alias="osnr-ase-signal-bw-db")
    cd_ps_per_nm: list[PerLabelAverage] | None = Field(None, alias="cd-ps-per-nm")
    pmd_ps: list[PerLabelAverage] | None = Field(None, alias="pmd-ps")
    pdl_db: list[PerLabelAverage] | None = Field(None, alias="pdl-db")
    latency_ms: NullableNumber = Field(None, alias="latency-ms")
    actual_pch_out_dbm: list[PerLabelAverage] | None = Field(None, alias="actual-pch-out-dbm")
    cd_penalty_db: list[PerLabelAverage] | None = Field(None, alias="cd-penalty-db")
    pmd_penalty_db: list[PerLabelAverage] | None = Field(None, alias="pmd-penalty-db")
    pdl_penalty_db: list[PerLabelAverage] | None = Field(None, alias="pdl-penalty-db")


class AmplifierDetails(WireModel):
    type_variety: str | None = Field(None, alias="type-variety")
    effective_gain_db: NullableNumber = Field(
        None, alias="effective-gain-db-before-att-in-and-before-output-voa"
    )
    p_in_dbm: NullableNumber = Field(None, alias="p-in-dbm")
    p_out_dbm: NullableNumber = Field(None, alias="p-out-dbm")
    p_out_per_ch_dbm: list[PerLabelAverage] | None = Field(None, alias="p-out-per-ch-dbm")
    nf_db: NullableNumber = None
    out_voa_db: NullableNumber = Field(None, alias="out-voa-db")
    in_voa_db: NullableNumber = Field(None, alias="in-voa-db")
    att_db: NullableNumber = Field(None, alias="att-db")


class EdfaDetails(AmplifierDetails):
    type: Literal["Edfa", "gnpy-path-computation:Edfa"]


class FiberDetails(WireModel):
    type: Literal["Fiber", "RamanFiber", "gnpy-path-computation:Fiber", "gnpy-path-computation:RamanFiber"]
    type_variety: str | None = Field(None, alias="type-variety")
    total_loss_db: NullableNumber = Field(None, alias="total-loss-in-db-incl-connectors-padding")
    length_km: NullableNumber = Field(None, alias="length-km")
    lineic_att_db_per_km: NullableNumber = Field(None, alias="lineic-att-db-per-km")
    connector_att_in_db: NullableNumber = Field(None, alias="connector-att-in-db")
    connector_att_out_db: NullableNumber = Field(None, alias="connector-att-out-db")
    padding_db: NullableNumber = Field(None, alias="padding-db")
    chromatic_dispersion_ps_per_nm: NullableNumber = Field(None, alias="chromatic-dispersion-ps-per-nm")
    fiber_pmd_ps: NullableNumber = Field(None, alias="fiber-pmd-ps")


class RoadmDetails(WireModel):
    type: Literal["Roadm", "gnpy-path-computation:Roadm"]
    type_variety: str | None = Field(None, alias="type-variety")
    actual_loss_db: list[PerLabelAverage] | None = Field(None, alias="actual-loss-db")


class FusedDetails(WireModel):
    type: Literal["Fused", "gnpy-path-computation:Fused"]
    type_variety: str | None = Field(None, alias="type-variety")
    loss_db: NullableNumber = Field(None, alias="loss-db")


class MultibandDetails(WireModel):
    type: Literal["Multiband_amplifier", "gnpy-path-computation:Multiband_amplifier"]
    type_variety: str | None = Field(None, alias="type-variety")
    amplifiers: list[AmplifierDetails] | None = None


ElementDetails = Annotated[
    TransceiverDetails | EdfaDetails | FiberDetails | RoadmDetails | FusedDetails | MultibandDetails,
    Field(discriminator="type"),
]


class Hop(WireModel):
    node_id: Identifier = Field(alias="node-id")
    link_tp_id: str | None = Field(None, alias="link-tp-id")
    hop_type: str | None = Field(None, alias="hop-type")
    details: ElementDetails | None = None


class IndexedRouteObject(WireModel):
    index: NonNegativeInt


class RouteHop(IndexedRouteObject):
    num_unnum_hop: Hop = Field(alias="num-unnum-hop")


class RouteLabel(IndexedRouteObject):
    label_hop: list[FrequencySlot] = Field(alias="label-hop")


class RouteTransponder(IndexedRouteObject):
    transponder: Transponder


class RouteRegenerator(IndexedRouteObject):
    regenerator: Transponder


class RouteObject(WireModel):
    path_route_object: RouteHop | RouteLabel | RouteTransponder | RouteRegenerator = Field(
        alias="path-route-object"
    )


class PathProperties(WireModel):
    path_metric: list[PathMetric] | None = Field(None, alias="path-metric")
    za_path_metric: list[PathMetric] | None = Field(None, alias="z-a-path-metric")
    path_route_objects: list[RouteObject] | None = Field(None, alias="path-route-objects")


class NoPath(WireModel):
    reason: Identifier = Field(alias="no-path")
    path_properties: PathProperties | None = Field(None, alias="path-properties")


class SuccessfulResponse(WireModel):
    response_id: Identifier = Field(alias="response-id")
    path_properties: PathProperties = Field(alias="path-properties")


class BlockedResponse(WireModel):
    response_id: Identifier = Field(alias="response-id")
    no_path: NoPath = Field(alias="no-path")


class Responses(WireModel):
    """Results from path requests or transmission, including per-hop details when emitted."""

    response: list[SuccessfulResponse | BlockedResponse]
