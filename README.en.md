# WINWING Thermocouple & RTD Calculator

[中文](README.md) · 0.1.0 · [WINWING](https://www.szwin-wing.com/)

A Type K raw signal of 3.096 mV at a 25 °C reference gives **100.000293 °C**. Use `--ice` when the instrument already reports an ice-point equivalent.

## Quick start

Check nominal Type K and industrial platinum RTD readings offline. Extract the source ZIP, open a terminal beside winwing.py and use Python 3.10+ (standard library only). Substitute py -3 on Windows or python3 on Unix if needed.

```console
python winwing.py --version
python winwing.py K C 100 --ice
python winwing.py K C 100 --cj 25
python winwing.py K mV 3.096 --cj 25
python winwing.py Pt100 ohm 138.5055
python winwing.py Pt1000 C -100
python -B -m unittest -v
```

## Ranges and units

| Sensor | C input (°C) | Inverse input | Example |
|---|---|---|---|
| K | −270 to 1372 | mV with explicit reference | 100 °C gives about 4.096230 mV at ice reference |
| Pt100 | −200 to 850 | 18.52008 to 390.481125 ohm | 138.5055 Ω gives about 100 °C |
| Pt1000 | −200 to 850 | 185.2008 to 3904.81125 ohm | −100 °C gives about 602.5584 Ω |

**Confirm compensation first.** Use `--ice` for 0 °C equivalent signals. Use `--cj 25` for raw signals with terminals at 25 °C. Both junctions must be in range. Raw voltage equals E(hot) − E(terminal). The ice range (approximately −6.457738 to 54.886364 mV) shifts by −E(terminal). Use full forward output at endpoints. Rounded examples can fall outside the accepted interval. At 25 °C terminals, 3.096 mV raw gives about 100.000293 °C. Check instrument settings before converting. Avoid double compensation and assumptions about error direction.

## Limitations

Confirm the sensor and wiring first. Use element resistance in ohms. Lead correction and calibration drift analysis are outside scope. Three-wire compensation depends on circuit design, terminal wiring and matched leads. Invalid units, nonfinite inputs, out-of-range values or missing reference mode exit with code 2. Output includes units (degC means °C). Digits do not imply measurement accuracy. Verify the sensor rating separately. Do not rely solely on this tool for calibration, compliance or safety controls.

[Methods and citation](NOTICE.md) · [Test vectors](test_winwing.py) · [MIT](LICENSE)

Rebuild the source ZIP with `python -B build.py` from UTF-8 files with LF line endings.

热电偶与热电阻换算｜胜翼 WINWING · 苏州胜翼新材料科技有限公司
