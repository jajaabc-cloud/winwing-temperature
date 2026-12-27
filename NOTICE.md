# 依据与引用 / Methods and citation

K 型参考函数 / Type K ITS-90. G. W. Burns, M. G. Scroger, G. F. Strouse, M. C. Croarkin and W. F. Guthrie (1993), [NIST Monograph 175](https://doi.org/10.6028/NIST.MONO.175), §7.3, tables 7.3.1 and 7.3.2. Republished courtesy of the National Institute of Standards and Technology.

独立实现，以 μV 计算再除以 1000，零点取 0。正温含指数修正。未附 SRD 数据库。Independent evaluation in µV, converted to mV, with zero fixed at the origin and an exponential correction above zero. [NIST publication terms](https://www.nist.gov/open/license) · [SRD terms](https://www.nist.gov/srd/public-law). No SRD database included. No endorsement implied.

工业铂电阻 / Industrial platinum RTD. [IEC 60751:2022 scope](https://webstore.iec.ch/en/publication/63753) · [NI coefficient reference](https://www.ni.com/docs/en-US/bundle/ni-dmm-c-api-ref/page/group____root__nidmm__functions__configuration__measurement__options__temperature_1gad5160554784f85f60e4e3625a9f5a238.html).

Callendar–Van Dusen, t in °C, R₀ = 100 or 1000 Ω.

    R(t) = R₀ [1 + At + Bt² + C(t−100)t³]
    A = 3.9083e−3, B = −5.775e−7
    C = −4.183e−12 (t < 0), 0 (t ≥ 0)

反算均用二分法，端点允许 4 个浮点末位间隔。Both inverses use bisection with four ULPs of endpoint tolerance. No standard text or third-party libraries are bundled. MIT covers original project material only.

引用建议 / Suggested citation — WINWING Thermocouple & RTD Calculator, v0.1.0, winwing.py. 请加注实际下载地址和 ZIP 的 SHA-256。Include the download URL and ZIP SHA-256.
