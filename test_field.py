import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

from curves import MIN_C, SEGMENTS
from engineering import run
from field import as_tsv, batch, workflow
from thermal import displayed, tc_c, tc_mv
from winwing import BUILD, VERSION, structured

ROOT = Path(__file__).resolve().parent


class ConnectorChecks(unittest.TestCase):
    def test_serialized_edges(self):
        for k, segments in SEGMENTS.items():
            low = 250 if k == "B" else MIN_C[k]
            high = segments[-1][0]
            for ref in (0, 25):
                for edge, direction in ((low, -1), (high, 1)):
                    raw = tc_mv(k, edge) - tc_mv(k, ref)
                    shown = displayed(raw)
                    for x in (raw, shown):
                        self.assertEqual(tc_c(k, x, ref), edge)
                        outside = math.nextafter(x, direction * math.inf)
                        if outside == shown:
                            outside = math.nextafter(outside, direction * math.inf)
                        if direction * (outside - raw) > 0:
                            with self.assertRaises(ValueError):
                                tc_c(k, outside, ref)
                    t = tc_c(k, raw - direction * 1e-6, ref)
                    self.assertTrue(low < t < high)

    def test_limits(self):
        for cmd in ("loop c -300 -200 850", "loop mA 0 -200 850", "loop mA 21 850 -273.15",
                    "temp f -459.67000000001", "temp k -1e-14", "temp c -273.15000000001",
                    "tc B c -1e-14 0", "tol R 1 -1e-14", "tol K 1 900 film"):
            with self.assertRaises(ValueError, msg=cmd):
                run(cmd.split())
        for unit, value in (("c", "-273.15"), ("k", "0"), ("f", "-459.67")):
            self.assertEqual(run(["temp", unit, value])["kelvin"], 0)
        self.assertEqual(run("loop mA 20 850 -273.15".split())["t_C"], -273.15)
        self.assertFalse(run("loop mA 0 -50 150".split())["in_range"])

    def test_receipts(self):
        for cmd, code in [("temp f 32", 0), ("temp k -1", 2), ("--help-json", 0)]:
            p = subprocess.run([sys.executable, "-B", str(ROOT / "winwing.py"), *cmd.split()],
                               capture_output=True)
            self.assertEqual(p.returncode, code)
            obj = json.loads(p.stderr if code else p.stdout)
            self.assertEqual((obj["version"], obj["build"], obj["ok"]), (VERSION, BUILD, code == 0))
            self.assertIn("error" if code else "data", obj)

    def test_error_models(self):
        self.assertEqual(run("difference error 1 1".split())["error_C"], 0)
        self.assertEqual(run("difference error 1 -1".split())["error_C"], 2)
        self.assertEqual(run("difference limit 1 1".split())["worst_case_C"], 2)
        res = run("mean 1 1 --common 2".split())
        self.assertEqual(res["worst_case_C"], 3)
        self.assertAlmostEqual(res["u_independent_rectangular_C"], math.sqrt(1.5))
        with self.assertRaises(ValueError):
            run("mean 1 1 --common -1".split())

    def test_crossing_order(self):
        up = run("wake 10 6 0.2 100 1000 0.001 0".split())
        down = run("sweep 10 2.5 0.2 100 6".split())
        self.assertEqual([e["axis"] for e in up["crossings"]], ["inline", "transverse"])
        self.assertEqual([e["axis"] for e in down["crossings"]], ["transverse", "inline"])
        self.assertTrue(down["crossings"][-1]["at_end"])
        self.assertNotIn("Re", down)
        with self.assertRaises(ValueError):
            run("sweep 10 6 0.2 - 0".split())


class FieldChecks(unittest.TestCase):
    def test_plans(self):
        result = structured("plan 200 0 tc R 25".split())
        rows = result["rows"]
        self.assertEqual([r["t_C"] for r in rows], [200, 150, 100, 50, 0])
        self.assertEqual(rows[2]["signal_mV"], tc_mv("R", 100) - tc_mv("R", 25))
        self.assertTrue(all(r["measured_mA"] is None for r in rows))
        self.assertEqual(len(as_tsv(result).splitlines()), 6)
        self.assertEqual(as_tsv(structured("plan 0 100".split())).splitlines()[0], "目标 mA\t温度 °C")
        custom = structured("plan 0 200 pt 100 1 1 --ma 20 12 4 21".split())
        self.assertEqual(custom["rows"][2]["terminal_ohm"], 102)
        self.assertNotIn("terminal_ohm", custom["rows"][3])
        self.assertEqual(custom["review"], [4])
        table = structured("table tc B 0 --c -1 0 1200".split())
        self.assertEqual(table["completed"], 2)
        self.assertEqual(table["review"], [1])
        with self.assertRaises(ValueError):
            structured("plan 0 200 tc R".split())

    def test_batch(self):
        data = json.loads((ROOT / "examples.json").read_text(encoding="utf-8"))
        rows = batch(data)["rows"]
        self.assertEqual(rows[0]["source"], rows[1]["source"])
        self.assertEqual(rows[0]["original"]["command"][3], "3096.00")
        row = rows[2]
        self.assertEqual(row["expected"]["mA"], 8)
        self.assertEqual(row["transmitter"]["t_C"], 0)
        self.assertEqual(row["control"]["t_C"], 50)
        self.assertEqual(row["display_minus_control_C"], -1)
        self.assertEqual(len(row["calls"]), 4)
        self.assertAlmostEqual(rows[3]["source"]["t_C"], 100)
        self.assertAlmostEqual(rows[4]["source"]["t_C"], 50)

    def test_independent_rows(self):
        result = batch([{"command": ["tc", "R", "mv", 1, 25]},
                        {"row": "A", "command": ["tc", "R", "mv", 1]},
                        {"row": "B", "command": ["pt", 100, "ohm", 100], "tx": [0, 100],
                         "measured_mA": 22, "dcs": [0, 200]},
                        {"row": "C", "command": ["loop", "mV", 12, 0, 200]},
                        {"command": ["pt", 100, "kΩ", .1]}])
        self.assertEqual(result["review"], ["A", "B", "C"])
        self.assertEqual(result["completed"], 2)
        self.assertNotIn("control", result["rows"][2])
        self.assertEqual(result["rows"][1]["calls"], [])

    def test_guide(self):
        for key in workflow(["diagnose", "list"]):
            self.assertIn("principle", workflow(["diagnose", key])["note"])
        self.assertEqual(len(workflow(["template", "probe"])["text"].splitlines()), 6)
        self.assertTrue(run(["about"])["site"].endswith("/contact"))
