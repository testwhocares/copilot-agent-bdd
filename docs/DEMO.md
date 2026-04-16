# Demo Script

This is a step-by-step demo walkthrough for showing the POC to stakeholders.

**Estimated duration:** 10–15 minutes

---

## Prerequisites

- Agent running: `cd agent && python orchestrator.py`
- VSCode extension active (F5 or installed)
- Copilot signed in and active
- Workspace opened to the `copilot-agent-bdd/` repo

---

## Demo Part 1 – Generate BDD Scenarios

### 1.1 Open Copilot Chat

Press `Ctrl+Alt+I` (Windows/Linux) or `Cmd+Option+I` (macOS).

---

### 1.2 Run the first generation command

Type in the chat box:

```
@bdd /generate-bdd User with slight name variation should still match when SSN is an exact match
```

**Expected agent output (within 2 seconds):**

```
Extracted Context
Entities: name, ssn
Rules: fuzzy_name, exact_ssn

Similar existing scenarios:
"Name with slight transposition still matches",
"Exact match on SSN and DOB returns high confidence",
"Fuzzy name variations are handled correctly"
```

**Expected Copilot output (streaming):**

```gherkin
@jaro-winkler @ssn-exact @regression
Scenario: User with slight name variation matches when SSN is exact
  Given a candidate record with:
    | field | value       |
    | name  | Jon Smyth   |
    | dob   | 1985-03-15  |
    | ssn   | 123-45-6789 |
  When I submit the record for matching against the identity store
  Then the match result should be "MATCH"
  And the Jaro-Winkler score for the name field should be above 0.85
  And the confidence score should be above 0.75

@jaro-winkler @ssn-exact @edge-case
Scenario Outline: Name variations with exact SSN produce correct match results
  Given a candidate record with name "<name>", dob "1985-03-15", ssn "123-45-6789"
  When I submit the record for matching
  Then the match result should be "<expected_result>"

  Examples:
    | name         | expected_result |
    | John Smith   | MATCH           |
    | Jon Smith    | MATCH           |
    | John Smyth   | MATCH           |
    | Jhn Smth     | NO_MATCH        |
    | Jane Johnson | NO_MATCH        |
```

**Talking points:**
- "Notice it follows our exact tag format: `@jaro-winkler @ssn-exact`"
- "It generated a Scenario Outline automatically for the data-driven case"
- "Edge cases included without being asked"

---

### 1.3 Try a negative / edge case description

```
@bdd /generate-bdd SSN is null so matching should fall back to name and DOB only
```

**Expected:** Copilot generates scenarios covering null-SSN fallback logic with appropriate confidence degradation.

---

### 1.4 Save the output

Click the **"Save as .feature file"** button that appears after generation.

---

## Demo Part 2 – Impact Analysis

### 2.1 Make a code change

Open `sample_data/sample_java/JaroWinklerMatcher.java`.

Change the threshold constant:

```java
// Before
private static final double DEFAULT_THRESHOLD = 0.85;

// After
private static final double DEFAULT_THRESHOLD = 0.80;
```

Save the file.

---

### 2.2 Run impact analysis

In Copilot Chat:

```
@bdd /impact-bdd
```

**Expected agent output:**

```
Changed Files
- sample_data/sample_java/JaroWinklerMatcher.java [modified]
  (methods: JaroWinklerMatcher)
```

**Expected Copilot JSON response (rendered):**

```
Impact Summary
- Impacted scenarios: 4
- Not impacted: 5

⚠️ Impacted Scenarios

🔴 Name with slight transposition still matches (Identity Matching Service)
> Directly tests Jaro-Winkler threshold behaviour; threshold change from 0.85 → 0.80
> will affect which name variations are accepted as matches.
> Confidence: high

🔴 Fuzzy name variations are handled correctly (Identity Matching Service)
> Scenario Outline tests multiple name variations against Jaro-Winkler threshold.
> Changing threshold may flip "MATCH" / "NO_MATCH" outcomes in Examples table.
> Confidence: high

🟡 Name with extra characters does not match below threshold (Identity Matching Service)
> References Jaro-Winkler threshold in step assertion. Threshold change may affect result.
> Confidence: medium

🟡 Composite score exactly at threshold returns POSSIBLE_MATCH (Identity Matching Service)
> Composite score is partially driven by name score; Jaro-Winkler threshold change
> may shift name contribution.
> Confidence: medium

✅ Not Impacted Scenarios (5)
- Exact match on SSN and DOB: Uses SSN/DOB hard match, not Jaro-Winkler
- Mismatched SSN prevents match: SSN hard gate, unaffected
...
```

**Talking points:**
- "The system correctly identified that SSN/DOB scenarios are NOT impacted – only name-fuzzy scenarios are"
- "Confidence levels tell the team which tests to run first"
- "This gives testers a prioritised list within seconds of a code change"

---

### 2.3 Try a refactoring-only change

Change a comment in `JaroWinklerMatcher.java`. Run `/impact-bdd` again.

**Expected:** Copilot returns all scenarios as `not_impacted` with reason "pure comment change – no behaviour modified".

---

## Demo Part 3 – Configuration

### 3.1 Point to a real repo

In VSCode settings, change `copilotBddAgent.repoRoot` to point at a real Java microservices repo.

Run `/impact-bdd` against an actual git diff from that repo.

---

## Frequently Asked Demo Questions

**Q: What if the repo is remote?**
A: `repo_loader.py` supports `RepoLoader.clone_repo(url, target_dir)` for shallow cloning.

**Q: What if the project uses IntelliJ instead of VSCode?**
A: The agent is IDE-agnostic. An IntelliJ plugin would call the same HTTP endpoints.

**Q: How many scenarios can it handle?**
A: The mapper processes all scenarios; the prompt caps at 30 to stay within Copilot's context window. See [Limitations](LIMITATIONS.md).

**Q: Does it support other languages?**
A: Currently Java only. Extending to Kotlin or Python would require updates to `code_parser.py` only.
