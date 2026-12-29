from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    StringConstraints,
)


class WireModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid", validate_by_name=True, serialize_by_alias=True
    )


# RFC 7951 uses strings for decimal64 and a one-element array for empty leaves.
DecimalText = Annotated[str, StringConstraints(pattern=r"^[+-]?[0-9]+(?:\.[0-9]+)?$")]
Number = StrictInt | Annotated[float, Field(strict=True, allow_inf_nan=False)] | DecimalText
YangEmpty = tuple[None]
NullableNumber = Number | YangEmpty | None
NullableText = str | YangEmpty | None
Identifier = Annotated[str, StringConstraints(min_length=1)]
NonNegativeInt = Annotated[int, Field(strict=True, ge=0)]


def _positive(value: Number) -> Number:
    if float(value) <= 0:
        raise ValueError("must be greater than zero")
    return value


PositiveNumber = Annotated[Number, AfterValidator(_positive)]


class NoiseCoefficient(WireModel):
    coef_order: Annotated[int, Field(strict=True, ge=0, le=3)]
    nf_coef: Number


NoiseCoefficients = list[Number] | list[NoiseCoefficient]


class RamanGainPoint(WireModel):
    frequency_offset: Number
    g0: Number


class RamanGainVector(WireModel):
    g0: list[Number]
    frequency_offset: list[Number]


class LegacyRamanCoefficient(RamanGainVector):
    reference_frequency: PositiveNumber


class YangRamanCoefficient(WireModel):
    reference_frequency: PositiveNumber | None = None
    g0_per_frequency: list[RamanGainPoint]


RamanCoefficient = LegacyRamanCoefficient | YangRamanCoefficient


class Restrictions(WireModel):
    preamp_variety_list: list[str] | None = None
    booster_variety_list: list[str] | None = None


class Equalization(WireModel):
    target_pch_out_db: Number | None = None
    target_psd_out_mWperGHz: Number | None = None
    target_out_mWperSlotWidth: Number | None = None
