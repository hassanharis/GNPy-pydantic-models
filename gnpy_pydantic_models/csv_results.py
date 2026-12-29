from collections.abc import Iterable, Sequence
from typing import Annotated, Self

from pydantic import BeforeValidator, Field, model_validator

from ._common import Identifier, WireModel
from .results import BlockingReason


def _blank_to_none(value: object) -> object:
    return None if value == "" else value


CsvNumber = Annotated[float | None, BeforeValidator(_blank_to_none)]
CsvCount = Annotated[int | None, BeforeValidator(_blank_to_none)]


class PathResultRow(WireModel):
    response_id: Identifier = Field(alias="response-id")
    source: str = ""
    destination: str = ""
    path_bandwidth: CsvNumber = None
    passed: bool | BlockingReason = Field(alias="Pass?")
    transponder_pairs: CsvCount = Field(None, alias="nb of tsp pairs")
    total_cost: CsvNumber = Field(None, alias="total cost")
    transponder_type: str = Field("", alias="transponder-type")
    transponder_mode: str = Field("", alias="transponder-mode")
    bit_rate: CsvNumber = Field(None, alias="bit rate")
    osnr_01nm_avg: CsvNumber = Field(None, alias="OSNR-0.1nm (average)")
    snr_01nm_avg: CsvNumber = Field(None, alias="SNR-0.1nm (average)")
    snr_bandwidth_avg: CsvNumber = Field(None, alias="SNR-bandwidth (average)")
    snr_01nm_min: CsvNumber = Field(None, alias="SNR-0.1nm (min)")
    snr_01nm_max: CsvNumber = Field(None, alias="SNR-0.1nm (max)")
    pdl_penalty: CsvNumber = Field(None, alias="PDL_penalty")
    cd_penalty: CsvNumber = Field(None, alias="CD_penalty")
    pmd_penalty: CsvNumber = Field(None, alias="PMD_penalty")
    min_required_osnr: CsvNumber = Field(None, alias="min required OSNR (inc. margin)")
    baud_rate: CsvNumber = Field(None, alias="baud rate (Gbaud)")
    input_power_dbm: CsvNumber = Field(None, alias="input power (dBm)")
    path: str = ""
    spectrum: str = Field("", alias="spectrum (N,M)")
    reversed_osnr_01nm_avg: CsvNumber = Field(None, alias="reversed path OSNR-0.1nm (average)")
    reversed_snr_01nm_avg: CsvNumber = Field(None, alias="reversed path SNR-0.1nm (average)")
    reversed_snr_bandwidth_avg: CsvNumber = Field(None, alias="reversed path SNR-bandwidth (average)")
    reversed_snr_01nm_min: CsvNumber = Field(None, alias="reversed path SNR-0.1nm (min)")
    reversed_snr_01nm_max: CsvNumber = Field(None, alias="reversed path SNR-0.1nm (max)")
    reversed_pdl_penalty: CsvNumber = Field(None, alias="reversed path PDL_penalty")
    reversed_cd_penalty: CsvNumber = Field(None, alias="reversed path CD_penalty")
    reversed_pmd_penalty: CsvNumber = Field(None, alias="reversed path PMD_penalty")


class OmsSummaryRow(WireModel):
    oms_id: Identifier
    free_slots: int
    occupied_slots: int
    channel_count: int = Field(alias="nb of channels")
    remaining_50g_channels: int = Field(alias="remaining 5OG channels")
    remaining_75g_channels: int = Field(alias="remaining 75G channels")
    remaining_100g_channels: int = Field(alias="remaining 100G channels")
    access_blocking_probability: float = Field(alias="ABP")
    usable_capacity_gbps: float = Field(alias="useable capacity (Gbit/s)")
    spectrum_efficiency: CsvNumber = Field(alias=" spectrum efficiency")
    carried_services: str = Field(alias="carried services")


class SpectrumGraphRow(WireModel):
    oms_id: Identifier
    slots: list[str]


class SpectrumGraph(WireModel):
    """The two-header CSV whose columns depend on the simulated optical grid."""

    grid_indices: list[int] = Field(min_length=1)
    frequencies_thz: list[float]
    rows: list[SpectrumGraphRow]

    @model_validator(mode="after")
    def check_widths(self) -> Self:
        width = len(self.grid_indices)
        if len(self.frequencies_thz) != width:
            raise ValueError("frequency and grid headers must have the same length")
        for row in self.rows:
            if len(row.slots) != width:
                raise ValueError(f"spectrum row {row.oms_id!r} must have {width} slots")
        return self

    @classmethod
    def from_csv_rows(cls, rows: Iterable[Sequence[str]]) -> Self:
        records = (row for row in rows if row)
        indices = next(records, ())
        frequencies = next(records, ())
        if tuple(indices[:2]) != ("oms_id", "6.25GHz slots occupations"):
            raise ValueError("missing spectrum graph grid header")
        if tuple(frequencies[:2]) != ("", ""):
            raise ValueError("missing spectrum graph frequency header")
        graph_rows = []
        for row in records:
            if len(row) < 2 or row[1] != "":
                raise ValueError("invalid spectrum graph row: expected an OMS ID and a blank column")
            graph_rows.append({"oms_id": row[0], "slots": row[2:]})
        return cls.model_validate({
            "grid_indices": indices[2:],
            "frequencies_thz": frequencies[2:],
            "rows": graph_rows,
        })


class EquipmentTemplateRow(WireModel):
    node_a: Identifier
    node_z: Identifier


class EquipmentTemplate(WireModel):
    """Unfilled equipment CSV produced by gnpy.tools.create_eqpt_sheet."""

    rows: list[EquipmentTemplateRow]

    @classmethod
    def from_csv_rows(cls, rows: Iterable[Sequence[str]]) -> Self:
        records = (row for row in rows if row)
        amp_columns = ("amp_type", "att_in", "amp_gain", "tilt", "att_out", "delta_p")
        if tuple(next(records, ())) != ("node_a", "node_z") + amp_columns * 2:
            raise ValueError("missing or invalid equipment template header")
        template_rows = []
        for row in records:
            if len(row) != 2:
                raise ValueError("an unfilled equipment template row must have two node IDs")
            template_rows.append({"node_a": row[0], "node_z": row[1]})
        return cls.model_validate({"rows": template_rows})
