"""
mapper.py
---------
Links changed code → services → matching algorithms → BDD scenarios.

Given:
  - A list of ChangedFile objects (from diff_analyzer)
  - A list of parsed JavaClass objects (from code_parser)
  - A list of Feature/Scenario objects (from bdd_parser)

Returns a structured mapping used by context_builder to construct prompts.
"""

import logging
from dataclasses import dataclass, field

from diff_analyzer import ChangedFile
from code_parser import JavaClass
from bdd_parser import Feature, Scenario

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Matching algorithm descriptions (for Copilot context)
# ---------------------------------------------------------------------------

ALGORITHM_DESCRIPTIONS = {
    "jaro_winkler": (
        "Jaro-Winkler fuzzy name matching. Computes similarity score (0–1) "
        "between strings, giving extra weight to common prefixes. "
        "Used for name fields where slight variations (typos, transpositions) "
        "should still result in a match. Threshold: 0.85."
    ),
    "levenshtein": (
        "Levenshtein edit-distance matching. Counts minimum single-character "
        "edits (insertions, deletions, substitutions) to transform one string "
        "into another. Lower is more similar. Used for address/name fields. "
        "Threshold: ≤3 edits."
    ),
    "hard_match": (
        "Hard (exact) matching on deterministic fields: SSN, DOB, national ID. "
        "A match requires character-for-character equality after normalisation. "
        "Weight is highest in the scoring system."
    ),
    "scoring": (
        "Composite scoring system. Combines weighted scores from multiple "
        "algorithms. Final match decision made when composite score ≥ 0.75."
    ),
}


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class ScenarioImpact:
    scenario_name: str
    feature_name: str
    feature_file: str
    tags: list[str]
    related_methods: list[str]      # changed methods that touch this scenario
    related_algorithms: list[str]   # algorithms involved
    impact_reason: str


@dataclass
class ImpactMapping:
    changed_files: list[dict]
    impacted_scenarios: list[ScenarioImpact]
    algorithm_descriptions: dict[str, str]
    total_scenarios_scanned: int


# ---------------------------------------------------------------------------
# Core mapper
# ---------------------------------------------------------------------------

def _collect_algorithms_from_files(
    changed_files: list[ChangedFile],
    java_classes: list[JavaClass],
) -> dict[str, list[str]]:
    """
    Returns {file_path: [algorithm_names]} for files that are changed.
    Merges information from diff and parsed source.
    """
    changed_paths = {cf.path for cf in changed_files}
    result: dict[str, list[str]] = {}

    for jc in java_classes:
        import os
        # Normalise path for comparison
        rel = os.path.relpath(jc.file_path)
        for cp in changed_paths:
            if cp.endswith(os.path.basename(rel)) or rel.endswith(cp):
                result[cp] = jc.algorithms
                break

    # Also pick up algorithms from method-level analysis in diff
    for cf in changed_files:
        if cf.path not in result:
            algos: set[str] = set()
            for cm in cf.methods:
                algos.update(cm.change_type for _ in [None])   # placeholder
            result[cf.path] = list(algos)

    return result


def _step_touches_algorithm(step_text: str, algorithms: list[str]) -> bool:
    """Heuristic: does a BDD step text mention concepts related to an algorithm?"""
    text_lower = step_text.lower()
    algo_keywords = {
        "jaro_winkler": ["name", "fuzzy", "similar", "variation", "typo", "transposition"],
        "levenshtein": ["edit", "distance", "spelling", "address"],
        "hard_match": ["ssn", "dob", "date of birth", "exact", "social security", "national id"],
        "scoring": ["score", "threshold", "match", "confidence"],
    }
    for algo in algorithms:
        if any(kw in text_lower for kw in algo_keywords.get(algo, [])):
            return True
    return False


def map_impact(
    changed_files: list[ChangedFile],
    java_classes: list[JavaClass],
    features: list[Feature],
) -> ImpactMapping:
    """
    Main mapping function.
    Links changed Java code to BDD scenarios that may be impacted.
    """
    total_scenarios = sum(len(f.scenarios) for f in features)

    # Build changed method names set
    changed_methods: set[str] = set()
    for cf in changed_files:
        for cm in cf.methods:
            changed_methods.add(cm.name)

    # Build changed algorithms
    changed_algorithms: set[str] = set()
    for cf in changed_files:
        for jc in java_classes:
            import os
            if os.path.basename(jc.file_path) == os.path.basename(cf.path):
                changed_algorithms.update(jc.algorithms)
                for cm in cf.methods:
                    for jm in jc.methods:
                        if jm.name == cm.name:
                            changed_algorithms.update(jm.algorithms)

    # If no algorithms detected, mark all as potentially impacted
    if not changed_algorithms and changed_files:
        changed_algorithms = {"scoring"}  # minimal default

    impacted: list[ScenarioImpact] = []

    for feature in features:
        for scenario in feature.scenarios:
            related_methods: list[str] = []
            related_algos: list[str] = []

            for step in scenario.steps:
                # Check if step's linked method is in changed methods
                if step.method_name:
                    method_short = step.method_name.split(".")[-1]
                    if method_short in changed_methods:
                        related_methods.append(step.method_name)

                # Check keyword relevance
                for algo in changed_algorithms:
                    if _step_touches_algorithm(step.text, [algo]):
                        related_algos.append(algo)

            related_algos = list(set(related_algos))
            related_methods = list(set(related_methods))

            if related_methods or related_algos:
                reason_parts = []
                if related_methods:
                    reason_parts.append(f"Steps call changed methods: {', '.join(related_methods)}")
                if related_algos:
                    reason_parts.append(
                        f"Scenario covers {', '.join(related_algos)} matching logic "
                        f"which was modified in: {', '.join(cf.path for cf in changed_files)}"
                    )

                impacted.append(ScenarioImpact(
                    scenario_name=scenario.name,
                    feature_name=feature.name,
                    feature_file=scenario.feature_file,
                    tags=scenario.tags,
                    related_methods=related_methods,
                    related_algorithms=related_algos,
                    impact_reason=" | ".join(reason_parts),
                ))

    logger.info(
        f"Impact mapping: {len(impacted)} scenarios impacted "
        f"out of {total_scenarios} total, "
        f"from {len(changed_files)} changed files"
    )

    algo_descs = {
        algo: ALGORITHM_DESCRIPTIONS[algo]
        for algo in changed_algorithms
        if algo in ALGORITHM_DESCRIPTIONS
    }

    return ImpactMapping(
        changed_files=[
            {"path": cf.path, "change_type": cf.change_type,
             "methods": [cm.name for cm in cf.methods]}
            for cf in changed_files
        ],
        impacted_scenarios=impacted,
        algorithm_descriptions=algo_descs,
        total_scenarios_scanned=total_scenarios,
    )


def impact_mapping_to_dict(mapping: ImpactMapping) -> dict:
    return {
        "changed_files": mapping.changed_files,
        "total_scenarios_scanned": mapping.total_scenarios_scanned,
        "impacted_count": len(mapping.impacted_scenarios),
        "algorithm_descriptions": mapping.algorithm_descriptions,
        "impacted_scenarios": [
            {
                "scenario": s.scenario_name,
                "feature": s.feature_name,
                "feature_file": s.feature_file,
                "tags": s.tags,
                "related_methods": s.related_methods,
                "related_algorithms": s.related_algorithms,
                "impact_reason": s.impact_reason,
            }
            for s in mapping.impacted_scenarios
        ],
    }
