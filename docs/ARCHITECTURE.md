# Architecture

> This document explains how the system is built.
> You do not need to understand this to use the tool.
> Read it if you want to know what each piece does and why.

---

## The Big Picture

There are three pieces that work together:

```
┌─────────────────────────────────────┐
│  YOU                                │
│  Type a command in Copilot Chat     │
│  @bdd /generate-bdd ...             │
└──────────────────┬──────────────────┘
                   │
                   ▼
┌─────────────────────────────────────┐
│  VSCODE EXTENSION  (TypeScript)     │
│                                     │
│  Receives your command              │
│  Calls the local agent              │
│  Gets back a prepared brief         │
│  Sends that brief to Copilot        │
│  Shows you the result               │
└──────────┬──────────────────────────┘
           │  HTTP call to localhost:5000
           ▼
┌─────────────────────────────────────┐
│  LOCAL AGENT  (Python / Flask)      │
│                                     │
│  Reads your .feature files          │
│  Reads your Java source files       │
│  Reads the git diff                 │
│  Finds similar scenarios            │
│  Maps code changes to scenarios     │
│  Builds a structured brief          │
└──────────┬──────────────────────────┘
           │
           ▼
┌─────────────────────────────────────┐
│  GITHUB COPILOT  (GPT-4o)           │
│                                     │
│  Receives the structured brief      │
│  Does all the reasoning             │
│  Writes Gherkin / impact JSON       │
└─────────────────────────────────────┘
```

**Key point:** The agent never calls an AI itself. It only reads files and prepares information. All intelligence comes from Copilot.

---

## The Agent — File by File

### orchestrator.py
The front door of the agent. It is a web server (Flask) that listens for requests from the extension.

It has three endpoints:
- `GET /health` — is the agent running?
- `POST /generate-bdd` — handle the generate command
- `POST /impact-bdd` — handle the impact command

When a request arrives, orchestrator calls the other modules in the right order and assembles the final response.

---

### repo_loader.py
Knows how to find and read files in your repository.

You tell it where your repo is (via config.yaml). It then knows where to look for:
- `.feature` files (your BDD scenarios)
- Java step definition files (the code that runs each Gherkin step)
- Java source files (your service and algorithm code)

It also supports cloning a remote git repo if the repo is not on your local machine.

---

### bdd_parser.py
Reads `.feature` files and understands their structure.

When it reads this:
```gherkin
@smoke
Scenario: Exact match on SSN returns high confidence
  Given a candidate record with SSN "123-45-6789"
  When I submit for matching
  Then the result should be "MATCH"
```

It creates structured objects:
- Feature name
- Scenario names and tags
- Each step's keyword (Given/When/Then) and text

It also reads Java step definition files and finds annotations like:
```java
@When("I submit for matching")
public void submitForMatching() { ... }
```

This lets it build a map from `step text → Java method name`.

---

### code_parser.py
Reads Java source files and extracts:
- Class names
- Method names
- Which matching algorithm each class/method uses

It detects algorithms by looking for class names and method calls in the code:

| If it finds... | It knows it is... |
|---|---|
| `JaroWinkler`, `jaroWinkler` | Jaro-Winkler fuzzy matching |
| `Levenshtein`, `EditDistance` | Levenshtein distance matching |
| `HardMatch`, `exactMatch`, `ssnMatch` | Exact / hard matching |
| `computeScore`, `threshold` | Composite scoring logic |

It uses the `javalang` library for proper parsing. If that fails (e.g. on newer Java syntax), it falls back to regex.

---

### diff_analyzer.py
Reads the output of `git diff` and figures out which Java files and methods changed.

Git diffs look like this:
```
diff --git a/src/main/java/JaroWinklerMatcher.java b/...
@@ -45,7 +45,7 @@ public double similarity(String s1, String s2) {
-        private static final double DEFAULT_THRESHOLD = 0.85;
+        private static final double DEFAULT_THRESHOLD = 0.80;
```

The parser extracts:
- File: `JaroWinklerMatcher.java`
- Change type: `modified`
- Method context: `similarity`

---

### mapper.py
Links the changed code (from diff_analyzer) to BDD scenarios (from bdd_parser).

It uses two approaches:

**Approach 1 — Direct method link:**
If a changed method is directly called by a step definition, those scenarios are flagged as impacted.

**Approach 2 — Algorithm keyword match:**
Looks at the text of each scenario's steps and checks for words that indicate which algorithm they test:

| If a step mentions... | It is linked to... |
|---|---|
| "name", "fuzzy", "variation", "typo" | Jaro-Winkler |
| "address", "edit distance", "spelling" | Levenshtein |
| "SSN", "DOB", "exact", "date of birth" | Hard match |
| "score", "threshold", "confidence" | Scoring logic |

---

### context_builder.py
The final step before calling Copilot.

For `/generate-bdd`:
1. Scans the description for entity types (name, SSN, DOB, etc.) and matching rules
2. Picks the 5 most similar existing scenarios (using word overlap scoring)
3. Assembles a prompt that tells Copilot: "Here is what the user wants, here are the relevant entities and rules, here are 5 examples of our team's style — now generate scenarios"

For `/impact-bdd`:
1. Takes the impact mapping from mapper.py
2. Adds human-readable descriptions of each matching algorithm
3. Marks each scenario as `[CANDIDATE]` (likely impacted) or `[UNLIKELY]`
4. Assembles a prompt that tells Copilot: "Here are the changes, here is what each algorithm does, here are the scenarios — now determine which are impacted and explain why"

---

## The Extension — File by File

### extension.ts
The entry point. When VSCode loads the extension, this file:
- Registers the `@bdd` chat participant (so `@bdd` appears in Copilot Chat)
- Registers the `/generate-bdd` and `/impact-bdd` commands
- Registers a "Save as .feature file" button command
- Checks that the agent is running and shows a warning if not

### commands/generateBdd.ts
Handles everything that happens when you type `/generate-bdd`.
1. Takes your description text
2. Calls the agent's `/generate-bdd` endpoint
3. Shows you the extracted entities/rules and similar scenarios
4. Sends the prompt to Copilot via the VSCode Language Model API
5. Streams Copilot's response to the chat window

### commands/impactBdd.ts
Handles everything when you type `/impact-bdd`.
1. Calls the agent's `/impact-bdd` endpoint (which reads the git diff)
2. Shows the list of changed files
3. Sends the prompt to Copilot
4. Parses the JSON response from Copilot
5. Renders it as a formatted list with confidence icons (🔴 high, 🟡 medium, 🟢 low)

### utils/agentClient.ts
A simple HTTP client that handles communication between the extension and the agent.
Reads the `copilotBddAgent.agentUrl` setting so you can change the port without editing code.

---

## How Data Flows Through the System

### For /generate-bdd

```
User types: "User with name variation should match"
                    │
                    ▼
extension calls: POST /generate-bdd {"description": "..."}
                    │
                    ▼
repo_loader   reads all .feature files from your repo
bdd_parser    parses them into scenario objects
                    │
                    ▼
context_builder scans description → finds: entities=[name], rules=[fuzzy_name]
context_builder scores each scenario by word overlap → picks top 5
context_builder builds prompt with: description + entities + style examples
                    │
                    ▼
agent returns: { prompt, similar_scenarios, entities, rules }
                    │
                    ▼
extension calls Copilot: model.sendRequest(prompt)
                    │
                    ▼
Copilot streams Gherkin scenarios → shown in chat
```

### For /impact-bdd

```
User types: /impact-bdd
                    │
                    ▼
extension calls: POST /impact-bdd {}
                    │
                    ▼
diff_analyzer reads: git diff HEAD  → finds changed files and methods
repo_loader   reads all Java source files
code_parser   parses them → finds which algorithms each class uses
                    │
                    ▼
repo_loader   reads all .feature files
bdd_parser    parses scenarios and step definitions
bdd_parser    links steps to Java methods via @Given/@When/@Then annotations
                    │
                    ▼
mapper        cross-references: changed methods ↔ algorithm keywords in steps
mapper        flags candidate impacted scenarios
                    │
                    ▼
context_builder builds prompt with:
  - changed files list
  - algorithm descriptions
  - scenario → step → method chain (annotated as CANDIDATE or UNLIKELY)
                    │
                    ▼
agent returns: { prompt, changed_files, scenario_mapping }
                    │
                    ▼
extension calls Copilot: model.sendRequest(prompt)
                    │
                    ▼
Copilot returns JSON: { impacted: [...], not_impacted: [...] }
                    │
                    ▼
extension parses and renders with confidence icons in chat
```
