import csv
import importlib
import inspect
import json
import pkgutil
from io import StringIO

import pytest
from pydantic import BaseModel, ValidationError

import gnpy_pydantic_models
from gnpy_pydantic_models import (
    EdfaConfig,
    EquipmentLibrary,
    EquipmentTemplate,
    LegacyApi,
    OmsSummaryRow,
    PathResultRow,
    ServiceRequests,
    SimulationParams,
    Spectrum,
    SpectrumGraph,
    Topology,
    YangApi,
    YangResponses,
    YangTopology,
)
from gnpy_pydantic_models.results import BlockedResponse, LabeledPathMetric
from gnpy_pydantic_models.topology import EdfaElement


def test_yang_topology_preserves_aliases_and_empty_leaves():
    payload = {
        "gnpy-network-topology:topology": {
            "elements": [{
                "uid": "amp",
                "type": "gnpy-network-topology:Edfa",
                "operational": {"gain_target": "19.50", "out_voa": [None]},
            }],
            "connections": [],
        },
    }
    result = YangTopology.model_validate_json(json.dumps(payload))
    assert isinstance(result.topology.elements[0], EdfaElement)
    assert json.loads(result.model_dump_json(exclude_unset=True)) == payload


def test_all_model_fields_have_string_descriptions():
    modules = [
        importlib.import_module(module.name)
        for module in pkgutil.walk_packages(
            gnpy_pydantic_models.__path__,
            gnpy_pydantic_models.__name__ + ".",
        )
    ]
    modules.append(gnpy_pydantic_models)

    missing = []
    for module in modules:
        for _, model_type in inspect.getmembers(module, inspect.isclass):
            if model_type is BaseModel or not issubclass(model_type, BaseModel):
                continue
            for field_name, field_info in model_type.model_fields.items():
                if not isinstance(field_info.description, str) or not field_info.description:
                    missing.append(f"{model_type.__name__}.{field_name}")

    assert missing == []


def test_topology_rejects_unknown_endpoint():
    with pytest.raises(ValidationError, match="unknown element 'missing'"):
        Topology.model_validate({
            "elements": [{"uid": "tx", "type": "Transceiver"}],
            "connections": [{"from_node": "tx", "to_node": "missing"}],
        })


def test_topology_rejects_mismatched_fiber_samples():
    with pytest.raises(ValidationError, match="must have the same length"):
        Topology.model_validate({
            "elements": [{
                "uid": "span",
                "type": "Fiber",
                "params": {
                    "length": 10,
                    "length_units": "km",
                    "loss_coef": {"frequency": [191.3e12, 196.1e12], "value": [0.2]},
                },
            }],
            "connections": [],
        })


def test_equipment_accepts_zero_step_but_rejects_incomplete_amplifier_models():
    model = EquipmentLibrary.model_validate({
        "Span": [{"delta_power_range_db": [0, 0, 0]}],
        "Edfa": [{"type_variety": "amp", "type_def": "fixed_gain", "nf0": 8}],
    })
    assert model.span and model.span[0].delta_power_range_db == (0, 0, 0)

    with pytest.raises(ValidationError, match="fixed_gain EDFA requires nf0"):
        EquipmentLibrary.model_validate({
            "Edfa": [{"type_variety": "amp", "type_def": "fixed_gain"}],
        })


def test_services_preserve_unspecified_slot_and_validate_synchronization():
    request = {
        "request-id": "01",
        "bidirectional": True,
        "source": "tx",
        "destination": "rx",
        "path-constraints": {
            "te-bandwidth": {
                "trx_type": "demo",
                "spacing": 50e9,
                "path_bandwidth": 100e9,
                "effective-freq-slot": [{"N": None, "M": None}],
            },
        },
    }
    valid = {"path-request": [request]}
    result = ServiceRequests.model_validate(valid)
    assert result.model_dump(mode="json", exclude_unset=True) == valid

    sync = {"synchronization-id": "group", "svec": {
        "relaxable": False, "disjointness": "link node", "request-id-number": ["1"],
    }}
    with pytest.raises(ValidationError, match="unknown request '1'"):
        ServiceRequests.model_validate({**valid, "synchronization": [sync]})


@pytest.mark.parametrize(("model", "payload", "message"), [
    (SimulationParams, {
        "nli_params": {"computed_channels": [1, 2], "computed_number_of_channels": 5},
    }, "not both"),
    (Spectrum, {"spectrum": [{
        "f_min": "193200000000000.0",
        "f_max": "193100000000000.0",
        "slot_width": "50000000000.0",
        "baud_rate": "32000000000.0",
        "roll_off": "0.15",
    }]}, "f_max must be at least f_min"),
    (EdfaConfig, {"f_min": True, "f_max": "196100000000000.0"}, "f_min"),
])
def test_invalid_configurations(model: type[BaseModel], payload: dict, message: str):
    with pytest.raises(ValidationError, match=message):
        model.model_validate(payload)


def test_results_include_blocked_paths_and_labeled_transmission_metrics():
    payload = {"gnpy-path-computation:responses": {"response": [
        {"response-id": "blocked", "no-path": {
            "no-path": "MODE_NOT_FEASIBLE",
            "path-properties": {"path-metric": [
                {"metric-type": "PMD_penalty", "accumulative-value": "Infinity"},
                {"metric-type": "PDL_penalty", "accumulative-value": [None]},
            ]},
        }},
        {"response-id": "reference", "path-properties": {"path-metric": [
            {"metric-type": "SNR-0.1nm", "per-label-accumulative-value": [
                {"label": "32G", "accumulative-value": "27.00"},
            ]},
        ]}},
    ]}}
    model = YangResponses.model_validate(payload)
    blocked, success = model.responses.response
    assert isinstance(blocked, BlockedResponse)
    assert not isinstance(success, BlockedResponse)
    assert success.path_properties.path_metric
    assert isinstance(success.path_properties.path_metric[0], LabeledPathMetric)
    assert json.loads(model.model_dump_json(exclude_unset=True)) == payload


def test_api_envelopes_distinguish_namespaced_and_decoded_spectrum():
    sections = {
        "gnpy-spectrum:spectrum": [],
        "extra-eqpts": [{"name": "vendor.json", "gnpy-eqpt-config:equipment": {"Fiber": []}}],
    }
    yang = YangApi.model_validate({"gnpy-api:api": sections})
    assert yang.api.extra_eqpts and yang.api.extra_eqpts[0].name == "vendor.json"
    legacy = LegacyApi.model_validate({**sections, "gnpy-spectrum:spectrum": {"spectrum": []}})
    assert legacy.spectrum.spectrum == []


def test_csv_result_rows_parse_numbers_and_missing_metrics():
    file = StringIO("response-id,Pass?,bit rate\n01,True,100.0\n02,NO_SPECTRUM,\n")
    ok, blocked = [PathResultRow.model_validate(row) for row in csv.DictReader(file)]
    assert (ok.response_id, ok.passed, ok.bit_rate) == ("01", True, 100.0)
    assert (blocked.passed, blocked.bit_rate) == ("NO_SPECTRUM", None)

    oms = OmsSummaryRow.model_validate({
        "oms_id": "link-1", "free_slots": "24", "occupied_slots": "8",
        "nb of channels": "1", "remaining 5OG channels": "3.0",
        "remaining 75G channels": "2.0", "remaining 100G channels": "1.0",
        "ABP": "0.25", "useable capacity (Gbit/s)": "100.0",
        " spectrum efficiency": "", "carried services": "['01']",
    })
    assert oms.remaining_50g_channels == 3
    assert oms.spectrum_efficiency is None


def test_spectrum_graph_uses_two_headers_and_rejects_ragged_rows():
    csv_text = "oms_id,6.25GHz slots occupations,-1,0,1\n,,193.09375,193.1,193.10625\n"
    graph = SpectrumGraph.from_csv_rows(csv.reader(StringIO(csv_text + "oms-1,,u,01,\n")))
    assert graph.grid_indices == [-1, 0, 1]
    assert graph.frequencies_thz[1] == 193.1
    assert graph.rows[0].slots == ["u", "01", ""]

    with pytest.raises(ValidationError, match="must have 3 slots"):
        SpectrumGraph.from_csv_rows(csv.reader(StringIO(csv_text + "oms-1,,u,01\n")))


def test_equipment_template_accepts_short_rows_under_repeated_headers():
    file = StringIO(
        "node_a,node_z,amp_type,att_in,amp_gain,tilt,att_out,delta_p,"
        "amp_type,att_in,amp_gain,tilt,att_out,delta_p\n01,02\n"
    )
    template = EquipmentTemplate.from_csv_rows(csv.reader(file))
    assert template.rows[0].node_a == "01"
    assert template.rows[0].node_z == "02"
