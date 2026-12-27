import subprocess
import sys
import unittest
from pathlib import Path

from winwing import inverse, k_mv, pt_ohm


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
