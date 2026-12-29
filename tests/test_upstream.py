import csv
import json
import shutil
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from importlib.resources import files
from pathlib import Path

import pytest
from pydantic import BaseModel

from gnpy_pydantic_models import (
    EdfaConfig,
    EdfaFitData,
    EdfaFitRecipe,
    EquipmentLibrary,
    EquipmentTemplate,
    OmsSummaryRow,
    PathResultRow,
    ServiceRequests,
    SimulationParams,
    Spectrum,
    SpectrumGraph,
    Topology,
    YangApi,
    YangEdfaConfig,
    YangEquipmentLibrary,
    YangResponses,
    YangServiceRequests,
    YangSimulationParams,
    YangSpectrum,
)
from gnpy_pydantic_models.results import RouteHop, SuccessfulResponse


@pytest.fixture(scope="module")
def examples() -> Path:
    try:
        installed = version("gnpy")
    except PackageNotFoundError:
        pytest.skip("Install the upstream extra for GNPy compatibility tests")
    if installed != "3.0.1":
        pytest.skip(f"These compatibility tests target GNPy 3.0.1, not {installed}")
    return Path(str(files("gnpy").joinpath("example-data")))


def _round_trip(model: type[BaseModel], path: Path) -> None:
    original = path.read_bytes()
    parsed = model.model_validate_json(original)
    assert json.loads(parsed.model_dump_json(exclude_unset=True)) == json.loads(original)


@pytest.mark.parametrize(("filename", "model"), [
    ("CORONET_CONUS_Topology.json", Topology),
    ("fused_roadm_example_network.json", Topology),
    ("multiband_example_network.json", Topology),
    ("raman_edfa_example_network.json", Topology),
    ("Sweden_OpenROADMv4_example_network.json", Topology),
    ("eqpt_config_multiband.json", EquipmentLibrary),
    ("eqpt_config_openroadm_ver5.json", EquipmentLibrary),
    ("extra_eqpt_config.json", EquipmentLibrary),
    ("meshTopologyExampleV2_services.json", ServiceRequests),
    ("multiband_spectrum.json", Spectrum),
    ("sim_params.json", SimulationParams),
    ("std_medium_gain_advanced_config.json", EdfaConfig),
    (str(Path("edfa_model", "OA.json")), EdfaFitRecipe),
])
def test_bundled_inputs(examples: Path, filename: str, model: type[BaseModel]):
    _round_trip(model, examples / filename)


def test_yang_writer_and_api_bundle(examples: Path, tmp_path: Path):
    from gnpy.tools.json_io import save_gnpy_json

    sections = {}
    for filename, model in [
        ("eqpt_config.json", YangEquipmentLibrary),
        ("service_pluggable.json", YangServiceRequests),
        ("sim_params.json", YangSimulationParams),
        ("initial_spectrum2.json", YangSpectrum),
        ("std_medium_gain_advanced_config.json", YangEdfaConfig),
    ]:
        filename_path = tmp_path / filename
        save_gnpy_json(json.loads((examples / filename).read_bytes()), filename_path)
        _round_trip(model, filename_path)
        sections.update(json.loads(filename_path.read_bytes()))

    amplifier = {"gnpy-edfa-config:edfa-config": sections.pop("gnpy-edfa-config:edfa-config")}
    document = {"gnpy-api:api": {
        **sections,
        "extra-configs": [{"name": "demo.json", **amplifier}],
    }}
    assert YangApi.model_validate(document).model_dump(mode="json", exclude_unset=True) == document


def test_path_request_exports(examples: Path, tmp_path: Path):
    from gnpy.tools.cli_examples import path_requests_run

    json_file = tmp_path / "path.json"
    before = tmp_path / "before.json"
    after = tmp_path / "designed.json"
    path_requests_run([
        str(examples / "meshTopologyExampleV2.json"),
        str(examples / "meshTopologyExampleV2_services.json"),
        "-o", str(json_file),
        "--save-network-before-autodesign", str(before),
        "--save-network", str(after),
    ])
    _round_trip(YangResponses, json_file)
    _round_trip(Topology, before)
    _round_trip(Topology, after)

    with json_file.with_suffix(".csv").open(encoding="utf-8", newline="") as file:
        requests = [PathResultRow.model_validate(row) for row in csv.DictReader(file)]
    with (tmp_path / "path_oms.csv").open(encoding="utf-8", newline="") as file:
        summaries = [OmsSummaryRow.model_validate(row) for row in csv.DictReader(file)]
    with (tmp_path / "path_spectrumgraph.csv").open(encoding="utf-8", newline="") as file:
        graph = SpectrumGraph.from_csv_rows(csv.reader(file))
    output = YangResponses.model_validate_json(json_file.read_bytes())
    assert requests and summaries and graph.grid_indices
    assert [row.response_id for row in requests] == [
        response.response_id for response in output.responses.response
    ]
    assert [row.oms_id for row in graph.rows] == [row.oms_id for row in summaries]


def test_transmission_export(examples: Path, tmp_path: Path):
    from gnpy.tools.cli_examples import transmission_main_example

    json_file = tmp_path / "transmission.json"
    transmission_main_example([str(examples / "edfa_example_network.json"), "-o", str(json_file)])
    _round_trip(YangResponses, json_file)
    response = YangResponses.model_validate_json(json_file.read_bytes()).responses.response[0]
    assert isinstance(response, SuccessfulResponse)
    assert response.path_properties.path_route_objects
    hop = response.path_properties.path_route_objects[-1].path_route_object
    assert isinstance(hop, RouteHop)
    assert hop.num_unnum_hop.details is not None


def test_equipment_template_export(examples: Path, tmp_path: Path):
    from gnpy.tools.create_eqpt_sheet import create_eqpt_template, read_excel

    excel = examples / "meshTopologyExampleV2.xls"
    output = tmp_path / "equipment.csv"
    create_eqpt_template(read_excel(excel), excel, output)
    with output.open(encoding="utf-8", newline="") as file:
        assert EquipmentTemplate.from_csv_rows(csv.reader(file)).rows


def test_edfa_fit_helper_export(examples: Path, tmp_path: Path):
    source = examples / "edfa_model"
    recipe = source / "OA.json"
    for filename in json.loads(recipe.read_bytes()).values():
        shutil.copyfile(source / filename, tmp_path / filename)
    subprocess.run(
        [sys.executable, str(source / "build_oa_json.py"), str(recipe)],
        cwd=tmp_path,
        check=True,
    )
    _round_trip(EdfaFitData, tmp_path / "default_edfa_config.json")
