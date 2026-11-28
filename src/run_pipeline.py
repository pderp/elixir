#!/usr/bin/env python3
"""
run_pipeline.py — Master orchestrator for Elixir V2 pipeline.

Reads agent_config.yaml, executes stages in dependency order,
passes outputs between stages, and handles errors/retries.
"""

import os
import sys
import json
import yaml
import argparse
import subprocess
import logging
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)
SEED = 42


def load_config(config_path: str) -> Dict:
    """Load pipeline configuration from YAML."""
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)
    logger.info(f"Loaded config from {config_path}")
    return config


def topological_sort(stages: List[Dict]) -> List[str]:
    """Sort stages by dependency order using topological sort."""
    name_to_stage = {s["name"]: s for s in stages}
    visited = set()
    result = []

    def visit(name):
        if name in visited:
            return
        visited.add(name)
        for dep in name_to_stage.get(name, {}).get("depends_on", []):
            visit(dep)
        result.append(name)

    for s in stages:
        visit(s["name"])

    return result


def run_stage(
    stage: Dict,
    config: Dict,
    pipeline_dir: str,
    input_files: Dict[str, str],
) -> Dict[str, str]:
    """Execute a single stage and return output file paths."""
    name = stage["name"]
    tool = stage["tool"]
    params = stage.get("params", {})

    tool_path = os.path.join(pipeline_dir, tool)
    output_dir = os.path.join(pipeline_dir, config.get("output_dir", "runs"))
    os.makedirs(output_dir, exist_ok=True)

    # Build output file path
    output_file = os.path.join(output_dir, f"{name}_output.json")

    # Build command
    cmd = [sys.executable, tool_path]

    # Add input files from dependencies
    for dep_name, dep_file in input_files.items():
        if dep_file:
            cmd.extend([f"--{dep_name}_input", dep_file])

    # Add params as CLI args
    for key, value in params.items():
        if value is not None:
            if isinstance(value, list):
                cmd.extend([f"--{key}"] + [str(v) for v in value])
            elif isinstance(value, dict):
                cmd.extend([f"--{key}", json.dumps(value)])
            else:
                cmd.extend([f"--{key}", str(value)])

    cmd.extend(["--output", output_file])

    logger.info(f"Running stage: {name}")
    logger.info(f"Command: {' '.join(cmd)}")

    try:
        result = subprocess.run(
            cmd,
            cwd=pipeline_dir,
            capture_output=True,
            text=True,
            timeout=3600,
        )
        if result.returncode != 0:
            logger.error(f"Stage {name} failed: {result.stderr}")
            return {"error": result.stderr, "returncode": result.returncode}
        logger.info(f"Stage {name} completed. Output: {output_file}")
        return {name: output_file}

    except subprocess.TimeoutExpired:
        logger.error(f"Stage {name} timed out")
        return {"error": "timeout"}
    except Exception as e:
        logger.error(f"Stage {name} exception: {e}")
        return {"error": str(e)}


def main():
    parser = argparse.ArgumentParser(description="Elixir V2 Pipeline Orchestrator")
    parser.add_argument("--config", default="src/agent_config.yaml", help="Path to config YAML")
    parser.add_argument("--disease", default=None, help="Override disease in config")
    parser.add_argument("--stages", nargs="*", default=None, help="Run only specific stages")
    parser.add_argument("--dry-run", action="store_true", help="Print plan without executing")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    config = load_config(args.config)
    if args.disease:
        config["disease"] = args.disease

    pipeline_dir = os.path.dirname(os.path.abspath(args.config))
    pipeline_dir = os.path.dirname(pipeline_dir)  # go up from src/ to project root

    stages = config.get("stages", [])
    order = topological_sort(stages)

    if args.stages:
        order = [s for s in order if s in args.stages]

    logger.info(f"Pipeline execution order: {order}")

    if args.dry_run:
        for stage_name in order:
            stage = next(s for s in stages if s["name"] == stage_name)
            logger.info(f"  [DRY RUN] {stage_name}: {stage['tool']}")
        return

    stage_outputs = {}
    for stage_name in order:
        stage = next(s for s in stages if s["name"] == stage_name)
        deps = stage.get("depends_on", [])
        input_files = {dep: stage_outputs.get(dep) for dep in deps if dep in stage_outputs}

        outputs = run_stage(stage, config, pipeline_dir, input_files)
        if "error" in outputs:
            logger.error(f"Pipeline stopped at {stage_name}: {outputs['error']}")
            sys.exit(1)
        stage_outputs.update(outputs)

    logger.info("Pipeline complete!")
    logger.info(f"Stage outputs: {json.dumps(stage_outputs, indent=2)}")


if __name__ == "__main__":
    main()