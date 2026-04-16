# Copilot BDD Agent

A tool that connects GitHub Copilot to your company's Java test files,
so you can generate and analyse BDD test cases just by typing plain English in Copilot Chat.

---

## What does it do?

### Command 1 — Generate BDD Test Cases

You type a plain English description of what you want to test:

```
@bdd /generate-bdd User with slight name variation should still match when SSN is exact
```

The tool reads your existing `.feature` files, understands your team's style,
and asks Copilot to generate new Gherkin scenarios that fit seamlessly.

### Command 2 — Find Impacted Tests After a Code Change

You change some Java code, then type:

```
@bdd /impact-bdd
```

The tool reads your git diff, maps the changed methods to your BDD scenarios,
and asks Copilot to tell you exactly which tests are affected — with reasoning and confidence levels.

---

## How does it work? (Simple version)

```
You type a command in Copilot Chat
        ↓
VSCode Extension wakes up
        ↓
Extension calls a small Python program running on your laptop (the "agent")
        ↓
Agent reads your real .feature files and Java source code
Agent prepares a detailed brief
        ↓
Extension sends that brief to GitHub Copilot
        ↓
Copilot does the thinking and writes the answer
        ↓
Answer appears in your Copilot Chat window
```

No data leaves your machine except to GitHub Copilot (which you already use).
No external AI APIs. No cloud services.

---

## What's in this project?

```
copilot-agent-bdd/
│
├── agent/                 ← The Python program that reads your files
│   ├── orchestrator.py    ← Main entry point (start this first)
│   ├── repo_loader.py     ← Reads feature files and Java source
│   ├── code_parser.py     ← Understands Java class/method structure
│   ├── bdd_parser.py      ← Reads and understands .feature files
│   ├── diff_analyzer.py   ← Reads git diffs
│   ├── mapper.py          ← Links code changes to test scenarios
│   ├── context_builder.py ← Builds the brief for Copilot
│   └── requirements.txt   ← Python packages needed
│
├── extension/             ← The VSCode extension (the chat commands)
│   └── src/
│       ├── extension.ts           ← Registers @bdd in Copilot
│       ├── commands/generateBdd.ts ← Handles /generate-bdd
│       ├── commands/impactBdd.ts   ← Handles /impact-bdd
│       └── utils/agentClient.ts    ← Talks to the agent
│
├── sample_data/           ← Demo files (not needed once you configure your real repo)
│   ├── sample.feature
│   └── sample_java/
│
├── config.yaml            ← THE FILE YOU EDIT to point at your repo
├── steps_to_adapt.md      ← START HERE if you are adapting to your codebase
└── docs/
    ├── SETUP.md           ← Full installation guide
    ├── DEMO.md            ← How to run a demo
    ├── ARCHITECTURE.md    ← How the system is built (technical)
    ├── HOW_IT_WORKS.md    ← How each command works internally
    └── LIMITATIONS.md     ← Known gaps and constraints
```

---

## Quick Start

**Step 1** — Start the agent (leave this terminal open):
```bash
cd agent
pip install -r requirements.txt
python orchestrator.py
```

**Step 2** — Install and load the VSCode extension:
```bash
cd extension
npm install && npm run compile
```
Press **F5** in VSCode to launch a development window with the extension active.

**Step 3** — Try a command in Copilot Chat:
```
@bdd /generate-bdd exact SSN match with name variation should return MATCH
```

---

## First time? Read this first

If you are adapting this to your company's codebase and are not sure where to start:

→ **Read [steps_to_adapt.md](steps_to_adapt.md) first.** It explains everything step by step, assuming no prior knowledge of agents, extensions, or Python.

---

## Requirements

| What | Minimum version |
|---|---|
| Python | 3.11 |
| Node.js | 18 |
| VSCode | 1.85 |
| GitHub Copilot | Active subscription |
| Git | Any recent version |
