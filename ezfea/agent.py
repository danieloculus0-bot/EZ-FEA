"""Headless EZ-FEA entry point (axiom-capability/1).

Exposes existing, tested solvers to people, BEAN and other agents through one
validated request/receipt contract. Read-only: no files are written.

    python -m ezfea.agent --capabilities
    echo '{"version":1,"operation":"axial_bar_solve","model":{...}}' | python -m ezfea.agent
"""
from __future__ import annotations

import json
import sys
from typing import Any

from .axial_bar import solve as _axial_solve

VERSION = "0.1.0"

OPERATIONS = [
    {"id": "axial_bar_solve", "category": "analysis", "effect": "read", "status": "qualified",
     "summary": "Solve a linear-elastic 1D axial bar of two-node elements (small displacement, SI units).",
     "inputs": {"model": "{elements:[{length_m,area_m2,youngs_modulus_pa}], nodal_forces_n:[N per node], "
                         "prescribed_displacements_m:{node_index:m}}"},
     "receipt": ["version", "operation", "displacements_m", "reactions_n", "elements", "force_balance_residual_n"],
     "limits": "No buckling, plasticity, bending, thermal strain or geometric nonlinearity.",
     "human_equivalent": "Axial bar solver"},
]


def manifest() -> dict:
    return {
        "contract": "axiom-capability/1",
        "program": {"id": "ez-fea", "name": "EZ-FEA", "version": VERSION},
        "transports": [
            {"kind": "python", "call": "ezfea.agent.execute(request)"},
            {"kind": "cli", "command": "python -m ezfea.agent", "stdin": "request JSON",
             "stdout": "receipt JSON with ok; exit 0 ok, 1 error"},
            {"kind": "cli", "command": "python -m ezfea.agent --capabilities", "stdout": "this manifest"},
        ],
        "request_envelope": {"version": 1, "operation": "<operation id>"},
        "units": {"length": "m", "force": "N", "stress": "Pa", "area": "m2"},
        "safety": "Every operation is read-only; results are solver output, not engineering approval.",
        "operations": OPERATIONS,
    }


def execute(request: Any) -> dict:
    if not isinstance(request, dict) or request.get("version") != 1:
        raise ValueError("request must be an object with version 1")
    operation = request.get("operation")
    body = {k: v for k, v in request.items() if k not in ("version", "operation")}
    if operation == "axial_bar_solve" and set(body) == {"model"} and isinstance(body["model"], dict):
        return {"version": 1, "operation": operation, **_axial_solve(body["model"])}
    raise ValueError("unsupported operation or unexpected fields")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--capabilities"]:
        print(json.dumps(manifest(), indent=2))
        return 0
    if argv:
        print(json.dumps({"ok": False, "error": "usage: python -m ezfea.agent [--capabilities]"}))
        return 1
    try:
        result = execute(json.loads(sys.stdin.read()))
    except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 1
    print(json.dumps({"ok": True, **result}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
