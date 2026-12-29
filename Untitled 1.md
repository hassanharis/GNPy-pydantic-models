==**A** [Pydantic](https://pydantic.dev/) ****wrapper** is vastly superior for LLM and AI agent interfacing compared to raw GNPy inputs.**

==

Modern AI agent frameworks (LangChain, LlamaIndex, PydanticAI, OpenAI/Anthropic tool calling) are built around **JSON Schema** and **structured outputs**, which Pydantic generates natively.

Why Pydantic Wins for AI Agents

|Capability|Raw GNPy Inputs (`json_io` / raw JSON)|Pydantic Wrapper|
|---|---|---|
|**Tool Schema Generation**|None. You have to manually write JSON schemas or stuff massive example JSONs into the system prompt.|**Automatic.** `.model_json_schema()` gives the LLM exact types, enums, and `Field(description=...)` docstrings.|
|**Self-Correction Loops**|Cryptic Python `KeyError`s or `TypeError`s deep inside `json_io.py` that confuse the agent.|**Structured `ValidationError`s** tell the LLM the exact path (e.g., `elements[2].params.length`) and why it failed so it can self-correct on the next turn.|
|**Token Efficiency**|Raw GNPy topologies and `eqpt_config.json` files are verbose, full of boilerplate fields an LLM shouldn't have to guess.|**Simplified Agent DTOs.** You can expose a clean, minimal Pydantic schema to the LLM and let Python code fill in default equipment parameters.|
|**Unit & Hallucination Guardrails**|An LLM might pass `80` (assuming km) instead of `80000` (meters), silently ruining GSNR calculations.|Field validators and descriptions (`description="Fiber length in meters, e.g. 80000 for 80 km"`) catch unit hallucinations before simulation runs.|

Why Pydantic Wins for AI Agents

Export to Sheets

Recommended Pattern for an Optical Planning Agent

Instead of letting an LLM generate raw GNPy JSON files directly, expose **task-specific Pydantic tool schemas**:

1. **Create a "Simplified Intent" Schema:** Define Pydantic models for what the agent actually needs to decide (e.g., `AddSpanRequest` with `length_km: float`, `fiber_type: Literal["SSMF", "NZDSF"]`, `target_gain_db: float`).
2. **Enrich with `Field(description=...)`:** Put domain context directly in the Pydantic fields (units, valid ranges, typical values) since LLMs read schema descriptions when constructing tool calls.
3. **Map to GNPy Internally:** Inside your Python tool function, convert the validated Pydantic model into GNPy’s verbose `topology` / `eqpt_config` dictionaries, run the simulation, and return a clean Pydantic `SimulationResult` (e.g., `gsnr_db`, `osnr_db`, `margin_db`, `warnings`).

==replacing GNPy’s custom dictionary parsing and standard classes with **[Pydantic](https://pydantic.dev/docs/validation/latest/get-started/) **models offers major benefits for input validation, FastAPI integration, and maintainability, though it comes with trade-offs around physics-engine overhead and YANG compatibility.**==

Currently, core [GNPy](https://github.com/telecominfraproject/oopt-gnpy) relies on manual JSON/XLS parsing (`gnpy/tools/json_io.py`), plain Python classes/dataclasses for network elements (`gnpy/core/elements.py`), and separate [libyang bindings](https://gnpy.readthedocs.io/en/master/about-project.html) (`oopt-gnpy-libyang`) when strict YANG schema validation is needed. [[1](https://gnpy.readthedocs.io/en/master/about-project.html), [2](https://gnpy.readthedocs.io/en/master/json.html), [3](https://github.com/Telecominfraproject/oopt-gnpy/discussions/401)]

Where Pydantic Adds Real Value

- **Declarative Validation & Better Errors.** GNPy configuration files (`eqpt_config.json`, topologies, and `sim_params.json`) are deeply nested and full of conditional fields (e.g., mutual exclusivity between `target_pch_out_db`, `target_psd_out_mWperGHz`, and `target_out_mWperSlotWidth` on a ROADM). Pydantic replaces imperative `if/else` dictionary checks with clean model validators that pinpoint the exact bad field and value when a config fails. [[1](https://medium.com/techtrends-digest/why-python-developers-should-use-pydantic-in-real-applications-3f39cd2c720f), [2](https://gnpy.readthedocs.io/en/master/json.html)]
- **Native FastAPI Integration.** The official REST wrapper ([oopt-gnpy-api](https://github.com/Telecominfraproject/oopt-gnpy-api)) migrated from Flask to FastAPI. Using Pydantic models directly in GNPy eliminates the translation layer between API request/response schemas and internal simulation objects, while giving you automatic OpenAPI/JSON Schema generation out of the box. [[1](https://github.com/Telecominfraproject/oopt-gnpy-api), [2](https://pydantic.dev/docs/validation/dev/concepts/json_schema/), [3](https://www.reddit.com/r/Python/comments/16xnhim/what_problems_does_pydantic_solves_and_how_should/)]
- **Unit & Physical Constraint Enforcement.** Optical parameters are sensitive to units (Hz vs. THz, dB vs. linear, meters vs. km). Pydantic `Field` constraints (`gt=0`, `ge=...`) and `Annotated` types catch unit mix-ups (like passing `193.5` instead of `193.5e12` Hz) at load time rather than letting them silently produce bad GSNR results. [[1](https://totheroot.io/article/unveiling-the-power-of-pydantic), [2](https://gnpy.readthedocs.io/en/master/json.html)]
- **Clean Serialization.** Exporting modified topologies after auto-design (such as computed EDFA gains or VOA attenuations) becomes a single `.model_dump_json()` call instead of custom dictionary-building functions. [[1](https://www.reddit.com/r/Python/comments/16xnhim/what_problems_does_pydantic_solves_and_how_should/), [2](https://medium.com/techtrends-digest/why-python-developers-should-use-pydantic-in-real-applications-3f39cd2c720f)]

Where It Might Hurt (Trade-offs)

- **Inner-Loop Physics Performance.** GNPy’s core propagation routines (`Edfa`, `Fiber`, `RamanFiber`, `NliSolver`) frequently mutate element state or pass spectral information (`SpectralInformation`) across spans during optimization loops. Standard Python classes, `dataclasses(slots=True)`, or NumPy arrays have lower attribute-access and instantiation overhead than Pydantic models when mutated thousands of times per path computation.
- **YANG Model Friction.** Telecom Infra Project (TIP) workflows often align with IETF/OpenROADM YANG models. Pydantic does not natively parse YANG modules; if you rely on `oopt-gnpy-libyang` for strict telecom standard compliance, Pydantic won't replace that without a YANG-to-Pydantic code generator.
- **Dependency Footprint.** Core `gnpy` keeps its dependency tree focused on scientific computing (`numpy`, `scipy`, `networkx`). Adding Pydantic to the core library adds a dependency that may only be needed at the I/O boundary. [[1](https://github.com/telecominfraproject/oopt-gnpy), [2](https://github.com/mcantono/gnpy), [3](https://opg.optica.org/jocn/abstract.cfm?uri=jocn-12-6-C31), [4](https://gnpy.readthedocs.io/en/master/about-project.html), [5](https://gnpy.readthedocs.io/en/master/gnpy-api-tools.html), [6](https://gnpy.readthedocs.io/en/master/json.html), [7](https://medium.com/@nishthakukreti.01/pydantic-vs-dataclass-640ed78a5f7c)]

Recommended Architecture

If you are building a wrapper around GNPy or refactoring a fork, **use a boundary pattern rather than rewriting `gnpy.core`:**

1. **Keep `gnpy.core` lightweight.** Leave the physical layer elements (`elements.py`) and solvers as plain classes or slotted dataclasses for fast numerical execution.
2. **Use Pydantic at the I/O and API edge.** Define Pydantic models for `eqpt_config`, `topology`, `service_requests`, and `sim_params` to validate user inputs, generate JSON schemas, and power FastAPI endpoints, then map those validated models into GNPy's core objects. [[1](https://pydantic.dev/docs/validation/dev/concepts/json_schema/), [2](https://www.reddit.com/r/Python/comments/16xnhim/what_problems_does_pydantic_solves_and_how_should/), [3](https://gnpy.readthedocs.io/en/master/json.html), [4](https://medium.com/@nishthakukreti.01/pydantic-vs-dataclass-640ed78a5f7c), [5](https://github.com/Telecominfraproject/oopt-gnpy/discussions/401)]