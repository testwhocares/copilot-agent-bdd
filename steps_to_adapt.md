# Steps to Adapt This Tool to Your Company's Codebase

> **Who this is for:** Someone who has never worked with Python agents, VSCode extensions, or GitHub Copilot APIs before.
> You do not need to understand how the code works internally. Just follow the steps in order.

---

## First — What Is This Tool, in Plain English?

Imagine you have two assistants:

**Assistant 1 (the Agent)** — a small program that runs on your laptop in the background.
It knows how to read your company's Java code and BDD test files (`.feature` files).
When you ask it a question, it reads those files and prepares a detailed brief.

**Assistant 2 (GitHub Copilot)** — the AI chat you already use in VSCode.
It receives that detailed brief from Assistant 1 and does the actual thinking:
generating test scenarios or deciding which tests are impacted by a code change.

You never talk to Assistant 1 directly. You just type commands in the Copilot chat window like you normally would, and everything happens automatically behind the scenes.

---

## What Are "Agents" and "Skills"?

**Agent** = a small server program (written in Python) that runs on your machine.
Think of it like a helper app running in the background — similar to how Spotify runs in the background while you use other apps. It waits for requests, does some work (reads files, parses code), and sends back a result.

**Skill / Command** = a special command you type in Copilot Chat.
In this tool, those commands are `/generate-bdd` and `/impact-bdd`.
When you type one of these, the VSCode extension calls the agent, gets the prepared context, and passes it to Copilot.

You do not need to know Python or TypeScript to use this. You just need to:
1. Start the agent (one terminal command)
2. Install the extension (one-time setup)
3. Type commands in Copilot Chat

---

## Before You Start — What You Need on Your Laptop

Check each of these before proceeding. If something is missing, install it first.

### Check 1 — Python 3.11 or newer

Open a terminal (on Mac: press `Cmd+Space`, type `Terminal`, press Enter).
Type this and press Enter:

```
python3 --version
```

You should see something like `Python 3.11.x` or `Python 3.12.x`.

If you see `command not found` or a version lower than 3.11:
→ Download Python from https://python.org/downloads and install it.

---

### Check 2 — Node.js 18 or newer

In the same terminal, type:

```
node --version
```

You should see something like `v18.x.x` or `v20.x.x`.

If you see `command not found` or a lower version:
→ Download Node.js from https://nodejs.org (click the "LTS" button) and install it.

---

### Check 3 — Git

In the terminal, type:

```
git --version
```

You should see `git version 2.x.x`.

If not: → Download Git from https://git-scm.com/downloads and install it.

---

### Check 4 — VSCode with GitHub Copilot

- Open VSCode. If you don't have it: https://code.visualstudio.com
- Make sure the GitHub Copilot extension is installed and you are signed in.
- You should be able to open Copilot Chat with `Ctrl+Alt+I` (Windows) or `Cmd+Option+I` (Mac).

---

## Part 1 — Download This Tool

### Step 1.1 — Clone the repository

Open your terminal. Navigate to where you want to put this project.

For example, to put it in your Desktop:

```bash
cd ~/Desktop
```

Now download the project:

```bash
git clone https://github.com/testwhocares/copilot-agent-bdd.git
```

This creates a folder called `copilot-agent-bdd` on your Desktop.

Enter the folder:

```bash
cd copilot-agent-bdd
```

---

## Part 2 — Set Up the Agent (Python Program)

### Step 2.1 — Go into the agent folder

```bash
cd agent
```

### Step 2.2 — Create a virtual environment

A virtual environment is an isolated box for Python packages.
It keeps this project's dependencies separate from everything else on your machine.

On Mac/Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows:
```bash
python3 -m venv .venv
.venv\Scripts\activate
```

After running this, your terminal prompt will show `(.venv)` at the beginning.
That means the virtual environment is active. Keep it active for the next steps.

### Step 2.3 — Install dependencies

```bash
pip install -r requirements.txt
```

This downloads the Python packages the agent needs (Flask, PyYAML, etc.).
It may take a minute. You will see a lot of lines scrolling by — that is normal.

### Step 2.4 — Test that it installed correctly

```bash
python -c "import flask, yaml; print('Setup OK')"
```

You should see `Setup OK`. If you see an error, re-run Step 2.3.

### Step 2.5 — Start the agent

```bash
python orchestrator.py
```

You should see:

```
INFO - Starting Copilot BDD Agent on localhost:5000
 * Running on http://127.0.0.1:5000
```

**Leave this terminal window open.** The agent needs to keep running.
Open a new terminal window for all further steps.

### Step 2.6 — Verify the agent is running

In a new terminal window, type:

```bash
curl http://localhost:5000/health
```

You should see:

```json
{"service": "copilot-bdd-agent", "status": "ok"}
```

If you see `Connection refused`, go back and check Step 2.5.

---

## Part 3 — Point the Agent at Your Company's Repo

This is the most important step for adapting the tool to your real codebase.

### Step 3.1 — Find your feature files

On your laptop, navigate to your company's Java microservices repository.
Find the folder that contains `.feature` files (Cucumber BDD test files).

It is usually somewhere like:
```
my-company-repo/
  src/
    test/
      resources/
        features/          ← this folder
          login.feature
          matching.feature
          ...
```

Note down the **full path** to that `features` folder. For example:
```
/Users/yourname/projects/my-company-repo/src/test/resources/features
```

Also note the **root of your repo** (one or two levels above):
```
/Users/yourname/projects/my-company-repo
```

### Step 3.2 — Edit config.yaml

Go back to the `copilot-agent-bdd` folder.
Open the file called `config.yaml` in any text editor.

Find this section near the top:

```yaml
repos:
  primary: ./sample_data
  features_path: src/test/resources/features
  step_defs_path: src/test/java/stepdefs
  java_src_path: src/main/java
```

Change `primary` to the root of your company's repo.
Change the other paths to match your project's folder structure.

**Example — before:**
```yaml
repos:
  primary: ./sample_data
  features_path: src/test/resources/features
```

**Example — after (with your real repo):**
```yaml
repos:
  primary: /Users/yourname/projects/my-company-repo
  features_path: src/test/resources/features
  step_defs_path: src/test/java/com/mycompany/stepdefs
  java_src_path: src/main/java
```

> **How to find the correct `features_path`:**
> The `features_path` is the path *relative to* your repo root.
> If your repo root is `/Users/yourname/projects/my-company-repo`
> and your features are at `/Users/yourname/projects/my-company-repo/src/test/resources/features`
> then `features_path` is `src/test/resources/features`.

Save the file.

### Step 3.3 — Restart the agent

Go to the terminal where the agent is running.
Press `Ctrl+C` to stop it.
Start it again:

```bash
python orchestrator.py
```

Now the agent will read from your real repo.

### Step 3.4 — Test that it can see your feature files

In a new terminal, run:

```bash
curl -s -X POST http://localhost:5000/generate-bdd \
  -H "Content-Type: application/json" \
  -d '{"description": "test"}' | python3 -m json.tool | head -30
```

You should see a JSON response. Look for a `similar_scenarios` field.
If it contains scenario names from your real `.feature` files, the connection is working.

If `similar_scenarios` is empty, double-check the paths in `config.yaml`.

---

## Part 4 — Install the VSCode Extension

### Step 4.1 — Install the extension build tool

Open a new terminal. Type:

```bash
npm install -g @vscode/vsce
```

This installs the tool needed to package VSCode extensions.

### Step 4.2 — Go into the extension folder

From the `copilot-agent-bdd` root:

```bash
cd extension
npm install
npm run compile
```

You will see TypeScript compilation output. If it ends without errors, proceed.

### Step 4.3 — Package the extension

```bash
vsce package --no-dependencies
```

This creates a file like `copilot-bdd-agent-0.1.0.vsix` in the `extension/` folder.

### Step 4.4 — Install the extension in VSCode

```bash
code --install-extension copilot-bdd-agent-0.1.0.vsix
```

Alternatively, in VSCode:
1. Press `Ctrl+Shift+P` (or `Cmd+Shift+P` on Mac)
2. Type `Install from VSIX`
3. Select the `.vsix` file you just created

### Step 4.5 — Reload VSCode

Press `Ctrl+Shift+P` → type `Developer: Reload Window` → press Enter.

---

## Part 5 — Verify Everything Works End-to-End

### Step 5.1 — Make sure the agent is still running

In your agent terminal, you should still see the Flask server running.
If not, go back to Part 2, Step 2.5 and restart it.

### Step 5.2 — Open Copilot Chat in VSCode

Press `Ctrl+Alt+I` (Windows/Linux) or `Cmd+Option+I` (Mac).

### Step 5.3 — Try your first command

In the Copilot Chat input box, type:

```
@bdd /generate-bdd User with slight name variation should still match
```

**What you should see:**
1. A progress message: "Contacting local BDD agent…"
2. A section showing detected entities (like `name`) and rules (like `fuzzy_name`)
3. Names of similar existing scenarios from your real feature files
4. Copilot generating new Gherkin scenarios

If you see an error message saying "Could not reach the local agent service", check that the agent terminal is still running.

### Step 5.4 — Try the impact analysis command

Make a small change to any Java file in your repo (change a comment, tweak a value).
Then in Copilot Chat:

```
@bdd /impact-bdd
```

**What you should see:**
1. A list of changed files detected from git
2. Copilot's analysis of which BDD scenarios are impacted

---

## Part 6 — Adapting the Tool Further Using Copilot

Once the basic setup is working, you can ask Copilot to make any adaptations you need.
The code is simple Python — Copilot can modify it reliably.

Open the `copilot-agent-bdd` folder in VSCode, then open Copilot Chat and ask things like:

---

**If your step definitions are in Groovy, not Java:**
```
In agent/bdd_parser.py, the function parse_step_definitions currently only reads .java files. 
Update it to also read .groovy files. The @Given/@When/@Then annotation syntax is the same.
```

---

**If your feature files use different folder paths:**
```
My company's feature files are in src/cucumber/features/ not src/test/resources/features/.
Update config.yaml and agent/repo_loader.py to support this path.
```

---

**If your matching service uses different class names:**
```
In agent/code_parser.py, the MATCHING_KEYWORDS dictionary lists class names like 
JaroWinklerMatcher and LevenshteinMatcher. My company uses FuzzyNameService and 
EditDistanceService instead. Update the dictionary to include these class names.
```

---

**If you want the agent to run on a different port:**
```
Change the agent port from 5000 to 8080 in config.yaml and 
update the default in the VSCode extension settings.
```

---

**If your repo is on a network share or company server (not your local machine):**
```
In agent/repo_loader.py, add support for reading files over a UNC path like 
\\server\share\myrepo. The path format on Windows is \\\\server\\share\\myrepo.
```

---

**If you want to run the agent as a background service (so you don't need to keep a terminal open):**
```
Write a shell script start_agent.sh and a Windows batch file start_agent.bat 
that activates the virtual environment and starts orchestrator.py in the background, 
logging to agent.log.
```

---

## Common Problems and Fixes

### "command not found: python3"
→ Python is not installed. See Check 1 at the top of this document.

### "No module named flask"
→ Your virtual environment is not active. Run `source .venv/bin/activate` (Mac/Linux) or `.venv\Scripts\activate` (Windows) in the `agent/` folder, then re-run `pip install -r requirements.txt`.

### "Port 5000 already in use"
→ Something else is using port 5000. Either stop that other application, or change the port in `config.yaml` (under `agent.port`) and update the VSCode setting `copilotBddAgent.agentUrl` to match.

### "@bdd not showing in Copilot Chat"
→ The extension is not installed or not active. Go to the Extensions panel in VSCode (`Ctrl+Shift+X`), search for "Copilot BDD Agent", and check it is enabled.

### "similar_scenarios is always empty"
→ The agent cannot find your feature files. Re-check the paths in `config.yaml`. Make sure `primary` is an absolute path (starts with `/` on Mac/Linux or `C:\` on Windows).

### "Agent responds but Copilot does not generate anything"
→ Copilot may not be signed in or your subscription may have lapsed. Press `Ctrl+Shift+P` → "GitHub Copilot: Sign In".

### "The generated scenarios don't match our Gherkin style"
→ This means the agent found no similar existing scenarios to use as style examples. Check that your `.feature` files are in the path configured in `config.yaml`. Once the agent finds real scenarios, Copilot will automatically mirror their style.

---

## Summary — Your Daily Workflow Once Set Up

```
1. Open a terminal
2. cd ~/Desktop/copilot-agent-bdd/agent
3. source .venv/bin/activate      (Mac/Linux)
4. python orchestrator.py          ← leave this running

5. Open VSCode with your Java repo
6. Open Copilot Chat (Cmd+Option+I)

7. To generate new BDD tests:
   @bdd /generate-bdd <describe what you want to test in plain English>

8. To check impact of code changes:
   @bdd /impact-bdd
```

That is all you need to do every day.
