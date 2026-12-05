"""Evaluate the Phase 13 synthetic manifest (manifest-level only)."""
import json
from pathlib import Path
from app.ai.evaluation import evaluate_cases

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "data" / "phase13" / "synthetic_validation_manifest.json"
REPORT = ROOT / "data" / "phase13" / "manifest_evaluation_report.json"

def main():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    result = evaluate_cases(data["cases"])
    result["dataset_name"] = data["dataset_name"]
    result["dataset_version"] = data["dataset_version"]
    result["manifest_validation"] = "Scenario manifest consistency evaluation"
    REPORT.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    print(f"Report written to: {REPORT}")

if __name__ == "__main__":
    main()
