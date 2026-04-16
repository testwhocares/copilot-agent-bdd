# Architecture

## System Overview

The system consists of two loosely coupled components that work together through a simple HTTP API:

```
┌─────────────────────────────────────────────────────────────────┐
│  VSCode / GitHub Copilot Chat                                   │
│                                                                 │
│  User types:  @bdd /generate-bdd <description>                 │
│               @bdd /impact-bdd                                  │
│                        │                                        │
│  ┌──────────────────────▼──────────────────────────────────┐   │
│  │          Copilot Extension (TypeScript)                  │   │
│  │                                                          │   │
│  │  extension.ts          ← registers @bdd participant      │   │
│  │  commands/generateBdd.ts  ← /generate-bdd handler       │   │
│  │  commands/impactBdd.ts    ← /impact-bdd handler         │   │
│  │  utils/agentClient.ts     ← HTTP calls to agent         │   │
│  └──────────────────────┬──────────────────────────────────┘   │
│                          │  HTTP POST                           │
└──────────────────────────┼─────────────────────────────────────┘
                           │ localhost:5000
┌──────────────────────────▼─────────────────────────────────────┐
│  Local Agent Service (Python / Flask)                           │
│                                                                 │
│  orchestrator.py    ← Flask routes: /generate-bdd /impact-bdd  │
│       │                                                         │
│       ├── repo_loader.py     ← Read .feature + .java files     │
│       ├── code_parser.py     ← Parse Java AST / regex          │
│       ├── bdd_parser.py      ← Parse Gherkin + step defs       │
│       ├── diff_analyzer.py   ← Parse git diff                  │
│       ├── mapper.py          ← Link code changes → scenarios   │
│       └── context_builder.py ← Build structured prompt         │
└──────────────────────────┬─────────────────────────────────────┘
                           │  Structured JSON + Prompt
┌──────────────────────────▼─────────────────────────────────────┐
│  Extension receives context                                     │
│       │                                                         │
│       └── vscode.lm.selectChatModels({ vendor: "copilot" })    │
│           model.sendRequest(prompt)                             │
│                │                                                │
│  ┌─────────────▼────────────────┐                              │
│  │  GitHub Copilot (GPT-4o)     │  ← All reasoning here       │
│  │  Generates Gherkin / JSON    │                              │
│  └──────────────────────────────┘                              │
└─────────────────────────────────────────────────────────────────┘
```

---

## Component Responsibilities

### Extension (VSCode – TypeScript)

| File | Responsibility |
|---|---|
| `extension.ts` | Register `@bdd` chat participant, handle activation, save-feature command |
| `commands/generateBdd.ts` | Parse user message, call agent, inject into Copilot, stream output |
| `commands/impactBdd.ts` | Get diff, call agent, inject into Copilot, parse and render JSON response |
| `utils/agentClient.ts` | Typed HTTP client for agent endpoints |

The extension does **not** perform analysis. It is a thin bridge between the user, the agent, and Copilot.

---

### Agent Service (Python – Flask)

| Module | Responsibility |
|---|---|
| `orchestrator.py` | Flask routes, request routing, response assembly |
| `repo_loader.py` | Resolve config-driven paths, read feature/Java/step-def files, support shallow clone |
| `code_parser.py` | Parse Java source with `javalang` AST (regex fallback), extract classes/methods/algorithms |
| `bdd_parser.py` | Parse `.feature` files into Feature/Scenario/Step objects; parse step annotations from Java |
| `diff_analyzer.py` | Parse unified git diff; extract changed files and methods |
| `mapper.py` | Link changed code → algorithms → BDD scenarios using keyword heuristics |
| `context_builder.py` | Extract entities/rules from text, find similar scenarios, build Copilot prompts |

---

## Data Flow

### /generate-bdd

```
User input (plain text)
    │
    ▼
context_builder.extract_entities()     ← regex patterns for name/DOB/SSN etc.
context_builder.extract_rules()        ← fuzzy/exact/threshold patterns
    │
    ▼
repo_loader.get_feature_files()
bdd_parser.parse_all_features()
    │
    ▼
context_builder.find_similar_scenarios()   ← keyword overlap (Jaccard similarity)
    │
    ▼
context_builder.build_generate_bdd_context()
    │  returns: { entities, rules, similar_scenarios, prompt }
    ▼
Extension → Copilot API
    │
    ▼
Copilot streams Gherkin scenarios
```

### /impact-bdd

```
Git diff (auto or provided)
    │
    ▼
diff_analyzer.parse_diff()             ← changed files + methods
    │
    ▼
repo_loader.get_java_source_files()
code_parser.parse_java_files()         ← class/method/algorithm detection
    │
    ▼
repo_loader.get_feature_files()
bdd_parser.parse_all_features()
bdd_parser.parse_all_step_definitions()
bdd_parser.link_scenarios_to_methods() ← annotation pattern matching
    │
    ▼
mapper.map_impact()                    ← keyword heuristics: changed algo → scenario
    │
    ▼
context_builder.build_impact_bdd_context()
    │  returns: { changed_files, scenario_mapping, algorithm_descriptions, prompt }
    ▼
Extension → Copilot API
    │
    ▼
Copilot returns structured JSON:
{
  "impacted": [...],
  "not_impacted": [...]
}
```

---

## Key Design Decisions

### No vector database
Scenario similarity is computed using Jaccard token overlap — a fast, interpretable, zero-dependency approach. Good enough for a POC with hundreds of scenarios.

### Copilot as the only LLM
The backend builds structured context and prompts. All reasoning (which scenarios are impacted, how to write Gherkin) is delegated to Copilot via the VSCode Language Model API.

### javalang with regex fallback
Java parsing uses the `javalang` AST library for accuracy. If it fails (e.g. Java 17+ features), the regex parser extracts methods reliably enough for the POC.

### Config-driven repo paths
`config.yaml` controls where features, step definitions, and source files are looked up. No code changes needed to point at a different repository.
