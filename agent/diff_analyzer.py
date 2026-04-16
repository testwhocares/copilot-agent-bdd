"""
diff_analyzer.py
----------------
Parses a git diff (unified diff format) and identifies:
  - Changed Java files
  - Changed/added/removed methods within those files
  - Type of change (added, modified, deleted)

Can operate on:
  - A provided diff string
  - The working tree diff of a local git repo (subprocess)
  - A branch comparison diff
"""

import re
import subprocess
import logging
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class ChangedMethod:
    name: str
    change_type: str   # "added" | "modified" | "deleted" | "context"
    lines_added: int = 0
    lines_removed: int = 0
    snippets: list[str] = field(default_factory=list)


@dataclass
class ChangedFile:
    path: str
    language: str      # "java" | "feature" | "other"
    change_type: str   # "modified" | "added" | "deleted"
    methods: list[ChangedMethod] = field(default_factory=list)
    raw_diff: str = ""


# ---------------------------------------------------------------------------
# Diff parsing
# ---------------------------------------------------------------------------

_FILE_HEADER_RE = re.compile(r"^diff --git a/(.*?) b/(.*?)$")
_HUNK_RE = re.compile(r"^@@ .* @@\s*(.*)?$")
_JAVA_METHOD_RE = re.compile(
    r"(?:public|private|protected|static|final|\s)+[\w<>\[\]]+\s+(\w+)\s*\([^)]*\)\s*(?:throws\s+[\w,\s]+)?\s*\{"
)


def parse_diff(diff_text: str) -> list[ChangedFile]:
    """
    Parse a unified git diff string into ChangedFile objects.
    Only Java and .feature files are fully analysed.
    """
    changed_files: list[ChangedFile] = []
    current_file: ChangedFile | None = None
    current_raw_lines: list[str] = []

    for line in diff_text.splitlines():
        # New file header
        m = _FILE_HEADER_RE.match(line)
        if m:
            if current_file is not None:
                current_file.raw_diff = "\n".join(current_raw_lines)
                _extract_methods(current_file)
                changed_files.append(current_file)

            b_path = m.group(2)
            ext = Path(b_path).suffix.lower()
            lang = "java" if ext == ".java" else ("feature" if ext == ".feature" else "other")
            current_file = ChangedFile(path=b_path, language=lang, change_type="modified")
            current_raw_lines = []
            continue

        if current_file is None:
            continue

        current_raw_lines.append(line)

        if line.startswith("new file mode"):
            current_file.change_type = "added"
        elif line.startswith("deleted file mode"):
            current_file.change_type = "deleted"

    # Flush last file
    if current_file is not None:
        current_file.raw_diff = "\n".join(current_raw_lines)
        _extract_methods(current_file)
        changed_files.append(current_file)

    return changed_files


def _extract_methods(changed_file: ChangedFile):
    """
    Scan the raw diff of a Java file and extract changed method names.
    Uses hunk headers (which git often includes the enclosing method name in).
    Falls back to regex scanning added/removed lines.
    """
    if changed_file.language != "java":
        return

    seen: dict[str, ChangedMethod] = {}

    for line in changed_file.raw_diff.splitlines():
        # @@ -x,y +a,b @@ methodName  ← git includes context
        hunk = _HUNK_RE.match(line)
        if hunk:
            context = hunk.group(1) or ""
            mm = _JAVA_METHOD_RE.search(context)
            if mm:
                name = mm.group(1)
                if name not in seen:
                    seen[name] = ChangedMethod(name=name, change_type="modified")
            continue

        # Scan changed lines for method signatures
        if line.startswith("+") or line.startswith("-"):
            change_type = "added" if line.startswith("+") else "deleted"
            code_line = line[1:]
            mm = _JAVA_METHOD_RE.search(code_line)
            if mm:
                name = mm.group(1)
                if name not in seen:
                    seen[name] = ChangedMethod(name=name, change_type=change_type)
                seen[name].snippets.append(code_line.strip()[:120])

            if line.startswith("+"):
                # Attribute added lines to last known method
                for cm in reversed(list(seen.values())):
                    cm.lines_added += 1
                    break
            else:
                for cm in reversed(list(seen.values())):
                    cm.lines_removed += 1
                    break

    changed_file.methods = list(seen.values())


# ---------------------------------------------------------------------------
# Git helpers
# ---------------------------------------------------------------------------

def get_working_tree_diff(repo_path: str = ".") -> str:
    """Return git diff of the working tree (unstaged + staged)."""
    result = subprocess.run(
        ["git", "diff", "HEAD"],
        capture_output=True,
        text=True,
        cwd=repo_path,
    )
    if result.returncode != 0:
        logger.warning(f"git diff failed: {result.stderr}")
        return ""
    return result.stdout


def get_branch_diff(base_branch: str = "main", repo_path: str = ".") -> str:
    """Return git diff between current branch and base_branch."""
    result = subprocess.run(
        ["git", "diff", f"{base_branch}...HEAD"],
        capture_output=True,
        text=True,
        cwd=repo_path,
    )
    if result.returncode != 0:
        logger.warning(f"git diff failed: {result.stderr}")
        return ""
    return result.stdout


# ---------------------------------------------------------------------------
# Serialisation
# ---------------------------------------------------------------------------

def changed_files_to_dict(changed_files: list[ChangedFile]) -> list[dict]:
    return [
        {
            "path": cf.path,
            "language": cf.language,
            "change_type": cf.change_type,
            "methods": [
                {
                    "name": cm.name,
                    "change_type": cm.change_type,
                    "lines_added": cm.lines_added,
                    "lines_removed": cm.lines_removed,
                    "snippets": cm.snippets,
                }
                for cm in cf.methods
            ],
        }
        for cf in changed_files
    ]
