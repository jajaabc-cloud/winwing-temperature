# WINWING Thermocouple & RTD Calculator

[中文](README.md) · v0.3.0 · [Methods](NOTICE.md) · [MIT](LICENSE)

Offline, standard-library Python 3.10+. Extract the complete archive and run from the directory containing `winwing.py`. The original single-value commands still work.

```console
python winwing.py R C 1200 --ice
python winwing.py S C 1000 --ice
python winwing.py B C 1200 --ice
python winwing.py B mV 6.786427 --ice
python winwing.py K mV 3.096 --cj 25
python winwing.py Pt100 ohm 138.5055
python winwing.py Pt1000 C -100
```

At a 0 °C reference the first three results are approximately 13.227965, 9.587098 and 6.786427 mV. Use `--ice` for a 0 °C reference or an already compensated signal. Use `--cj TEMP` for raw signals in mV with a known terminal temperature in °C. Forward output is E(hot) − E(terminal). Avoid double compensation. Keep all digits at endpoints.

| Type | Forward range in °C | Inverse range in °C |
|---|---:|---:|
| R, S | −50 to 1768.1 | −50 to 1768.1 |
| B | 0 to 1820 | 250 to 1820 |
| E | −270 to 1000 | same |
| J | −210 to 1200 | same |
| K | −270 to 1372 | same |
| N | −270 to 1300 | same |
| T | −270 to 400 | same |
| Pt100, Pt1000 | −200 to 850 | same |

Type B can give ambiguous readings near ambient. The 250 °C lower limit applies to the inferred hot junction only. Platinum inputs in ohms are net element resistances unless two individual lead values are supplied to `pt`. Do not subtract two leads on a three- or four-wire installation.

## Field workflows

```console
python winwing.py plan 200 0 tc S 25 --tsv
python winwing.py table pt 100 --c -50 0 100 --tsv
python winwing.py difference error 0.4 -0.2
python winwing.py mean 1.5 1.5 --common 0.3
python winwing.py sweep 10 0 0.2 100 6
python winwing.py diagnose list
python winwing.py template list
```

The plan uses the temperatures at 4 and 20 mA in that order. The default test points are 4, 8, 12, 16 and 20 mA. Use `--ma` or `--c` to specify points. Omit `--tsv` for JSON with per-row arguments. Pipe [examples.json](examples.json) into `python winwing.py batch` for independent measurements, unit conversion and separate transmitter and control-room scales. Inspect `review` for rejected rows and warnings. See the [field guide](FIELD.md) in Chinese.

Use `difference error` for signed deviations or `difference limit` for bounds. A common error source contributes once to a mean. The sweep takes tip diameter, final speed, St, installed natural frequency and starting speed, in that order. Events are listed in travel order.

JSON includes this implementation’s own version and build, independent of the original connector. The inverse accepts the precise endpoint or its 12-significant-digit representation, with no tolerance outside that range. Temperatures below absolute zero are rejected even on extrapolation.

## Structured commands

```console
python winwing.py tc R c 1200 25
python winwing.py tc S mv 9.587098 comp
python winwing.py pt 100 ohm 102 1 1
python winwing.py tol B 2 1200
python winwing.py tol pt100 A 100 film
python winwing.py color R
python winwing.py temp f 32
python winwing.py loop mA 12 -50 150
python winwing.py budget 1.5 1.5
python winwing.py mean 1.5 1.5
python winwing.py flow 10 50
python winwing.py wake 10 6 0.2 100 1000 0.001 0
python winwing.py note list
python winwing.py --help
```

JSON results contain `ok`, `version` and `data`. Invalid inputs exit with code 2. The 32 field notes and some result descriptions are in Chinese. The `comp` argument is for mV already referenced to 0 °C. Check cable markings as R and S share colors. Use `budget` for additive errors or `mean` for an equal-weight mean. Reported standard uncertainties assume independent centered rectangular distributions.

`flow` takes actual m³/h and internal diameter in mm. The mean velocity does not determine local flow. `wake` takes tip diameter (mm), local velocity (m/s), specified Strouhal number and optionally installed natural frequency (Hz), density (kg/m³), dynamic viscosity (Pa·s) and initial velocity (m/s). Frequency crossings alone cannot establish safety or compliance.

Values are nominal. Verify actual ratings, wiring and calibration before use. Run `python -B -m unittest -v` to test or `python -B build.py` to reproduce the source ZIP.
