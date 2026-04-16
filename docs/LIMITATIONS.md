# Limitations

> This document is honest about what the tool cannot do.
> Reading this before a demo helps you set the right expectations with stakeholders.

---

## Limitation 1 — Maximum 30 Scenarios in Impact Analysis

**What this means:**
When you run `/impact-bdd`, the tool sends your scenarios to Copilot for analysis.
Copilot can only process a limited amount of text in one go (called a "context window").
To stay within this limit, the tool sends a maximum of 30 scenarios at a time.

**What happens if you have more than 30 scenarios:**
Scenarios beyond 30 are not analysed. You will not get an error — they are silently skipped.

**Is this a problem for a demo?**
No. The sample data has fewer than 15 scenarios.

**Is this a problem for real use?**
Depends on your team's feature suite size. If you have 50–200 scenarios, this is fine. Above that, the tool would need to be extended to process scenarios in batches.

**How to fix it (ask Copilot):**
```
In agent/context_builder.py, the prompt currently caps at 30 scenarios.
Add chunking so that scenarios are split into batches of 25, 
each batch is sent to Copilot separately, and the results are merged.
```

---

## Limitation 2 — Keyword-Based Matching Is Not Perfect

**What this means:**
The tool detects which algorithm a scenario tests by looking for specific words in the step text (e.g. "name", "fuzzy", "SSN", "exact"). This is a heuristic — an educated guess, not a guarantee.

**What can go wrong:**
- A scenario that uses unusual phrasing may not be detected as impacted when it should be (false negative)
- A scenario that coincidentally contains the word "name" may be flagged as impacted when it isn't (false positive)

**How Copilot helps:**
Copilot's reasoning layer reviews the candidates and filters out obvious false positives. Confidence levels (`high`, `medium`, `low`) indicate how certain the analysis is.

**Practical impact:**
For a standard identity-matching codebase with consistent step phrasing, the accuracy is high. For unusual or very abstract step text, accuracy may be lower.

---

## Limitation 3 — Java Step Definitions Only

**What this means:**
The tool parses step definition files written in Java (`@Given`, `@When`, `@Then` annotations).

**What is not supported:**
- Kotlin step definitions
- Groovy step definitions
- Ruby (Cucumber-Ruby)
- JavaScript/TypeScript (WebdriverIO, Playwright with Cucumber)

**Impact:**
If step definitions are not in Java, the `step → method` chain cannot be built. The tool falls back to keyword-based detection (Limitation 2) for all scenarios.

**How to fix it (ask Copilot):**
```
In agent/bdd_parser.py, the function parse_step_definitions reads Java files only.
Extend it to also parse Kotlin files. Kotlin uses the same @Given/@When/@Then 
annotation syntax as Java.
```

---

## Limitation 4 — Newer Java Syntax (Java 16+) May Cause Parse Errors

**What this means:**
The `javalang` library used to parse Java files was built for Java 8–11. It may struggle with:
- Sealed classes (Java 17)
- Records (Java 16)
- Pattern matching in switch (Java 21)
- Text blocks (Java 15)

**What happens:**
The tool detects the failure and automatically switches to a regex-based parser.
The regex parser still extracts method names and algorithm keywords reliably — it is just slightly less accurate on complex generics and annotations.

**Impact:**
Low. The POC works correctly for Java 8–17 codebases. Above Java 17, occasional methods may be missed.

---

## Limitation 5 — Working Tree Diff Only (by Default)

**What this means:**
When you run `/impact-bdd`, the tool runs `git diff HEAD` — which shows changes you have made since your last commit, but have not yet committed.

**What this does not cover:**
- Changes between two branches (e.g. comparing your feature branch to `main`)
- Changes in a PR that has already been merged
- Comparing two arbitrary commits

**How to work around it:**
You can paste a git diff directly into the chat message:

```
@bdd /impact-bdd
diff --git a/src/...
... (paste the full diff here)
```

Or you can generate a diff manually and pass it to the agent:

```bash
git diff main...HEAD > my.diff
curl -X POST http://localhost:5000/impact-bdd \
  -H "Content-Type: application/json" \
  -d "{\"diff\": \"$(cat my.diff | sed 's/"/\\"/g')\"}"
```

---

## Limitation 6 — Agent Has No Authentication

**What this means:**
The local agent runs on `http://localhost:5000` with no password or API key.

**Impact:**
Any program running on your laptop can call the agent and read file content from your repo.

**Is this a problem for a local POC?**
No. The agent only listens on `localhost`, so it is not accessible from outside your machine.

**For production use:**
Add a simple API key check to `orchestrator.py`. Ask Copilot:
```
Add a simple API key check to all Flask routes in agent/orchestrator.py.
The key should be read from an environment variable BDD_AGENT_API_KEY.
Return HTTP 401 if the header is missing or wrong.
```

---

## Limitation 7 — Single Repo at a Time

**What this means:**
`config.yaml` points to one repository. The tool reads feature files and Java source from that one location.

**What is not supported:**
A microservices architecture where different services live in different repositories.
For example: if `identity-service` changes a shared library that `account-service` consumes,
the tool cannot detect that `account-service`'s BDD scenarios are impacted.

**How to work around it:**
Run two instances of the agent on different ports, each pointing to a different repo.
Or merge the repos into one path for the purpose of analysis.

---

## Limitation 8 — No IntelliJ Plugin

**What this means:**
Only a VSCode extension is included. Teams using IntelliJ IDEA cannot use the chat commands.

**Workaround:**
The agent is a plain HTTP API. Any IntelliJ plugin that can make HTTP calls can talk to it.
The agent endpoints, request format, and response format are all documented in ARCHITECTURE.md.

Building an IntelliJ plugin equivalent is a separate project.

---

## What This Tool Is NOT Designed For

| Not designed for | Explanation |
|---|---|
| Automatically running the generated tests | It generates Gherkin text only. You add it to your repo and run it through your normal Cucumber pipeline. |
| Posting impact results to pull requests | The agent API can be called from CI, but the PR comment integration is not built. |
| Non-Cucumber BDD frameworks | JBehave, Spock, and others are not supported. |
| Languages other than Java (primary) | Python, .NET, Ruby microservices would need parser extensions. |
| Keeping a persistent history of past analyses | Each analysis is stateless. Nothing is stored between runs. |
