# Setup Guide

## Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.11+ | `python3 --version` |
| Node.js | 18+ | `node --version` |
| npm | 9+ | `npm --version` |
| VSCode | 1.85+ | |
| GitHub Copilot | Active subscription | Must be signed in |
| Git | Any recent | For diff analysis |

---

## Step 1 – Clone the Repository

```bash
git clone https://github.com/testwhocares/copilot-agent-bdd.git
cd copilot-agent-bdd
```

---

## Step 2 – Set Up the Python Agent

### Create a virtual environment (recommended)

```bash
cd agent
python3 -m venv .venv
source .venv/bin/activate        # macOS/Linux
.venv\Scripts\activate           # Windows
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Verify installation

```bash
python -c "import flask, yaml, javalang; print('All dependencies OK')"
```

### Start the agent

```bash
python orchestrator.py
```

Expected output:
```
2024-xx-xx [INFO] Starting Copilot BDD Agent on localhost:5000
 * Running on http://127.0.0.1:5000
```

### Test the agent

```bash
curl http://localhost:5000/health
# {"service": "copilot-bdd-agent", "status": "ok"}
```

---

## Step 3 – Set Up the VSCode Extension

### Install Node dependencies

```bash
cd extension
npm install
```

### Compile TypeScript

```bash
npm run compile
```

### Run in development mode

1. Open the `extension/` folder in VSCode
2. Press **F5** → select **VS Code Extension Development**
3. A new Extension Development Host window opens
4. Ensure GitHub Copilot is active in this window

### Package and install (optional)

```bash
npm install -g @vscode/vsce
vsce package --no-dependencies
code --install-extension copilot-bdd-agent-0.1.0.vsix
```

---

## Step 4 – Configure

Open VSCode Settings (`Ctrl+,` / `Cmd+,`) and search for `copilotBddAgent`.

| Setting | Default | Description |
|---|---|---|
| `copilotBddAgent.agentUrl` | `http://localhost:5000` | URL of the local agent service |
| `copilotBddAgent.repoRoot` | *(workspace root)* | Path to Java repo containing feature files |

### Point to your own repo

Set `copilotBddAgent.repoRoot` to the root of your Java microservices project.

The agent will look for feature files at:
```
<repoRoot>/src/test/resources/features/**/*.feature
```

And step definitions at:
```
<repoRoot>/src/test/java/**/*Steps.java
```

These paths are configurable in `config.yaml`.

---

## Step 5 – Verify Everything Works

1. Open Copilot Chat (`Ctrl+Alt+I` / `Cmd+Alt+I`)
2. Type: `@bdd /generate-bdd test that exact SSN match returns a high confidence result`
3. You should see the agent respond with extracted context and Copilot generate Gherkin scenarios

If you see a warning "BDD Agent is not running", check that `python orchestrator.py` is running.

---

## Troubleshooting

### Agent won't start

```bash
# Check if port 5000 is in use
lsof -i :5000          # macOS/Linux
netstat -ano | findstr 5000  # Windows

# Use a different port
# Edit config.yaml: agent.port: 5001
# Edit VSCode setting: copilotBddAgent.agentUrl: http://localhost:5001
```

### `javalang` installation fails

```bash
# Install from source
pip install javalang --no-binary javalang

# Or skip it – the parser falls back to regex automatically
```

### Extension not showing `@bdd` in chat

- Ensure the extension is active (check Extensions panel)
- Reload VSCode window (`Ctrl+Shift+P` → "Developer: Reload Window")
- Check the Output panel → "Copilot BDD Agent" for errors

### Copilot not responding

- Verify your Copilot subscription is active at github.com/settings/copilot
- Ensure you are signed in to GitHub in VSCode (`Ctrl+Shift+P` → "GitHub: Sign In")
