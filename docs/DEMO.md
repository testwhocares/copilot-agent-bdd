# Demo Script

> A step-by-step walkthrough for demonstrating this tool to your team or stakeholders.
> Estimated time: 10–15 minutes.
> Assumes the agent is already running and the extension is installed.

---

## Before the Demo — Checklist

Run through this list before you start presenting:

- [ ] Agent is running (`python orchestrator.py` terminal is open and shows no errors)
- [ ] VSCode extension is installed and active
- [ ] `config.yaml` points to a repo with real `.feature` files (or `./sample_data` for a standalone demo)
- [ ] GitHub Copilot is active in VSCode (you can open Copilot Chat)
- [ ] You have an uncommitted code change ready for the impact demo (see Part 2 below)

---

## Part 1 — Generate BDD Scenarios

### What to say

> "Our QA team writes these Gherkin scenarios manually today. Let me show you how this tool generates them from plain English — and how it automatically follows our team's style."

---

### Step 1.1 — Open Copilot Chat

Press `Ctrl+Alt+I` (Windows/Linux) or `Cmd+Option+I` (Mac).

The Copilot Chat panel opens on the right.

---

### Step 1.2 — Type the first command

In the chat input, type exactly:

```
@bdd /generate-bdd User with slight name variation should still match when SSN is an exact match
```

Press Enter.

---

### What will happen (walk through this with the audience)

**Within 1–2 seconds, the agent responds:**

```
Extracted Context
Entities: name, ssn
Rules: fuzzy_name, exact_ssn

Similar existing scenarios:
"Name with slight transposition still matches",
"Exact match on SSN and DOB returns high confidence",
"Fuzzy name variations are handled correctly"
```

**Say:** *"Notice the agent already read our actual feature files and found the most relevant existing scenarios. Those will be used as style reference for Copilot."*

---

**Within a few more seconds, Copilot streams the output:**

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

@jaro-winkler @ssn-exact @edge-case
Scenario Outline: Name variations with exact SSN produce correct results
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

**Say:** *"Look at the tags — it used `@jaro-winkler`, `@ssn-exact`, `@regression` — the same tag format as our existing scenarios. It generated a Scenario Outline for the data-driven cases automatically. And it included a negative case (`NO_MATCH`) without being asked."*

---

### Step 1.3 — Try a second description (edge case focused)

```
@bdd /generate-bdd SSN is missing so matching falls back to name and DOB only, result should show reduced confidence
```

**Say:** *"Now let's try a more specific edge case — what happens when SSN is null."*

**Expected:** Copilot generates scenarios that cover null-SSN fallback, check that confidence score is lower, and possibly a negative test where only name + DOB are insufficient to match.

---

### Step 1.4 — Save the output

Click the **"Save as .feature file"** button that appears after the scenarios are generated.

**Say:** *"We can save this directly as a `.feature` file, add it to our repo, and it is immediately runnable."*

---

## Part 2 — Impact Analysis After a Code Change

### What to say

> "Now let me show the second capability. Whenever a developer changes matching logic, this tool automatically tells the QA team exactly which BDD scenarios are affected."

---

### Step 2.1 — Make a code change

Open this file in VSCode:

```
sample_data/sample_java/JaroWinklerMatcher.java
```

Find line 13:
```java
private static final double DEFAULT_THRESHOLD = 0.85;
```

Change `0.85` to `0.80`. Save the file.

**Say:** *"I just changed the Jaro-Winkler threshold — the minimum similarity score required for a name to be considered a match. This is the kind of change that could silently break tests if we don't know which ones to re-run."*

---

### Step 2.2 — Run the impact command

In Copilot Chat:

```
@bdd /impact-bdd
```

---

### What will happen (walk through this with the audience)

**Agent response (within 2 seconds):**

```
Changed Files
- sample_data/sample_java/JaroWinklerMatcher.java [modified]
  (methods: JaroWinklerMatcher, similarity)
```

**Copilot analysis (within a few seconds):**

```
Impact Summary
- Impacted scenarios: 4
- Not impacted: 5

⚠️ Impacted Scenarios

🔴 Name with slight transposition still matches  (Identity Matching Service)
> Directly tests Jaro-Winkler threshold behaviour.
> Lowering threshold from 0.85 → 0.80 may change which name variations 
> are accepted as matches.
> Confidence: high

🔴 Fuzzy name variations are handled correctly  (Identity Matching Service)
> Scenario Outline tests multiple name variations against the threshold.
> Changing the threshold may flip MATCH / NO_MATCH outcomes in the Examples table.
> Confidence: high

🟡 Name with extra characters does not match below threshold  (Identity Matching Service)
> References Jaro-Winkler threshold assertion. May be affected.
> Confidence: medium

✅ Not Impacted Scenarios (5)
- Exact match on SSN and DOB: uses SSN/DOB hard matching, not Jaro-Winkler
- Mismatched SSN prevents match: SSN gate, not affected
- Address with minor spelling error: Levenshtein algorithm, not Jaro-Winkler
...
```

**Say:** *"The tool correctly identified that SSN and address scenarios are NOT impacted — because they use completely different algorithms. Only the name-fuzzy-matching scenarios are affected. This is exactly the information a QA lead needs to create a targeted regression test plan within seconds of the code change."*

---

### Step 2.3 — Try a refactoring-only change

Undo the threshold change. Instead, just add or change a comment in the file. Save. Run `/impact-bdd` again.

**Expected:** Copilot returns all scenarios as `not_impacted` with a note like "comment-only change, no behaviour modified."

**Say:** *"Copilot is smart enough to know that changing a comment does not affect test behaviour."*

---

## Part 3 — Show the Configuration (Optional, 2 minutes)

Open `config.yaml` and show this section:

```yaml
repos:
  primary: ./sample_data
  features_path: src/test/resources/features
```

**Say:** *"To point this at our real codebase, we change `primary` to our actual Java repo path and update the feature file path. That is the only configuration needed. The tool then reads our real scenarios and our real source code."*

---

## Common Demo Hiccups and Fixes

| What happened | Quick fix |
|---|---|
| "Could not reach agent" error | Go to the agent terminal and check it is still running |
| Chat shows no similar scenarios | The `sample_data` path is configured — this is expected for a standalone demo |
| Copilot takes a long time | Normal — first request may be slower due to Copilot warm-up |
| Output is cut off | Copilot context window limit hit. Tell the audience this is addressed in the Limitations doc |
| @bdd not in chat | Reload VSCode window and try again |

---

## Audience Questions — Prepared Answers

**"What if our step definitions are in Kotlin/Groovy?"**
→ The parser currently handles Java. Extending to Kotlin/Groovy is a small change to one file (`bdd_parser.py`) that Copilot can help with.

**"Can it handle 500+ scenarios?"**
→ The agent processes all of them. The Copilot prompt caps at 30 to stay within the context window. A chunking approach for large suites is a known limitation documented in LIMITATIONS.md.

**"Is our code being sent to OpenAI?"**
→ Only the structured context (file paths, method names, step text) goes to GitHub Copilot — the same as if you pasted it into a Copilot chat manually. Source code is not uploaded beyond what you already share with Copilot normally.

**"Can we integrate this into CI/CD?"**
→ Yes. The agent is a plain HTTP API. A CI pipeline can call it with the diff from `git diff origin/main`, get the impact list, and post it as a PR comment.
