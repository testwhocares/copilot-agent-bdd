# How It Works

## BDD Generation (/generate-bdd)

### Step 1 – Entity and Rule Extraction

When you type:
```
@bdd /generate-bdd User with slight name variation should still match when SSN is exact
```

The agent scans the text with regex patterns to identify:

**Entities detected:**
- `name` → triggered by "name variation"
- `ssn` → triggered by "SSN"

**Rules detected:**
- `fuzzy_name` → triggered by "slight", "variation"
- `exact_ssn` → triggered by "SSN is exact"

This structured extraction is included in the Copilot prompt so Copilot knows exactly what fields and matching logic to write scenarios for.

---

### Step 2 – Finding Similar Scenarios

The agent reads all `.feature` files from the configured repo path and scores each scenario against your description using **Jaccard token similarity**:

```
similarity(A, B) = |tokens(A) ∩ tokens(B)| / |tokens(A) ∪ tokens(B)|
```

The top 5 most similar scenarios are selected as **style references** — Copilot uses them to match your team's exact Gherkin conventions (indentation, tag format, step phrasing).

Example output from this step:
```
Similar scenarios found:
- "Name with slight transposition still matches"        (score: 0.42)
- "Exact match on SSN and DOB returns high confidence" (score: 0.38)
- "Fuzzy name variations are handled correctly"        (score: 0.35)
```

---

### Step 3 – Prompt Construction

The agent assembles a prompt that includes:

1. The user's original description
2. Extracted entities and rules
3. The 5 similar scenarios rendered as Gherkin (style reference)
4. Instructions: follow the style, avoid duplicates, cover edge cases

---

### Step 4 – Copilot Generation

Copilot receives the prompt via `vscode.lm.sendRequest()` and generates well-structured Gherkin that:
- Follows your team's exact tagging and indentation
- Covers the happy path, boundary values, and negative cases
- Uses Scenario Outline for data-driven cases

---

## Impact Analysis (/impact-bdd)

### Step 1 – Diff Parsing

The agent reads the git diff (working tree by default) and extracts:

```
Changed files:
  - src/main/java/service/JaroWinklerMatcher.java [modified]
    Methods: similarity, computeJaro
```

Git hunk headers (`@@ ... @@ methodName`) are used to identify changed methods. A regex fallback scans `+`/`-` lines for method signatures.

---

### Step 2 – Java Source Parsing

For each changed file, the agent parses the full source to detect which **matching algorithms** the class implements. This uses:

1. **javalang AST** – accurate class/method extraction
2. **Regex fallback** – for files the AST parser can't handle

Algorithm detection looks for class names and method calls like:
- `JaroWinkler`, `jaroWinkler` → `jaro_winkler`
- `Levenshtein`, `EditDistance` → `levenshtein`
- `HardMatch`, `exactMatch`, `ssnMatch` → `hard_match`

---

### Step 3 – Scenario → Method Mapping

The agent parses step definitions (Java files with `@Given`/`@When`/`@Then` annotations):

```java
@When("I submit the record for matching against the identity store")
public void iSubmitTheRecordForMatchingAgainstTheIdentityStore() { ... }
```

Each Gherkin step is matched to its Java method using the annotation regex pattern. This builds the mapping:

```
Scenario "Name with transposition" 
  → Step "I submit the record" 
  → Method MatchingSteps.iSubmitTheRecordForMatching
  → MatchingService.match()
```

---

### Step 4 – Impact Mapping

The `mapper.py` module applies two heuristics to identify impacted scenarios:

**Heuristic 1 – Direct method link:**
If a changed method appears in the scenario → method mapping, the scenario is flagged as impacted.

**Heuristic 2 – Algorithm keyword match:**
Each scenario's steps are scanned for keywords related to the changed algorithm:

| Algorithm | Keywords in steps |
|---|---|
| `jaro_winkler` | name, fuzzy, similar, variation, typo, transposition |
| `levenshtein` | edit, distance, spelling, address |
| `hard_match` | SSN, DOB, date of birth, exact, social security |
| `scoring` | score, threshold, match, confidence |

If a scenario's steps contain keywords for a changed algorithm → flagged as candidate.

---

### Step 5 – Copilot Reasoning

The agent's output is a structured context block containing:
- Exact list of changed files and methods
- Algorithm descriptions (human-readable)
- Scenarios with their step → method chains, marked as `[CANDIDATE]` or `[UNLIKELY]`

Copilot then applies reasoning to:
- Confirm or reject each candidate (pure refactoring ≠ impact)
- Add reasoning for each decision
- Assign confidence: `high` / `medium` / `low`
- Return structured JSON

---

## Confidence Levels

| Level | Meaning |
|---|---|
| `high` | Changed method is directly called by scenario steps |
| `medium` | Algorithm logic changed; scenario tests that algorithm |
| `low` | Scenario has indirect keyword overlap; may be over-flagged |
