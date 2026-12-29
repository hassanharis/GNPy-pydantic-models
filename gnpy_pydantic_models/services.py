from typing import Literal, Self

from pydantic import Field, StrictBool, StrictInt, model_validator

from ._common import (
    Identifier,
    NonNegativeInt,
    NullableNumber,
    NullableText,
    Number,
    PositiveNumber,
    WireModel,
    YangEmpty,
)


class FrequencySlot(WireModel):
    N: StrictInt | YangEmpty | None = None
    M: NonNegativeInt | YangEmpty | None = None


class RequestHop(WireModel):
    node_id: Identifier = Field(alias="node-id")
    link_tp_id: str | None = Field(None, alias="link-tp-id")
    hop_type: Literal["LOOSE", "STRICT"] = Field(alias="hop-type")


class RequestedRouteObject(WireModel):
    index: NonNegativeInt
    num_unnum_hop: RequestHop = Field(alias="num-unnum-hop")
    explicit_route_usage: str | None = Field(None, alias="explicit-route-usage")


class ExplicitRoute(WireModel):
    route_object_include_exclude: list[RequestedRouteObject] = Field(
        alias="route-object-include-exclude"
    )


class TeBandwidth(WireModel):
    technology: str | None = None
    trx_type: Identifier
    trx_mode: NullableText = None
    spacing: PositiveNumber
    path_bandwidth: Number
    effective_freq_slot: list[FrequencySlot] | None = Field(None, alias="effective-freq-slot")
    max_nb_of_channel: NonNegativeInt | YangEmpty | None = Field(None, alias="max-nb-of-channel")
    output_power: NullableNumber = Field(None, alias="output-power")
    tx_power: NullableNumber = None


class PathConstraints(WireModel):
    te_bandwidth: TeBandwidth = Field(alias="te-bandwidth")


class PathRequest(WireModel):
    request_id: Identifier = Field(alias="request-id")
    source: Identifier
    destination: Identifier
    bidirectional: StrictBool
    src_tp_id: str | None = Field(None, alias="src-tp-id")
    dst_tp_id: str | None = Field(None, alias="dst-tp-id")
    path_constraints: PathConstraints = Field(alias="path-constraints")
    explicit_route_objects: ExplicitRoute | None = Field(None, alias="explicit-route-objects")


class SynchronizationVector(WireModel):
    relaxable: StrictBool
    disjointness: str
    request_id_number: list[Identifier] = Field(alias="request-id-number")


class Synchronization(WireModel):
    synchronization_id: Identifier = Field(alias="synchronization-id")
    svec: SynchronizationVector


class ServiceRequests(WireModel):
    path_request: list[PathRequest] = Field(alias="path-request")
    synchronization: list[Synchronization] | None = None

    @model_validator(mode="after")
    def check_request_ids(self) -> Self:
        ids = {request.request_id for request in self.path_request}
        if len(ids) != len(self.path_request):
            raise ValueError("service request IDs must be unique")
        for synchronization in self.synchronization or ():
            for request_id in synchronization.svec.request_id_number:
                if request_id not in ids:
                    raise ValueError(f"synchronization refers to unknown request {request_id!r}")
        return self
