# Copilot BDD Agent POC

A local GitHub Copilot extension + Python agent system that supercharges BDD testing for Java Vert.x identity-matching microservices.

## Overview

This POC demonstrates two powerful capabilities delivered through GitHub Copilot Chat commands:

| Command | What it does |
|---|---|
| `/generate-bdd` | Reads your existing `.feature` files, understands your style, and generates new Gherkin scenarios from a plain-text description |
| `/impact-bdd` | Analyses your current git diff, maps changed Java methods to BDD scenarios, and uses Copilot to determine which tests are impacted |

No external LLM APIs. No vector databases. Everything runs locally.

---

## Features

- **Style-aware generation** – reads up to 5 similar existing scenarios as style references before generating new ones
- **Entity & rule extraction** – automatically detects entities (name, DOB, SSN) and matching rules (fuzzy, exact, threshold) from plain text
- **Algorithm-aware impact analysis** – understands Jaro-Winkler, Levenshtein, and HardMatch algorithms and maps them to scenarios
- **Scenario → Method mapping** – links Cucumber step definitions to Java methods via annotation pattern matching
- **Copilot does the reasoning** – the backend prepares structured context; Copilot performs all intelligent analysis
- **Save to file** – generated `.feature` content can be saved directly from the chat UI

---

## Quick Start

### 1. Start the agent service

```bash
cd agent
pip install -r requirements.txt
python orchestrator.py
```

The agent starts on `http://localhost:5000`.

### 2. Install the VSCode extension

```bash
cd extension
npm install
npm run compile
```

Press **F5** in VSCode to launch the Extension Development Host, or package it:

```bash
npm install -g @vscode/vsce
vsce package
code --install-extension copilot-bdd-agent-0.1.0.vsix
```

### 3. Configure repo path (optional)

In VSCode settings (`Ctrl+,`), search for `copilotBddAgent.repoRoot` and set it to your Java repo path.

The default uses the `sample_data/` directory in this project.

---

## Commands

### `/generate-bdd <description>`

Type a plain-English description of what you want to test.

```
@bdd /generate-bdd User with slight name variation should still match when SSN is exact
```

The agent will:
1. Extract entities (name, SSN) and rules (fuzzy match, exact match)
2. Find the 5 most similar existing scenarios
3. Build a prompt for Copilot with all context
4. Stream generated Gherkin scenarios directly in chat

---

### `/impact-bdd`

Run with no arguments. The agent reads the current git diff automatically.

```
@bdd /impact-bdd
```

Or paste a diff directly:

```
@bdd /impact-bdd
diff --git a/src/main/java/service/JaroWinklerMatcher.java ...
```

Copilot will return a structured JSON response identifying:
- Impacted scenarios with confidence level and reasoning
- Non-impacted scenarios with explanation

---

## Project Structure

```
copilot-agent-poc/
├── extension/              VSCode extension (TypeScript)
│   └── src/
│       ├── extension.ts    Entry point + participant registration
│       ├── commands/       Command handlers
│       └── utils/          Agent HTTP client
├── agent/                  Local Python service
│   ├── orchestrator.py     Flask API entry point
│   ├── repo_loader.py      File system access
│   ├── code_parser.py      Java AST parsing
│   ├── bdd_parser.py       Feature file + step-def parsing
│   ├── diff_analyzer.py    Git diff parsing
│   ├── mapper.py           Code → scenario impact mapping
│   └── context_builder.py  Prompt construction
├── sample_data/            Demo Java + feature files
├── docs/                   Architecture, setup, demo guides
└── config.yaml             Configuration
```

---

## Documentation

- [Setup Guide](docs/SETUP.md)
- [Architecture](docs/ARCHITECTURE.md)
- [How It Works](docs/HOW_IT_WORKS.md)
- [Demo Script](docs/DEMO.md)
- [Limitations](docs/LIMITATIONS.md)

---

## Requirements

- Python 3.11+
- Node.js 18+
- VSCode 1.85+
- GitHub Copilot subscription (active)
- Git (for diff analysis)
