"""The EZ-FEA capability manifest must match what the dispatcher really does."""
import ast
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from ezfea import agent

BAR = {"elements": [{"length_m": 0.5, "area_m2": 1e-4, "youngs_modulus_pa": 2e11}] * 2,
       "nodal_forces_n": [0.0, 0.0, 1000.0], "prescribed_displacements_m": {"0": 0.0}}


class CapabilityManifest(unittest.TestCase):
    def test_manifest_matches_dispatcher(self):
        tree = ast.parse(Path(agent.__file__).read_text(encoding="utf-8"))
        dispatched = {node.comparators[0].value for node in ast.walk(tree)
                      if isinstance(node, ast.Compare) and isinstance(node.left, ast.Name)
                      and node.left.id == "operation" and isinstance(node.comparators[0], ast.Constant)}
        self.assertEqual({op["id"] for op in agent.manifest()["operations"]}, dispatched)
        self.assertTrue(all(op["effect"] == "read" for op in agent.manifest()["operations"]))

    def test_qualified_operation_returns_declared_receipt_and_physics(self):
        op = agent.manifest()["operations"][0]
        receipt = agent.execute({"version": 1, "operation": "axial_bar_solve", "model": BAR})
        self.assertTrue(set(op["receipt"]) <= set(receipt))
        self.assertAlmostEqual(receipt["displacements_m"][-1], 1000.0 * 1.0 / (2e11 * 1e-4), places=12)  # FL/EA

    def test_unknown_or_malformed_requests_are_refused(self):
        for bad in ({"version": 1, "operation": "write_file"}, {"version": 1, "operation": "axial_bar_solve"},
                    {"version": 1, "operation": "axial_bar_solve", "model": BAR, "extra": 1}, {"version": 2}):
            with self.assertRaises(ValueError):
                agent.execute(bad)

    def test_cli_publishes_manifest(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(agent.main(["--capabilities"]), 0)
        self.assertEqual(json.loads(out.getvalue())["contract"], "axiom-capability/1")


if __name__ == "__main__":
    unittest.main()
