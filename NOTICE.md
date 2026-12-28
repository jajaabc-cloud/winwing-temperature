# 依据与引用 / Methods and citation

B、E、J、K、N、R、S、T 型参考函数 / ITS-90 thermocouples. G. W. Burns, M. G. Scroger, G. F. Strouse, M. C. Croarkin and W. F. Guthrie (1993), [NIST Monograph 175](https://doi.org/10.6028/NIST.MONO.175), chapters 2–9. Republished courtesy of the National Institute of Standards and Technology.

独立实现，直接以 mV 计算，零点取 0。K 型正温含指数修正。未附 SRD 数据库。Independent evaluation in mV, with zero fixed at the origin and a type K exponential correction above zero. [NIST publication terms](https://www.nist.gov/open/license) · [SRD terms](https://www.nist.gov/srd/public-law). No SRD database included. No endorsement implied.

分段多项式的数值常数由配套工具所用的 thermocouples_reference 0.20 中的 source_NIST 系数按 mV 计算，并按升幂排列。只包含计算所需的常数。Numerical constants adapted from [thermocouples_reference 0.20](https://pypi.org/project/thermocouples_reference/0.20/) (source_NIST), evaluated in mV and reordered. The 250 °C floor for B inversion is an application limit.

允差与导线标识 / Tolerances and cable identification. [IEC 60584-1](https://webstore.iec.ch/en/publication/2521) · [WIKA international color chart](https://blog.wika.com/us/files/2018/02/international-thermocouple-color-charts.pdf). Check the applicable edition of IEC 60584-3 and the cable markings before use.

工业铂电阻 / Industrial platinum RTD. [IEC 60751:2022 scope](https://webstore.iec.ch/en/publication/63753) · [NI coefficient reference](https://www.ni.com/docs/en-US/bundle/ni-dmm-c-api-ref/page/group____root__nidmm__functions__configuration__measurement__options__temperature_1gad5160554784f85f60e4e3625a9f5a238.html).

Callendar–Van Dusen, t in °C, R₀ = 100 or 1000 Ω.

    R(t) = R₀ [1 + At + Bt² + C(t−100)t³]
    A = 3.9083e−3, B = −5.775e−7
    C = −4.183e−12 (t < 0), 0 (t ≥ 0)

反算均用二分法，铂电阻端点允许 4 个浮点末位间隔。热电偶只匹配精确端点及其 12 位有效数字的显示值，其他超界值拒绝。Both inverses use bisection. RTDs allow four ULPs at each endpoint. Thermocouple endpoints are recognized by exact or serialized signal only. No standard text or third-party libraries are bundled. MIT covers original project material only.

引用建议 / Suggested citation — WINWING Thermocouple & RTD Calculator, v0.3.0, winwing.py. 请加注实际下载地址和 ZIP 的 SHA-256。Include the download URL and ZIP SHA-256.
