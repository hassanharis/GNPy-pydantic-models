# GNPy Pydantic models

Pydantic v2 models for LLM, AI agent and FastAPI endpoints to interface with the public JSON inputs and JSON/CSV outputs of
[GNPy 3.0.1](https://github.com/Telecominfraproject/oopt-gnpy/tree/v3.0.1) 
GNPy is not required to use the models.

```powershell
python -m pip install .
```


## Why use?

| Capability                          | Raw GNPy Inputs (`json_io` / raw JSON)                                                                                   | Pydantic Wrapper                                                                                                                                             |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Tool Schema Generation**          | None. You have to manually write JSON schemas or stuff massive example JSONs into the system prompt.                     | **Automatic.** `.model_json_schema()` gives the LLM exact types, enums, and `Field(description=...)` docstrings.                                             |
| **Self-Correction Loops**           | Cryptic Python `KeyError`s or `TypeError`s deep inside `json_io.py` that confuse the agent.                              | **Structured `ValidationError`s** tell the LLM the exact path (e.g., `elements[2].params.length`) and why it failed so it can self-correct on the next turn. |
| **Token Efficiency**                | Raw GNPy topologies and `eqpt_config.json` files are verbose, full of boilerplate fields an LLM shouldn't have to guess. | **Simplified Agent DTOs.** You can expose a clean, minimal Pydantic schema to the LLM and let Python code fill in default equipment parameters.              |
| **Unit & Hallucination Guardrails** | An LLM might pass `80` (assuming km) instead of `80000` (meters), silently ruining GSNR calculations.                    | Field validators and descriptions (`description="Fiber length in meters, e.g. 80000 for 80 km"`) catch unit hallucinations before simulation runs.           |


Instead of letting an LLM generate raw GNPy JSON files directly, expose **task-specific Pydantic tool schemas**:

1. **Create a "Simplified Intent" Schema:** Define Pydantic models for what the agent actually needs to decide (e.g., `AddSpanRequest` with `length_km: float`, `fiber_type: Literal["SSMF", "NZDSF"]`, `target_gain_db: float`).
2. **Enrich with `Field(description=...)`:** Put domain context directly in the Pydantic fields (units, valid ranges, typical values) since LLMs read schema descriptions when constructing tool calls.
3. **Map to GNPy Internally:** Inside your Python tool function, convert the validated Pydantic model into GNPy’s verbose `topology` / `eqpt_config` dictionaries, run the simulation, and return a clean Pydantic `SimulationResult` (e.g., `gsnr_db`, `osnr_db`, `margin_db`, `warnings`).

==Replacing GNPy’s custom dictionary parsing and standard classes with **[Pydantic](https://pydantic.dev/docs/validation/latest/get-started/) **models offers major benefits for input validation, FastAPI integration, and maintainability**==.

Currently, core [GNPy](https://github.com/telecominfraproject/oopt-gnpy) relies on manual JSON/XLS parsing (`gnpy/tools/json_io.py`), plain Python classes/dataclasses for network elements (`gnpy/core/elements.py`), and separate [libyang bindings](https://gnpy.readthedocs.io/en/master/about-project.html) (`oopt-gnpy-libyang`) when strict YANG schema validation is needed.
## Design

An optical-planning agent has to read and write GNPy's public files: topology, equipment, amplifier configuration, simulation parameters, spectrum, service requests, and results. Agent frameworks take a JSON Schema for each tool. These models are that schema, so the agent does not need a hand-written schema or a full example file in the prompt. Solvers and in-memory element objects stay in GNPy.

| What an agent needs | What these models supply |
| --- | --- |
| A tool schema | `model_json_schema()` emits types, enums, and the field descriptions in this package. |
| A correction it can apply | `ValidationError` names the failing location, such as `elements[2].params.length`, and the reason. |
| A smaller tool than a full topology | The models match GNPy's documents. Give the agent an intent model for the decision it is making (length, fiber type, target gain) and map that onto `Topology`, `EquipmentLibrary`, `SimulationParams`, and `ServiceRequests`. |
| Units written into the schema | Names and descriptions carry the unit (`length_km`, `length_units` of `km` or `m`, `lineic_att_db_per_km`). `length` must be positive. |

The same models cover the files GNPy writes back. A tool can return `Responses` or a `PathResultRow` as structured output.

## JSON files

| File | Legacy model | YANG JSON model |
| --- | --- | --- |
| Topology (input, Excel conversion, or saved network) | `Topology` | `YangTopology` |
| Equipment library / extra equipment | `EquipmentLibrary` | `YangEquipmentLibrary` |
| Amplifier configuration / extra configuration | `EdfaConfig` | `YangEdfaConfig` |
| Simulation parameters | `SimulationParams` | `YangSimulationParams` |
| Initial mixed-rate spectrum | `Spectrum` | `YangSpectrum` |
| Service requests and disjointness constraints | `ServiceRequests` | `YangServiceRequests` |
| Path-request and transmission results | `Responses` | `YangResponses` |
| Combined API payload, including named overlays | `LegacyApi` | `YangApi` |
| `build_oa_json.py` input references and output tables | `EdfaFitRecipe` / `EdfaFitData` | — |

```python
from pathlib import Path

from gnpy_pydantic_models import YangResponses, YangTopology

topology = YangTopology.model_validate_json(Path("network.json").read_bytes())
print([node.uid for node in topology.topology.elements])

result = YangResponses.model_validate_json(Path("result.json").read_bytes())
print([response.response_id for response in result.responses.response])
print(result.model_dump_json(exclude_unset=True, indent=2))
schema = YangTopology.model_json_schema()
```

The models preserve GNPy's wire keys, including namespaced wrappers, decimal
strings, and the YANG empty value `[null]`. Use `exclude_unset=True` when
round-tripping so omitted fields remain omitted. The two `--save-network`
options in GNPy 3.0.1 write legacy JSON, so use `Topology` for those exports.
The models validate file
structure and selected invariants; they do not convert between formats,
replace libyang validation, resolve equipment across files, or run a simulation.

## CSV reports

Use `PathResultRow` for the main path-request CSV and `OmsSummaryRow` for
`*_oms.csv`. For `*_spectrumgraph.csv`, pass a `csv.reader` to
`SpectrumGraph.from_csv_rows()`; it reads both header rows and checks the
number of slots in each row.

```python
import csv

from gnpy_pydantic_models import PathResultRow, SpectrumGraph

with open("result.csv", encoding="utf-8", newline="") as file:
    rows = [PathResultRow.model_validate(row) for row in csv.DictReader(file)]

with open("result_spectrumgraph.csv", encoding="utf-8", newline="") as file:
    graph = SpectrumGraph.from_csv_rows(csv.reader(file))
```

CSV paths, spectrum display strings, and the carried-service list are kept
in their original display format. Parse an unfilled equipment template CSV
produced by `gnpy.tools.create_eqpt_sheet` with `EquipmentTemplate.from_csv_rows()`.
Excel, terminal and plot output, and internal GNPy simulation objects are outside
this package's scope.

## Tests

```powershell
python -m pip install ".[test]"
python -m pytest
```

Install `".[test,upstream]"` on a platform supported by GNPy to also run the
compatibility tests against the GNPy 3.0.1 package.
