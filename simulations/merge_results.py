"""Merge sim1..sim4 JSON results into workspace/sim_results.json."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WS = ROOT / "workspace"

def main() -> None:
    merged = {
        "config_source": "workspace/config.json",
        "sim1_diffraction": json.loads((WS / "sim1_results.json").read_text(encoding="utf-8")),
        "sim2_resolution": json.loads((WS / "sim2_results.json").read_text(encoding="utf-8")),
        "sim3_env_drift": json.loads((WS / "sim3_results.json").read_text(encoding="utf-8")),
        "sim4_smart_compensation": json.loads((WS / "sim4_results.json").read_text(encoding="utf-8")),
    }
    out = WS / "sim_results.json"
    out.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Merged all 4 simulation results into {out} ({out.stat().st_size} bytes)")

if __name__ == "__main__":
    main()
