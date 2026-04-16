"""
context_builder.py
------------------
Builds structured JSON context objects and final prompt strings
to be injected into GitHub Copilot.

Two contexts are built:
  1. generate_bdd_context  – for /generate-bdd command
  2. impact_bdd_context    – for /impact-bdd command

No LLM calls happen here. This module is pure data transformation.
"""

import json
import logging
import re
from dataclasses import dataclass

from bdd_parser import Feature, Scenario, scenarios_to_dict

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Entity extraction from plain text
# ---------------------------------------------------------------------------

ENTITY_PATTERNS = {
    "name":        re.compile(r"\b(?:name|first name|last name|full name|surname)\b", re.I),
    "dob":         re.compile(r"\b(?:dob|date of birth|birthdate|born)\b", re.I),
    "ssn":         re.compile(r"\b(?:ssn|social security|national id|nin)\b", re.I),
    "address":     re.compile(r"\b(?:address|street|city|zip|postcode)\b", re.I),
    "email":       re.compile(r"\b(?:email|e-mail)\b", re.I),
    "phone":       re.compile(r"\b(?:phone|mobile|cell|telephone)\b", re.I),
}

RULE_PATTERNS = {
    "fuzzy_name":      re.compile(r"\b(?:fuzzy|similar|variation|typo|slight.*differ)\b", re.I),
    "exact_ssn":       re.compile(r"\b(?:exact ssn|ssn match|hard match on ssn)\b", re.I),
    "dob_match":       re.compile(r"\b(?:same dob|date of birth match)\b", re.I),
    "threshold":       re.compile(r"\b(?:threshold|score|confidence)\b", re.I),
    "no_match":        re.compile(r"\b(?:should not match|no match|mismatch)\b", re.I),
    "edge_case":       re.compile(r"\b(?:edge case|corner case|boundary)\b", re.I),
    "transposition":   re.compile(r"\b(?:transposition|swapped|reversed)\b", re.I),
}


def extract_entities(description: str) -> dict[str, bool]:
    """Detect which entity types are mentioned in the description."""
    return {entity: bool(pattern.search(description))
            for entity, pattern in ENTITY_PATTERNS.items()}


def extract_rules(description: str) -> dict[str, bool]:
    """Detect which matching rules are mentioned in the description."""
    return {rule: bool(pattern.search(description))
            for rule, pattern in RULE_PATTERNS.items()}


# ---------------------------------------------------------------------------
# Scenario similarity scoring (no vector DB – keyword overlap)
# ---------------------------------------------------------------------------

def _tokenise(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


def _similarity(a: str, b: str) -> float:
    ta, tb = _tokenise(a), _tokenise(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def find_similar_scenarios(
    description: str,
    features: list[Feature],
    top_n: int = 5,
) -> list[dict]:
    """
    Return the top_n most similar scenarios (by keyword overlap).
    Returns serialised scenario dicts.
    """
    scored: list[tuple[float, dict]] = []
    for feature in features:
        for scenario in feature.scenarios:
            combined = scenario.name + " " + " ".join(s.text for s in scenario.steps)
            score = _similarity(description, combined)
            scored.append((score, {
                "feature": feature.name,
                "scenario": scenario.name,
                "steps": [f"{s.keyword} {s.text}" for s in scenario.steps],
                "tags": scenario.tags,
                "file": scenario.feature_file,
            }))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:top_n]]


# ---------------------------------------------------------------------------
# Prompt builders
# ---------------------------------------------------------------------------

GENERATE_BDD_PROMPT_TEMPLATE = """You are a BDD test engineer for a Java Vert.x identity-matching microservice.

## User Description
{description}

## Extracted Entities
{entities}

## Detected Matching Rules
{rules}

## Existing BDD Scenarios (Style Reference)
The following scenarios come from the actual repository. Follow their Gherkin style, indentation, and tagging conventions exactly.

{similar_scenarios}

## Your Task
Generate well-structured Gherkin (.feature) scenarios for the description above.

Requirements:
1. Follow the exact same Gherkin style as the reference scenarios above.
2. Use the same tag conventions (e.g. @smoke, @regression).
3. Cover the happy path, boundary conditions, and edge cases.
4. Do NOT duplicate any of the reference scenarios.
5. Include at least one Scenario Outline if multiple data combinations are needed.
6. Steps must be concrete and testable.
7. Add a Feature: header if generating a new feature file.

Output ONLY valid Gherkin. No explanation text.
"""


IMPACT_BDD_PROMPT_TEMPLATE = """You are a senior QA engineer analysing the impact of code changes on BDD test coverage.

## Changed Files
{changed_files}

## Matching Algorithm Descriptions
{algorithm_descriptions}

## BDD Scenario → Code Mapping
The following scenarios are candidates for impact. Each includes which code methods their steps call.

{scenario_mapping}

## Your Task
Determine which BDD scenarios are impacted by the code changes above.

Rules:
1. A scenario is IMPACTED if:
   - Its steps call a method that was changed, OR
   - The change affects a matching algorithm that the scenario tests.
2. Pure refactoring (rename, formatting, extract method with identical behaviour) = NOT impacted.
3. Any change to scoring logic, threshold values, or algorithm parameters = IMPACTED.
4. Provide a confidence level: "high", "medium", or "low".

Output ONLY valid JSON in this exact format:
{{
  "impacted": [
    {{
      "scenario": "<scenario name>",
      "feature": "<feature name>",
      "reason": "<why it is impacted>",
      "confidence": "high|medium|low"
    }}
  ],
  "not_impacted": [
    {{
      "scenario": "<scenario name>",
      "feature": "<feature name>",
      "reason": "<why it is NOT impacted>"
    }}
  ]
}}
"""


# ---------------------------------------------------------------------------
# Public context builders
# ---------------------------------------------------------------------------

@dataclass
class GenerateBddContext:
    description: str
    entities: dict
    rules: dict
    similar_scenarios: list[dict]
    prompt: str


@dataclass
class ImpactBddContext:
    changed_files: list[dict]
    scenario_mapping: list[dict]
    algorithm_descriptions: dict
    prompt: str


def build_generate_bdd_context(
    description: str,
    features: list[Feature],
) -> GenerateBddContext:
    entities = extract_entities(description)
    rules = extract_rules(description)
    similar = find_similar_scenarios(description, features, top_n=5)

    # Render similar scenarios as Gherkin snippets
    scenario_snippets = []
    for s in similar:
        lines = [f"  Scenario: {s['scenario']}"]
        for step in s["steps"]:
            lines.append(f"    {step}")
        scenario_snippets.append("\n".join(lines))
    similar_text = "\n\n".join(scenario_snippets) or "(No existing scenarios found – create from scratch)"

    entities_text = ", ".join(k for k, v in entities.items() if v) or "none detected"
    rules_text = ", ".join(k for k, v in rules.items() if v) or "none detected"

    prompt = GENERATE_BDD_PROMPT_TEMPLATE.format(
        description=description,
        entities=entities_text,
        rules=rules_text,
        similar_scenarios=similar_text,
    )

    return GenerateBddContext(
        description=description,
        entities=entities,
        rules=rules,
        similar_scenarios=similar,
        prompt=prompt,
    )


def build_impact_bdd_context(
    impact_mapping: dict,
    all_scenarios: list[dict],
) -> ImpactBddContext:
    changed_files = impact_mapping.get("changed_files", [])
    algo_descs = impact_mapping.get("algorithm_descriptions", {})
    impacted_names = {s["scenario"] for s in impact_mapping.get("impacted_scenarios", [])}

    # Build scenario mapping text
    scenario_mapping_lines = []
    for s in all_scenarios:
        impact_marker = "[CANDIDATE]" if s["scenario"] in impacted_names else "[UNLIKELY]"
        lines = [f"{impact_marker} Scenario: {s['scenario']} (Feature: {s['feature']})"]
        for step in s["steps"]:
            method = f" → {step['method']}" if step.get("method") else ""
            lines.append(f"    {step['keyword']} {step['text']}{method}")
        scenario_mapping_lines.append("\n".join(lines))

    scenario_mapping_text = "\n\n".join(scenario_mapping_lines[:30])   # cap at 30 scenarios

    changed_files_text = json.dumps(changed_files, indent=2)
    algo_descs_text = "\n".join(f"- **{k}**: {v}" for k, v in algo_descs.items()) or "N/A"

    prompt = IMPACT_BDD_PROMPT_TEMPLATE.format(
        changed_files=changed_files_text,
        algorithm_descriptions=algo_descs_text,
        scenario_mapping=scenario_mapping_text,
    )

    return ImpactBddContext(
        changed_files=changed_files,
        scenario_mapping=all_scenarios,
        algorithm_descriptions=algo_descs,
        prompt=prompt,
    )


def context_to_dict(ctx) -> dict:
    """Serialise a context dataclass to a plain dict for JSON response."""
    if isinstance(ctx, GenerateBddContext):
        return {
            "type": "generate_bdd",
            "description": ctx.description,
            "entities": ctx.entities,
            "rules": ctx.rules,
            "similar_scenarios": ctx.similar_scenarios,
            "prompt": ctx.prompt,
        }
    elif isinstance(ctx, ImpactBddContext):
        return {
            "type": "impact_bdd",
            "changed_files": ctx.changed_files,
            "algorithm_descriptions": ctx.algorithm_descriptions,
            "scenario_mapping": ctx.scenario_mapping,
            "prompt": ctx.prompt,
        }
    return {}
