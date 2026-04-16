# Setup Guide

> **New here?** If you are adapting this to your company's codebase, read
> [steps_to_adapt.md](../steps_to_adapt.md) instead — it covers everything below
> AND the adaptation steps, written for complete beginners.

---

## What You Are Setting Up

You are setting up two things:

1. **The Agent** — a Python program that runs on your laptop and reads your code files.
   Think of it as a helper that prepares information for Copilot.

2. **The VSCode Extension** — adds two commands (`/generate-bdd` and `/impact-bdd`)
   to your Copilot Chat window.

Both need to be running at the same time for the tool to work.

---

## Prerequisites

Before starting, make sure you have the following installed.

### Python 3.11+

```bash
python3 --version
# Should show: Python 3.11.x or higher
```

If not installed → https://python.org/downloads

### Node.js 18+

```bash
node --version
# Should show: v18.x.x or higher
```

If not installed → https://nodejs.org (click the LTS button)

### Git

```bash
git --version
# Should show: git version 2.x.x
```

If not installed → https://git-scm.com/downloads

### VSCode + GitHub Copilot

- VSCode: https://code.visualstudio.com
- GitHub Copilot extension must be installed and you must be signed in
- Test it: press `Ctrl+Alt+I` / `Cmd+Option+I` to open Copilot Chat

---

## Part A — Setting Up the Agent

### A1 — Get the code

```bash
git clone https://github.com/testwhocares/copilot-agent-bdd.git
cd copilot-agent-bdd
```

### A2 — Create a Python virtual environment

A virtual environment is a clean, isolated space for Python packages.
It prevents conflicts with other Python projects on your machine.

**Mac / Linux:**
```bash
cd agent
python3 -m venv .venv
source .venv/bin/activate
```

**Windows:**
```bash
cd agent
python3 -m venv .venv
.venv\Scripts\activate
```

Your terminal prompt will now start with `(.venv)`. This means you are inside the virtual environment. This is correct.

### A3 — Install Python packages

```bash
pip install -r requirements.txt
```

Wait for it to finish. You will see many lines scrolling — this is normal.

### A4 — Verify the installation

```bash
python -c "import flask, yaml; print('All good!')"
# Should print: All good!
```

### A5 — Configure the repo path

Open `config.yaml` (in the root of `copilot-agent-bdd/`, not inside `agent/`).

Find this section:

```yaml
repos:
  primary: ./sample_data
  features_path: src/test/resources/features
  step_defs_path: src/test/java/stepdefs
  java_src_path: src/main/java
```

Change `primary` to the absolute path of your Java project's root folder.

**Example on Mac:**
```yaml
repos:
  primary: /Users/yourname/projects/my-company-repo
  features_path: src/test/resources/features
  step_defs_path: src/test/java/com/mycompany/stepdefs
  java_src_path: src/main/java
```

**Example on Windows:**
```yaml
repos:
  primary: C:\projects\my-company-repo
  features_path: src/test/resources/features
  step_defs_path: src/test/java\com\mycompany\stepdefs
  java_src_path: src\main\java
```

> **Not sure of the paths?** Open your Java repo in a file explorer.
> Find where your `.feature` files live. The part of the path after the repo root
> is your `features_path`.

### A6 — Start the agent

```bash
python orchestrator.py
```

Expected output:
```
INFO - Starting Copilot BDD Agent on localhost:5000
 * Running on http://127.0.0.1:5000
```

**Keep this terminal window open.** The agent must stay running while you use the Copilot commands.

### A7 — Test the agent

Open a new terminal window and run:

```bash
curl http://localhost:5000/health
```

Expected response:
```json
{"service": "copilot-bdd-agent", "status": "ok"}
```

If you see `Connection refused` → go back to A6 and restart the agent.

---

## Part B — Setting Up the VSCode Extension

### B1 — Install Node packages

Open a new terminal. From the root of `copilot-agent-bdd/`:

```bash
cd extension
npm install
```

### B2 — Compile the TypeScript code

```bash
npm run compile
```

You should see no errors. If you see errors, check that Node.js 18+ is installed.

### B3 — Option A: Run in development mode (easiest for first-time use)

1. Open the `extension/` folder in VSCode:
   ```bash
   code .
   ```
2. Press **F5**
3. VSCode opens a second window called **Extension Development Host**
4. Use the Copilot Chat in that second window

This mode means the extension only works while you have that second window open.
For permanent installation, use Option B.

### B3 — Option B: Install permanently

```bash
npm install -g @vscode/vsce
vsce package --no-dependencies
code --install-extension copilot-bdd-agent-0.1.0.vsix
```

Then reload VSCode: press `Ctrl+Shift+P` → type `Developer: Reload Window` → Enter.

---

## Part C — Configure VSCode Settings

Open VSCode Settings:
- Press `Ctrl+,` (Windows/Linux) or `Cmd+,` (Mac)
- Search for `copilotBddAgent`

You will see two settings:

| Setting | What to put here |
|---|---|
| `copilotBddAgent.agentUrl` | Leave as `http://localhost:5000` unless you changed the port |
| `copilotBddAgent.repoRoot` | Paste the absolute path to your Java repo root (same as `primary` in config.yaml) |

---

## Part D — Verify the Full Setup

### D1 — Make sure the agent is running

The terminal from Step A6 should still show the Flask server running.
If not, restart it.

### D2 — Open Copilot Chat

In VSCode, press `Ctrl+Alt+I` (Windows/Linux) or `Cmd+Option+I` (Mac).

### D3 — Type a test command

```
@bdd /generate-bdd test that an exact SSN match returns a high confidence result
```

**What you should see:**
- A "Contacting local BDD agent…" message
- Detected entities (like `ssn`)
- Names of similar scenarios from your feature files (if configured)
- Copilot generating Gherkin scenarios

**What a problem looks like:**
- "Could not reach the local agent service" → agent is not running (go to A6)
- "@bdd not recognised" → extension not installed (go to B3)
- "similar_scenarios is empty" → config.yaml paths are wrong (go to A5)

---

## Troubleshooting Quick Reference

| Problem | Fix |
|---|---|
| `python3: command not found` | Install Python from python.org |
| `No module named flask` | Run `pip install -r requirements.txt` inside the `agent/` folder with `.venv` active |
| `Port 5000 already in use` | Change `agent.port` in config.yaml to `5001`, and update the VSCode setting to match |
| `@bdd not showing in chat` | Reload VSCode window (`Ctrl+Shift+P` → Reload Window) |
| `similar_scenarios always empty` | Check `primary` path in config.yaml is correct and absolute |
| Copilot not responding | Sign out and back in to GitHub in VSCode |
