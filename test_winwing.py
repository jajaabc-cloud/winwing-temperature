import json
import subprocess
import sys
import unittest
from pathlib import Path

from curves import MIN_C, SEGMENTS
from engineering import run
from winwing import inverse, k_mv, pt_ohm, tc_c, tc_mv


def run_cli(command):
    return subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("winwing.py")),
                           *command.split()], capture_output=True, text=True)


class Conversion(unittest.TestCase):
    def test_fixed_points_uv(self):
        # Monograph 175, table 7.3.2, rounded microvolts
        for t, uv in [(-189.3442, -5718.49), (-38.8344, -1484.15), (0, 0)]:
            self.assertAlmostEqual(k_mv(t)*1000, uv, delta=.0051)

    def test_round_trip(self):
        for curve, lo, hi in [(k_mv, -270, 1372),
                              (lambda t: pt_ohm(t, 100), -200, 850),
                              (lambda t: pt_ohm(t, 1000), -200, 850)]:
            for t in range(lo, hi+1):
                self.assertAlmostEqual(inverse(curve, curve(t), lo, hi, "signal"),
                                       t, delta=1e-7)

    def test_cli(self):
        for command, expected, unit in [
            ("K C 100 --ice", 4.096230219, "mV"),
            ("K C 100 --cj 25", 3.095987864, "mV"),
            ("K mV 3.096 --cj 25", 100.000293359, "degC"),
            ("K mV 0 --ice", 0, "degC"),
            ("K C -270 --ice", -6.457737953, "mV"),
            ("K C 1372 --ice", 54.886364025, "mV"),
            ("Pt100 C -100", 60.25584, "ohm"),
            ("Pt100 ohm 18.52008", -200, "degC"),
            ("Pt100 ohm 390.481125", 850, "degC"),
            ("Pt100 ohm 138.5055", 100, "degC"),
            ("Pt1000 C 100", 1385.055, "ohm"),
            ("Pt1000 ohm 1000", 0, "degC")]:
            result = run_cli(command)
            self.assertEqual(result.returncode, 0, result.stderr)
            value, label = result.stdout.split()
            self.assertEqual(label, unit)
            self.assertAlmostEqual(float(value), expected, delta=1e-8)

    def test_terminals_and_endpoints(self):
        for t, cj in [(-270, 25), (1372, 25), (0, -40), (25, 25), (-50, 100)]:
            forward = run_cli(f"K C {t} --cj {cj}")
            self.assertEqual(forward.returncode, 0, forward.stderr)
            signal = forward.stdout.split()[0]
            reverse = run_cli(f"K mV {signal} --cj {cj}")
            self.assertEqual(reverse.returncode, 0, reverse.stderr)
            self.assertAlmostEqual(float(reverse.stdout.split()[0]), t, delta=1e-7)

    def test_invalid_cli(self):
        for command in ("K mV 3.096", "K C 1 --cj 0 --ice", "K C nan --ice",
                        "K C 1373 --ice", "K C -271 --ice", "K mV 55 --ice",
                        "K mV -7 --ice", "K mV 54 --cj 100", "K mV 1 --cj -280",
                        "K ohm 10 --ice", "Pt100 mV 10", "Pt100 C 1 --ice",
                        "Pt100 ohm 2000", "Pt1000 C 851", "Pt100 C -201",
                        "K mV 1 --cj nan", "Pt100 ohm 102 1 1", "Pt1000 ohm inf",
                        "Pt1000 ohm 100", "K mV 0 --cj 1373"):
            result = run_cli(command)
            self.assertEqual(result.returncode, 2, command)
            self.assertEqual(result.stdout, "", command)


class Thermocouples(unittest.TestCase):
    def test_reference_points(self):
        # Rounded mV, 0 degC reference. Check every type independently of inversion.
        for k, t, mv in [("B", 1200, 6.786427), ("R", 1200, 13.227965),
                         ("S", 1000, 9.587098), ("K", 100, 4.096230),
                         ("E", 300, 21.036238), ("T", -100, -3.378582),
                         ("N", 500, 16.747857), ("J", 200, 10.778746)]:
            self.assertAlmostEqual(tc_mv(k, t), mv, delta=.00000051)
            self.assertAlmostEqual(tc_c(k, mv, 0), t, delta=.0001)

    def test_all_ranges(self):
        for k, rows in SEGMENTS.items():
            lo = 250 if k == "B" else MIN_C[k]
            high = rows[-1][0]
            points = list(range(lo, int(high)+1)) + [end for end, _ in rows]
            for t in points:
                signal = tc_mv(k, t) - tc_mv(k, 25)
                self.assertAlmostEqual(tc_c(k, signal, 25), t, delta=1e-6)
            for t in (MIN_C[k]-.01, high+.01):
                with self.assertRaises(ValueError):
                    tc_mv(k, t)
            for mv in (tc_mv(k, lo)-1e-8, tc_mv(k, high)+1e-8):
                with self.assertRaises(ValueError):
                    tc_c(k, mv, 0)

    def test_noble_metal_cli(self):
        for k, t in [("R", 1768.1), ("S", -50), ("B", 250), ("B", 1820)]:
            result = run_cli(f"{k} C {t} --cj 25")
            self.assertEqual(result.returncode, 0, result.stderr)
            mv, unit = result.stdout.split()
            self.assertEqual(unit, "mV")
            reverse = run_cli(f"{k} mV {mv} --cj 25")
            self.assertEqual(reverse.returncode, 0, reverse.stderr)
            self.assertAlmostEqual(float(reverse.stdout.split()[0]), t, delta=1e-6)
        self.assertLess(tc_mv("B", 25), 0)
        for args in ("R C 100", "S mV 1 --cj -51", "B C -1 --ice", "B mV 0 --ice",
                     "B mV 0.29 --cj 25", "R C 1768.2 --ice", "B mV 14 --ice"):
            self.assertEqual(run_cli(args).returncode, 2, args)


class Engineering(unittest.TestCase):
    def test_json_cli(self):
        result = run_cli("tc R c 1200 0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertAlmostEqual(json.loads(result.stdout)["data"]["signal_mV"], 13.22796512)
        result = run_cli("tc B mv 0 comp")
        self.assertEqual(result.returncode, 2)
        self.assertFalse(json.loads(result.stderr)["ok"])
        self.assertEqual(result.stdout, "")

    def test_engineering_values(self):
        for command, field, target in [
                ("tc K mv 3.096 25", "t_C", 100.00029336),
                ("tc K mv 4.09623 comp", "cold_mV", 0),
                ("pt 100 ohm 102 1 1", "bias_C", 5.12118974),
                ("temp f 32", "kelvin", 273.15), ("loop mA 12 -50 150", "t_C", 50),
                ("tol R 1 1200", "limit_C", 1.3), ("tol S 2 1600", "limit_C", 4),
                ("tol B 3 600", "limit_C", 4), ("tol B 2 1700", "limit_C", 4.25),
                ("tol K 3 -167", "limit_C", 2.505), ("tol T 3 -67", "limit_C", 1.005),
                ("tol pt100 A 100 film", "limit_C", .35),
                ("budget 1.5 1.5", "worst_case_C", 3), ("mean 1.5 1.5", "worst_case_C", 1.5),
                ("mean 1.5 1.5", "u_independent_rectangular_C", .612372436),
                ("flow 10 50", "v_m_s", 1.41471061),
                ("wake 12 3 0.2 200", "ratio_inline", .5)]:
            self.assertAlmostEqual(run(command.split())[field], target, msg=command)
        self.assertTrue(run("wake 10 6 0.2 100 1000 .001 0".split())["crossed_inline"])
        self.assertNotIn("ratio_inline", run("wake 10 6 .2".split()))
        self.assertEqual(run(["color", "S"])["positive"], run(["color", "R"])["positive"])
        self.assertEqual(len(run(["note", "list"])), 32)
        for topic in run(["note", "list"]):
            self.assertTrue(run(["note", topic])["check"])

    def test_rejections(self):
        for args in ("tc S c 1000 comp", "tc R mv 12", "tc B mv 0 comp", "pt 100 c 20 -1 1",
                     "tol S 3 800", "tol R 1 1601", "tol B 1 900", "tol B 2 599",
                     "tol pt100 A 301 film", "tol pt100 A 10", "flow 10 DN50",
                     "budget 1 -1", "mean 1", "wake 10 6 .2 - 1000 .001 0",
                     "temp k -1", "temp c nan", "color X", "loop c 1 10 10", "note unknown"):
            with self.assertRaises(ValueError, msg=args):
                run(args.split())
