"""
code_parser.py
--------------
Parses Java source files to extract:
  - Class names
  - Method names and signatures
  - Matching logic indicators (Jaro-Winkler, Levenshtein, HardMatch)

Uses javalang for proper AST parsing with a regex fallback for robustness.
"""

import re
import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)

# Matching algorithm keywords to detect in code
MATCHING_KEYWORDS = {
    "jaro_winkler": [
        "JaroWinkler", "jaroWinkler", "jaro_winkler",
        "JaroWinklerDistance", "FuzzyName",
    ],
    "levenshtein": [
        "Levenshtein", "levenshtein", "EditDistance",
        "LevenshteinDistance",
    ],
    "hard_match": [
        "HardMatch", "hardMatch", "exactMatch", "ExactMatch",
        "ssnMatch", "dobMatch",
    ],
    "scoring": [
        "computeScore", "matchScore", "threshold", "scoreAbove",
        "MatchThreshold",
    ],
}


@dataclass
class JavaMethod:
    name: str
    return_type: str
    parameters: list[str]
    line_start: int
    line_end: int
    body_snippet: str          # first ~200 chars of body for keyword scanning
    algorithms: list[str] = field(default_factory=list)


@dataclass
class JavaClass:
    name: str
    package: str
    file_path: str
    methods: list[JavaMethod] = field(default_factory=list)
    algorithms: list[str] = field(default_factory=list)   # detected at class level


# ---------------------------------------------------------------------------
# Primary parser – javalang AST
# ---------------------------------------------------------------------------

def _parse_with_javalang(source: str, file_path: str) -> Optional[JavaClass]:
    try:
        import javalang  # type: ignore
        tree = javalang.parse.parse(source)
    except Exception as e:
        logger.debug(f"javalang failed for {file_path}: {e}")
        return None

    package = ""
    if tree.package:
        package = tree.package.name

    lines = source.splitlines()
    java_class = None

    for _, node in tree.filter(javalang.tree.ClassDeclaration):
        java_class = JavaClass(
            name=node.name,
            package=package,
            file_path=file_path,
        )
        for method in (node.methods or []):
            start_line = method.position.line if method.position else 0
            # Estimate end line by scanning for next method or end of file
            end_line = start_line + 20
            body_text = "\n".join(lines[start_line - 1: start_line + 30]) if start_line else ""

            params = []
            for p in (method.parameters or []):
                type_name = p.type.name if hasattr(p.type, "name") else str(p.type)
                params.append(f"{type_name} {p.name}")

            ret = method.return_type.name if method.return_type and hasattr(method.return_type, "name") else "void"

            jm = JavaMethod(
                name=method.name,
                return_type=ret,
                parameters=params,
                line_start=start_line,
                line_end=end_line,
                body_snippet=body_text[:300],
                algorithms=_detect_algorithms(body_text),
            )
            java_class.methods.append(jm)

        java_class.algorithms = _detect_algorithms(source)
        break  # use first top-level class

    return java_class


# ---------------------------------------------------------------------------
# Fallback parser – regex
# ---------------------------------------------------------------------------

_CLASS_RE = re.compile(r"(?:public\s+)?(?:class|interface)\s+(\w+)")
_PACKAGE_RE = re.compile(r"^package\s+([\w.]+)\s*;", re.MULTILINE)
_METHOD_RE = re.compile(
    r"(?:public|private|protected|static|\s)+[\w<>\[\]]+\s+(\w+)\s*\(([^)]*)\)\s*(?:throws\s+[\w,\s]+)?\s*\{",
    re.MULTILINE,
)


def _parse_with_regex(source: str, file_path: str) -> JavaClass:
    package_match = _PACKAGE_RE.search(source)
    package = package_match.group(1) if package_match else ""

    class_match = _CLASS_RE.search(source)
    class_name = class_match.group(1) if class_match else _stem(file_path)

    java_class = JavaClass(
        name=class_name,
        package=package,
        file_path=file_path,
        algorithms=_detect_algorithms(source),
    )

    lines = source.splitlines()
    for m in _METHOD_RE.finditer(source):
        method_name = m.group(1)
        params_raw = m.group(2).strip()
        params = [p.strip() for p in params_raw.split(",") if p.strip()]
        line_no = source[: m.start()].count("\n") + 1
        body_snippet = source[m.start(): m.start() + 300]
        jm = JavaMethod(
            name=method_name,
            return_type="",
            parameters=params,
            line_start=line_no,
            line_end=line_no + 20,
            body_snippet=body_snippet,
            algorithms=_detect_algorithms(body_snippet),
        )
        java_class.methods.append(jm)

    return java_class


# ---------------------------------------------------------------------------
# Algorithm detection
# ---------------------------------------------------------------------------

def _detect_algorithms(text: str) -> list[str]:
    found = []
    for algo, keywords in MATCHING_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            found.append(algo)
    return list(set(found))


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parse_java_file(file_path: str, source: str = None) -> JavaClass:
    """
    Parse a Java file and return a JavaClass with methods and detected algorithms.
    Tries javalang AST first; falls back to regex.
    """
    if source is None:
        with open(file_path, "r", encoding="utf-8") as f:
            source = f.read()

    result = _parse_with_javalang(source, file_path)
    if result is None:
        logger.debug(f"Using regex fallback for {file_path}")
        result = _parse_with_regex(source, file_path)

    return result


def parse_java_files(file_paths: list[str]) -> list[JavaClass]:
    classes = []
    for fp in file_paths:
        try:
            classes.append(parse_java_file(fp))
        except Exception as e:
            logger.warning(f"Failed to parse {fp}: {e}")
    return classes


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _stem(file_path: str) -> str:
    import os
    return os.path.splitext(os.path.basename(file_path))[0]
