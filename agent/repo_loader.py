"""
repo_loader.py
--------------
Loads repository content from local paths or clones remote repos.
Supports shallow cloning for performance.
Config-driven repo paths via config.yaml.
"""

import os
import glob
import shutil
import logging
import subprocess
from pathlib import Path
from typing import Optional

import yaml

logger = logging.getLogger(__name__)


def load_config(config_path: str = None) -> dict:
    """Load configuration from config.yaml."""
    if config_path is None:
        # Walk up to find config.yaml
        current = Path(__file__).parent
        for _ in range(3):
            candidate = current / "config.yaml"
            if candidate.exists():
                config_path = str(candidate)
                break
            current = current.parent

    if config_path and os.path.exists(config_path):
        with open(config_path, "r") as f:
            return yaml.safe_load(f)
    return {}


CONFIG = load_config()


class RepoLoader:
    """
    Provides access to local repository files.
    Resolves feature files, step definitions, and Java source files
    based on config-driven paths.
    """

    def __init__(self, repo_root: str = None):
        repo_config = CONFIG.get("repos", {})
        self.repo_root = Path(repo_root or repo_config.get("primary", "./sample_data")).resolve()
        self.features_path = repo_config.get("features_path", "src/test/resources/features")
        self.step_defs_path = repo_config.get("step_defs_path", "src/test/java/stepdefs")
        self.java_src_path = repo_config.get("java_src_path", "src/main/java")
        logger.info(f"RepoLoader initialised with root: {self.repo_root}")

    # ------------------------------------------------------------------
    # Feature files
    # ------------------------------------------------------------------

    def get_feature_files(self) -> list[str]:
        """Return absolute paths of all .feature files under features_path."""
        base = self.repo_root / self.features_path
        if not base.exists():
            # Fallback: search the whole repo root
            base = self.repo_root
        pattern = str(base / "**" / "*.feature")
        files = glob.glob(pattern, recursive=True)
        logger.debug(f"Found {len(files)} feature files under {base}")
        return files

    def read_feature_file(self, path: str) -> str:
        """Read and return contents of a .feature file."""
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    def get_all_feature_content(self) -> dict[str, str]:
        """Return {relative_path: content} for every feature file."""
        result = {}
        for abs_path in self.get_feature_files():
            rel = os.path.relpath(abs_path, self.repo_root)
            result[rel] = self.read_feature_file(abs_path)
        return result

    # ------------------------------------------------------------------
    # Step definition files
    # ------------------------------------------------------------------

    def get_step_definition_files(self) -> list[str]:
        """Return absolute paths of all Java step-definition files."""
        base = self.repo_root / self.step_defs_path
        if not base.exists():
            base = self.repo_root
        pattern = str(base / "**" / "*.java")
        files = glob.glob(pattern, recursive=True)
        logger.debug(f"Found {len(files)} step-def files under {base}")
        return files

    def read_step_definition_file(self, path: str) -> str:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    # ------------------------------------------------------------------
    # Java source files
    # ------------------------------------------------------------------

    def get_java_source_files(self) -> list[str]:
        """Return absolute paths of all Java source files under java_src_path."""
        base = self.repo_root / self.java_src_path
        if not base.exists():
            base = self.repo_root
        pattern = str(base / "**" / "*.java")
        files = glob.glob(pattern, recursive=True)
        logger.debug(f"Found {len(files)} Java source files under {base}")
        return files

    def read_java_file(self, path: str) -> str:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    # ------------------------------------------------------------------
    # Remote clone (shallow)
    # ------------------------------------------------------------------

    @staticmethod
    def clone_repo(remote_url: str, target_dir: str, depth: int = 1) -> "RepoLoader":
        """
        Shallow-clone a remote repo and return a RepoLoader pointing at it.
        Requires git to be available on PATH.
        """
        if os.path.exists(target_dir):
            logger.info(f"Target dir {target_dir} already exists – skipping clone")
        else:
            cmd = ["git", "clone", "--depth", str(depth), remote_url, target_dir]
            logger.info(f"Cloning {remote_url} → {target_dir}")
            subprocess.run(cmd, check=True)
        return RepoLoader(repo_root=target_dir)

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    def file_exists(self, relative_path: str) -> bool:
        return (self.repo_root / relative_path).exists()

    def read_file(self, relative_path: str) -> str:
        full = self.repo_root / relative_path
        with open(full, "r", encoding="utf-8") as f:
            return f.read()


# Convenience singleton using default config
_default_loader: Optional[RepoLoader] = None


def get_default_loader() -> RepoLoader:
    global _default_loader
    if _default_loader is None:
        _default_loader = RepoLoader()
    return _default_loader
