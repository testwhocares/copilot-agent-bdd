# How It Works

> This explains the logic inside each command in plain language.
> No coding knowledge required to read this.

---

## Command 1 — /generate-bdd

### What you type

```
@bdd /generate-bdd User with slight name variation should still match when SSN is exact
```

### What happens, step by step

---

#### Step 1 — The agent reads your description

The agent scans your description for two things:

**Entities** — what fields or data is this about?

| If your description contains... | The entity detected is... |
|---|---|
| "name", "first name", "last name" | Name field |
| "DOB", "date of birth", "birthdate" | Date of Birth |
| "SSN", "social security", "national ID" | SSN field |
| "address", "street", "city", "zip" | Address field |
| "email" | Email field |
| "phone", "mobile" | Phone field |

**Rules** — what kind of matching logic does this involve?

| If your description contains... | The rule detected is... |
|---|---|
| "fuzzy", "similar", "variation", "typo", "slight" | Fuzzy name matching |
| "exact SSN", "SSN match", "hard match on SSN" | Exact SSN matching |
| "same DOB", "date of birth match" | DOB matching |
| "threshold", "score", "confidence" | Scoring logic |
| "should not match", "no match" | Negative case / mismatch |
| "edge case", "boundary" | Edge case |

For the example description above, it would detect:
- Entities: `name`, `ssn`
- Rules: `fuzzy_name` (from "slight variation"), `exact_ssn` (from "SSN is exact")

---

#### Step 2 — The agent finds similar scenarios from your codebase

The agent reads every `.feature` file in your repo.
For each scenario, it measures how many words overlap with your description.

Example:

Your description: *"User with slight name variation should still match when SSN is exact"*

Existing scenario: *"Name with slight transposition still matches"*

Overlapping words: `slight`, `name`, `match`, `still` → high overlap → high similarity score

The agent picks the **top 5 most similar scenarios** from your real files.
These are shown to you in the chat and used by Copilot as style examples.

This is important: because Copilot sees real scenarios from your team's files, the output automatically follows your team's conventions — your tags, your step phrasing, your indentation.

---

#### Step 3 — The agent builds a prompt

The agent assembles a message for Copilot that contains:

1. Your original description
2. The entities and rules it detected
3. The 5 most similar real scenarios from your repo (as Gherkin snippets)
4. Instructions: "Follow this style exactly. Cover edge cases. Don't duplicate."

---

#### Step 4 — Copilot writes the scenarios

Copilot receives the full prompt and generates Gherkin scenarios.
It streams them directly into your chat window.

---

#### Step 5 — You save the output

After the scenarios appear, a **"Save as .feature file"** button appears.
Click it to save the generated content directly to your repo.

---

## Command 2 — /impact-bdd

### What you type

```
@bdd /impact-bdd
```

(No other input needed. The agent reads the git diff automatically.)

### What happens, step by step

---

#### Step 1 — The agent reads your git diff

The agent runs `git diff HEAD` on your repo.
This shows exactly what lines of code have changed since your last commit.

Example diff output it reads:
```
diff --git a/src/main/java/JaroWinklerMatcher.java b/...
@@ -45 +45 @@ public double similarity
-        private static final double DEFAULT_THRESHOLD = 0.85;
+        private static final double DEFAULT_THRESHOLD = 0.80;
```

From this, the agent extracts:
- **Changed file:** `JaroWinklerMatcher.java`
- **Change type:** modified
- **Method context:** `similarity`

---

#### Step 2 — The agent figures out which algorithms changed

The agent reads the full source of each changed file.
It looks for class names and method calls that indicate which matching algorithm the file is part of.

For example, if a file contains `JaroWinklerDistance` or method names like `computeJaro`,
the agent knows: this file is part of the **Jaro-Winkler** matching algorithm.

So in the example above: changing `JaroWinklerMatcher.java` → algorithm `jaro_winkler` was changed.

---

#### Step 3 — The agent reads all your BDD scenarios

It reads every `.feature` file in your repo and parses all scenarios and their steps.

It also reads your Java step definition files to find the mapping from step text to method.

For example:
```java
@When("I submit the record for matching against the identity store")
public void iSubmitTheRecord() { ... }
```

This means: the Gherkin step *"I submit the record for matching..."* calls the Java method `iSubmitTheRecord`.

---

#### Step 4 — The agent maps changed code to scenarios

This is the core logic. The agent checks each scenario in two ways:

**Check 1 — Direct method link:**
Was any step in this scenario calling a Java method that was changed?
If yes → this scenario is flagged.

**Check 2 — Algorithm keyword match:**
Do any step texts in this scenario mention concepts related to the changed algorithm?

For the Jaro-Winkler change, it looks for steps containing words like:
`name`, `fuzzy`, `similar`, `variation`, `typo`, `transposition`

Scenarios about SSN exact matching would NOT be flagged, because those steps use words like `SSN`, `exact`, `hard match` — which are keywords for the HardMatcher algorithm, not Jaro-Winkler.

---

#### Step 5 — The agent builds a prompt for Copilot

The agent assembles a message for Copilot that contains:

1. The list of changed files and methods
2. Plain-English descriptions of what each matching algorithm does (so Copilot has context)
3. Each candidate scenario with its steps and method chains, labelled as `[CANDIDATE]` or `[UNLIKELY]`
4. Instructions: "Determine which are truly impacted. Ignore pure refactoring. Explain your reasoning. Rate confidence."

---

#### Step 6 — Copilot reasons and responds

Copilot receives the structured brief and returns a JSON response like:

```json
{
  "impacted": [
    {
      "scenario": "Name with slight transposition still matches",
      "feature": "Identity Matching Service",
      "reason": "Directly tests Jaro-Winkler threshold. Lowering threshold from 0.85 to 0.80 may change which variations are accepted.",
      "confidence": "high"
    }
  ],
  "not_impacted": [
    {
      "scenario": "Mismatched SSN prevents match",
      "feature": "Identity Matching Service",
      "reason": "Uses SSN hard match gate, which was not modified."
    }
  ]
}
```

---

#### Step 7 — The extension renders the result

The extension parses the JSON and displays it as a formatted list:

```
Impact Summary
- Impacted scenarios: 4
- Not impacted: 5

⚠️ Impacted Scenarios

🔴 Name with slight transposition still matches (Identity Matching Service)
> Directly tests Jaro-Winkler threshold ...
> Confidence: high

✅ Not Impacted Scenarios (5)
- Mismatched SSN prevents match: Uses SSN hard match, not affected
...
```

The confidence icons mean:
- 🔴 **high** — the changed code is directly called by this scenario's steps
- 🟡 **medium** — the scenario tests the algorithm that was changed
- 🟢 **low** — indirect overlap; Copilot flagged it but is less certain

---

## Why No Vector Database?

You may have heard of tools that use vector databases (like ChromaDB or FAISS) for "semantic search".

This tool deliberately does not use them. Here is why:

A vector database requires:
- Installing additional infrastructure
- Embedding all your scenarios into a database
- Keeping the database in sync with your codebase

For a local POC on a typical feature suite (50–200 scenarios), simple **word overlap scoring** (Jaccard similarity) is fast, accurate, and has zero extra dependencies. It works perfectly well without any database.

The trade-off: it is less effective if your step text is very different from your description. In that case, you can rephrase your description to match the vocabulary your team uses in scenarios.
