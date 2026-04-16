# Limitations

This document describes known gaps and constraints. Being transparent about these is important for setting the right expectations during demos and evaluations.

---

## Current Limitations

### 1. Context Window Cap (30 scenarios)

**What:** The `/impact-bdd` prompt caps at 30 scenarios to stay within Copilot's context window.

**Impact:** Large feature suites (100+ scenarios) will have some scenarios silently dropped from analysis.

**Workaround:** Pre-filter scenarios by feature file tag using `config.yaml` before building context. Full-scale solution would chunk scenarios and merge results.

---

### 2. Heuristic-Based Impact Detection

**What:** The mapper uses keyword overlap (not semantic understanding) to link scenarios to algorithms.

**Impact:** May produce false positives (scenarios flagged as impacted when they aren't) or miss scenarios with unusual step phrasing.

**Workaround:** Copilot's reasoning layer filters obvious false positives. Confidence levels indicate certainty.

---

### 3. Java Step-Def Parsing Only

**What:** Step definition parsing supports Java only. If step defs are written in Kotlin, Groovy, or Ruby, they will not be linked to scenarios.

**Impact:** The `step → method` chain won't be populated; impact is detected via algorithm keywords only (still partially effective).

---

### 4. javalang and Java 17+ Syntax

**What:** The `javalang` library has incomplete support for sealed classes, records, and pattern matching (Java 16+).

**Impact:** Files using these features fall back to regex parsing, which may miss some method signatures.

**Workaround:** Regex fallback still detects ~90% of method names and all algorithm keywords.

---

### 5. Git Diff Auto-Detection Requires Local Repo

**What:** The working-tree diff (`git diff HEAD`) is only available when the agent is running with access to the local git repository.

**Impact:** Remote or CI scenarios require the extension to pass the diff as a string in the request body.

**Workaround:** The extension supports pasting a diff directly into the chat message. The CI pipeline can call the agent HTTP endpoint with the diff from `git diff origin/main`.

---

### 6. No Authentication on Agent Endpoint

**What:** The Flask agent runs without authentication on localhost:5000.

**Impact:** Any process on the same machine can call the agent.

**Workaround:** Acceptable for a local POC. Production deployment would add an API key or restrict to loopback only.

---

### 7. Single Repo at a Time

**What:** `config.yaml` supports one primary repo path. Multi-repo microservices architectures require running multiple agent instances or extending the config.

**Impact:** Cross-repo scenario impact (e.g., shared library change affecting downstream service BDD) is not detected.

---

### 8. No Persistent Learning

**What:** The agent does not learn from corrections or accepted/rejected scenarios over time.

**Impact:** The same false positives may appear repeatedly.

**Workaround:** Copilot's reasoning is stateless but accurate for the structured context provided.

---

### 9. Scenario Outline Impact Granularity

**What:** Impact is detected at the scenario level, not the Examples row level.

**Impact:** If only some data rows in a Scenario Outline are impacted (e.g., only boundary values), the entire outline is flagged.

---

### 10. No IntelliJ Plugin (Yet)

**What:** Only a VSCode extension is included in this POC.

**Impact:** Teams using IntelliJ IDEA must call the agent HTTP API manually or via a script.

**Path to fix:** The agent API is IDE-agnostic. An IntelliJ plugin would need to implement the same HTTP calls using the IntelliJ AI / LLM integration API.

---

## Out of Scope for POC

- Automatic test execution after generation
- PR integration (comment impacted scenarios on a pull request)
- Support for non-Cucumber BDD frameworks (JBehave, Spock)
- Gherkin scenario deduplication across feature files
- Multi-language microservice support (non-Java services)
