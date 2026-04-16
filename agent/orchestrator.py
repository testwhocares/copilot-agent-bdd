"""
orchestrator.py
---------------
Entry point for the local agent service.
Exposes a Flask HTTP API consumed by the VSCode Copilot extension.

Endpoints:
  POST /generate-bdd   – returns structured context + Copilot prompt
  POST /impact-bdd     – returns impact mapping + Copilot prompt
  GET  /health         – liveness check
"""

import sys
import os
import json
import logging

# Ensure agent directory is on path when running directly
sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, request, jsonify

from repo_loader import RepoLoader, load_config
from code_parser import parse_java_files
from bdd_parser import (
    parse_all_features,
    parse_all_step_definitions,
    link_scenarios_to_methods,
    scenarios_to_dict,
)
from diff_analyzer import parse_diff, get_working_tree_diff, changed_files_to_dict
from mapper import map_impact, impact_mapping_to_dict
from context_builder import (
    build_generate_bdd_context,
    build_impact_bdd_context,
    context_to_dict,
)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = Flask(__name__)
CONFIG = load_config()


def _get_loader(repo_root: str = None) -> RepoLoader:
    return RepoLoader(repo_root=repo_root)


def _load_features_and_stepdefs(loader: RepoLoader):
    feature_files = loader.get_feature_files()
    step_files = loader.get_step_definition_files()

    features = parse_all_features(feature_files)
    step_defs = parse_all_step_definitions(step_files)
    features = link_scenarios_to_methods(features, step_defs)
    return features, step_defs


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "copilot-bdd-agent"})


# ---------------------------------------------------------------------------
# /generate-bdd
# ---------------------------------------------------------------------------

@app.route("/generate-bdd", methods=["POST"])
def generate_bdd():
    """
    Request body:
    {
      "description": "User with slight name variation should still match",
      "repo_root": "/optional/path/to/repo"   // optional
    }

    Response:
    {
      "type": "generate_bdd",
      "description": "...",
      "entities": {...},
      "rules": {...},
      "similar_scenarios": [...],
      "prompt": "<full Copilot prompt>"
    }
    """
    body = request.get_json(force=True, silent=True) or {}
    description = body.get("description", "").strip()

    if not description:
        return jsonify({"error": "description is required"}), 400

    repo_root = body.get("repo_root")
    loader = _get_loader(repo_root)
    features, _ = _load_features_and_stepdefs(loader)

    ctx = build_generate_bdd_context(description=description, features=features)
    logger.info(f"/generate-bdd: description='{description[:80]}' "
                f"| similar={len(ctx.similar_scenarios)} scenarios found")

    return jsonify(context_to_dict(ctx))


# ---------------------------------------------------------------------------
# /impact-bdd
# ---------------------------------------------------------------------------

@app.route("/impact-bdd", methods=["POST"])
def impact_bdd():
    """
    Request body (one of):
    {
      "diff": "<raw git diff string>",          // provide diff directly
      "repo_root": "/path/to/repo",             // optional; used to read diff from git
      "base_branch": "main"                     // optional; for branch comparison
    }

    Response:
    {
      "type": "impact_bdd",
      "changed_files": [...],
      "algorithm_descriptions": {...},
      "scenario_mapping": [...],
      "prompt": "<full Copilot prompt>"
    }
    """
    body = request.get_json(force=True, silent=True) or {}
    diff_text = body.get("diff", "").strip()
    repo_root = body.get("repo_root")
    base_branch = body.get("base_branch", "main")

    # If no diff provided, try to get it from the repo
    if not diff_text:
        if repo_root:
            diff_text = get_working_tree_diff(repo_path=repo_root)
        else:
            return jsonify({"error": "Either 'diff' or 'repo_root' is required"}), 400

    if not diff_text:
        return jsonify({"error": "No diff found – working tree is clean"}), 400

    loader = _get_loader(repo_root)
    features, _ = _load_features_and_stepdefs(loader)
    java_files = loader.get_java_source_files()
    java_classes = parse_java_files(java_files)

    changed_files = parse_diff(diff_text)
    impact = map_impact(changed_files, java_classes, features)
    impact_dict = impact_mapping_to_dict(impact)

    all_scenarios = scenarios_to_dict(features)
    ctx = build_impact_bdd_context(impact_dict, all_scenarios)

    logger.info(
        f"/impact-bdd: {len(changed_files)} changed files | "
        f"{impact_dict['impacted_count']}/{impact_dict['total_scenarios_scanned']} scenarios impacted"
    )

    return jsonify(context_to_dict(ctx))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    port = CONFIG.get("agent", {}).get("port", 5000)
    host = CONFIG.get("agent", {}).get("host", "localhost")
    logger.info(f"Starting Copilot BDD Agent on {host}:{port}")
    app.run(host=host, port=port, debug=False)
