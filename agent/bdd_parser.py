"""
bdd_parser.py
-------------
Reads Cucumber .feature files and Java step-definition files.
Builds a mapping:
    Scenario → Steps → Java method (via @Given/@When/@Then regex)

No external libraries needed beyond the standard library for .feature parsing.
"""

import re
import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class Step:
    keyword: str        # Given / When / Then / And / But
    text: str
    method_name: str = ""   # Populated after step-def matching


@dataclass
class Scenario:
    name: str
    tags: list[str]
    steps: list[Step]
    feature_file: str
    line_number: int
    is_outline: bool = False
    examples: list[dict] = field(default_factory=list)


@dataclass
class Feature:
    name: str
    file_path: str
    tags: list[str]
    scenarios: list[Scenario] = field(default_factory=list)


@dataclass
class StepDefinition:
    annotation: str     # @Given / @When / @Then
    pattern: str        # regex pattern from annotation
    method_name: str
    class_name: str
    file_path: str
    line_number: int


# ---------------------------------------------------------------------------
# Feature file parser
# ---------------------------------------------------------------------------

_TAG_RE = re.compile(r"(@\w+)")
_FEATURE_RE = re.compile(r"^\s*Feature:\s*(.+)", re.IGNORECASE)
_SCENARIO_RE = re.compile(r"^\s*(Scenario|Scenario Outline):\s*(.+)", re.IGNORECASE)
_STEP_RE = re.compile(r"^\s*(Given|When|Then|And|But)\s+(.+)", re.IGNORECASE)
_EXAMPLES_RE = re.compile(r"^\s*Examples:", re.IGNORECASE)


def parse_feature_file(file_path: str, content: str = None) -> Feature:
    """Parse a single .feature file into a Feature object."""
    if content is None:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

    lines = content.splitlines()
    feature_name = file_path
    feature_tags: list[str] = []
    scenarios: list[Scenario] = []

    current_tags: list[str] = []
    current_scenario: Scenario | None = None
    in_examples = False

    for i, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()

        # Tags
        if line.startswith("@"):
            current_tags.extend(_TAG_RE.findall(line))
            continue

        # Feature header
        m = _FEATURE_RE.match(line)
        if m:
            feature_name = m.group(1).strip()
            feature_tags = current_tags[:]
            current_tags = []
            continue

        # Scenario / Scenario Outline
        m = _SCENARIO_RE.match(line)
        if m:
            if current_scenario:
                scenarios.append(current_scenario)
            is_outline = "outline" in m.group(1).lower()
            current_scenario = Scenario(
                name=m.group(2).strip(),
                tags=current_tags[:],
                steps=[],
                feature_file=file_path,
                line_number=i,
                is_outline=is_outline,
            )
            current_tags = []
            in_examples = False
            continue

        # Examples block (skip for now)
        if _EXAMPLES_RE.match(line):
            in_examples = True
            continue

        if in_examples:
            continue

        # Steps
        m = _STEP_RE.match(line)
        if m and current_scenario is not None:
            current_scenario.steps.append(Step(keyword=m.group(1), text=m.group(2).strip()))
            continue

    if current_scenario:
        scenarios.append(current_scenario)

    return Feature(
        name=feature_name,
        file_path=file_path,
        tags=feature_tags,
        scenarios=scenarios,
    )


def parse_all_features(file_paths: list[str]) -> list[Feature]:
    features = []
    for fp in file_paths:
        try:
            features.append(parse_feature_file(fp))
        except Exception as e:
            logger.warning(f"Failed to parse feature file {fp}: {e}")
    return features


# ---------------------------------------------------------------------------
# Step definition parser (Java)
# ---------------------------------------------------------------------------

_STEP_ANNOTATION_RE = re.compile(
    r'@(Given|When|Then|And|But)\s*\(\s*["\']([^"\']+)["\']\s*\)',
    re.IGNORECASE,
)
_METHOD_DECL_RE = re.compile(
    r"(?:public|private|protected|static|\s)+\w[\w<>\[\]]*\s+(\w+)\s*\(",
)
_CLASS_DECL_RE = re.compile(r"class\s+(\w+)")


def parse_step_definitions(file_path: str, content: str = None) -> list[StepDefinition]:
    """Extract step definitions from a Java step-def file."""
    if content is None:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

    class_match = _CLASS_DECL_RE.search(content)
    class_name = class_match.group(1) if class_match else "Unknown"

    lines = content.splitlines()
    step_defs: list[StepDefinition] = []

    for i, line in enumerate(lines):
        annotation_match = _STEP_ANNOTATION_RE.search(line)
        if not annotation_match:
            continue

        annotation = annotation_match.group(1)
        pattern = annotation_match.group(2)

        # Look for method declaration in the next few lines
        method_name = ""
        for j in range(i + 1, min(i + 5, len(lines))):
            mm = _METHOD_DECL_RE.search(lines[j])
            if mm:
                method_name = mm.group(1)
                break

        step_defs.append(StepDefinition(
            annotation=annotation,
            pattern=pattern,
            method_name=method_name,
            class_name=class_name,
            file_path=file_path,
            line_number=i + 1,
        ))

    return step_defs


def parse_all_step_definitions(file_paths: list[str]) -> list[StepDefinition]:
    all_defs = []
    for fp in file_paths:
        try:
            all_defs.extend(parse_step_definitions(fp))
        except Exception as e:
            logger.warning(f"Failed to parse step-def file {fp}: {e}")
    return all_defs


# ---------------------------------------------------------------------------
# Scenario → Step → Method mapping
# ---------------------------------------------------------------------------

def _pattern_to_regex(pattern: str) -> re.Pattern:
    """Convert Cucumber expression/regex pattern to a Python regex."""
    # Escape, then replace Cucumber wildcards with .*
    escaped = re.escape(pattern)
    escaped = escaped.replace(r"\{.*?\}", ".*")        # {word}, {int} etc.
    escaped = escaped.replace(r"\{string\}", '"[^"]*"')
    return re.compile(escaped, re.IGNORECASE)


def link_scenarios_to_methods(
    features: list[Feature],
    step_defs: list[StepDefinition],
) -> list[Feature]:
    """
    For each step in each scenario, find the matching step definition method.
    Mutates Step.method_name in place.
    """
    # Pre-compile step-def patterns
    compiled = []
    for sd in step_defs:
        try:
            compiled.append((sd, _pattern_to_regex(sd.pattern)))
        except Exception:
            compiled.append((sd, None))

    for feature in features:
        for scenario in feature.scenarios:
            for step in scenario.steps:
                for sd, pattern in compiled:
                    if pattern and pattern.search(step.text):
                        step.method_name = f"{sd.class_name}.{sd.method_name}"
                        break

    return features


# ---------------------------------------------------------------------------
# Serialisation helpers
# ---------------------------------------------------------------------------

def scenarios_to_dict(features: list[Feature]) -> list[dict]:
    result = []
    for feature in features:
        for scenario in feature.scenarios:
            result.append({
                "feature": feature.name,
                "feature_file": scenario.feature_file,
                "scenario": scenario.name,
                "tags": scenario.tags,
                "line_number": scenario.line_number,
                "steps": [
                    {
                        "keyword": s.keyword,
                        "text": s.text,
                        "method": s.method_name,
                    }
                    for s in scenario.steps
                ],
            })
    return result
