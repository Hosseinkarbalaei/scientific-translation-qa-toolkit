"""Live engineering equation models for the Paper-to-Lab view.

Each model is a small, honest piece of physics: parameters with units and
sane ranges, an evaluation function, and explicit validity warnings for the
regime where the simple model stops describing reality. The same definitions
drive the Python tests and the generated offline HTML laboratory, so the
numbers a reader plays with are the numbers under test.
"""
from __future__ import annotations

import math
import re

K_BOLTZMANN = 1.380649e-23
Q_ELECTRON = 1.602176634e-19
EPSILON_0 = 8.8541878128e-12


def _param(name, label_en, label_fa, unit, default, minimum, maximum, step=None):
    return {
        "name": name, "label_en": label_en, "label_fa": label_fa, "unit": unit,
        "default": default, "min": minimum, "max": maximum,
        "step": step if step is not None else (maximum - minimum) / 200.0,
    }


MODELS = {
    "shockley_diode": {
        "title_en": "Shockley diode equation",
        "title_fa": "معادلهٔ شاکلی دیود",
        "equation": "I = Is · (exp(V / (n·Vt)) − 1),  Vt = kT/q",
        "keywords": ["shockley", "diode", "saturation current", "ideality",
                     "معادلهٔ شاکلی", "دیود", "جریان اشباع"],
        "parameters": [
            _param("voltage", "Voltage V", "ولتاژ V", "V", 0.7, -1.0, 1.2, 0.005),
            _param("saturation_current", "Saturation current Is", "جریان اشباع Is", "A", 1e-14, 1e-16, 1e-10, 1e-15),
            _param("ideality", "Ideality factor n", "ضریب ایده‌آلی n", "", 1.0, 1.0, 2.0, 0.01),
            _param("temperature", "Temperature T", "دما T", "K", 300.0, 200.0, 450.0, 1.0),
        ],
        "output": {"name": "current", "label_en": "Current I", "label_fa": "جریان I", "unit": "A"},
        "sweep": "voltage",
    },
    "parallel_plate_capacitor": {
        "title_en": "Parallel-plate capacitance",
        "title_fa": "ظرفیت خازن صفحه‌ای",
        "equation": "C = ε0 · εr · A / d",
        "keywords": ["capacitance", "parallel plate", "permittivity", "dielectric",
                     "ظرفیت", "خازن", "گذردهی", "دی‌الکتریک"],
        "parameters": [
            _param("area_mm2", "Plate area A", "مساحت صفحه A", "mm²", 100.0, 1.0, 10000.0, 1.0),
            _param("distance_um", "Plate distance d", "فاصلهٔ صفحه‌ها d", "µm", 10.0, 0.1, 1000.0, 0.1),
            _param("relative_permittivity", "Relative permittivity εr", "گذردهی نسبی εr", "", 3.9, 1.0, 100.0, 0.1),
        ],
        "output": {"name": "capacitance", "label_en": "Capacitance C", "label_fa": "ظرفیت C", "unit": "F"},
        "sweep": "distance_um",
    },
    "ohm_power": {
        "title_en": "Ohm's law and Joule heating",
        "title_fa": "قانون اهم و گرمایش ژولی",
        "equation": "I = V / R,  P = V · I = V² / R",
        "keywords": ["ohm", "resistance", "joule", "power dissipation",
                     "قانون اهم", "مقاومت", "توان", "گرمایش"],
        "parameters": [
            _param("voltage", "Voltage V", "ولتاژ V", "V", 5.0, 0.0, 48.0, 0.1),
            _param("resistance", "Resistance R", "مقاومت R", "Ω", 100.0, 1.0, 100000.0, 1.0),
        ],
        "output": {"name": "power", "label_en": "Power P", "label_fa": "توان P", "unit": "W"},
        "sweep": "voltage",
    },
    "lc_resonance": {
        "title_en": "LC resonance frequency",
        "title_fa": "فرکانس رزونانس LC",
        "equation": "f0 = 1 / (2π · √(L·C))",
        "keywords": ["resonance", "resonant frequency", "inductor", "tank circuit",
                     "رزونانس", "فرکانس تشدید", "سلف", "مدار تانک"],
        "parameters": [
            _param("inductance_uh", "Inductance L", "اندوکتانس L", "µH", 10.0, 0.1, 10000.0, 0.1),
            _param("capacitance_pf", "Capacitance C", "ظرفیت C", "pF", 100.0, 1.0, 100000.0, 1.0),
        ],
        "output": {"name": "frequency", "label_en": "Resonance f0", "label_fa": "فرکانس رزونانس f0", "unit": "Hz"},
        "sweep": "capacitance_pf",
    },
    "pn_depletion": {
        "title_en": "p–n junction depletion width",
        "title_fa": "پهنای ناحیهٔ تهی پیوند p–n",
        "equation": "W = √( 2ε(Vbi − V)/q · (1/Na + 1/Nd) )",
        "keywords": ["depletion", "built-in potential", "doping", "donor density",
                     "acceptor", "ناحیهٔ تهی", "پتانسیل داخلی", "آلایش", "چگالی دهنده"],
        "parameters": [
            _param("built_in_voltage", "Built-in potential Vbi", "پتانسیل داخلی Vbi", "V", 0.8, 0.3, 1.2, 0.01),
            _param("bias_voltage", "Applied bias V", "بایاس اعمال‌شده V", "V", 0.0, -10.0, 0.7, 0.05),
            _param("donor_cm3", "Donor density Nd", "چگالی دهنده Nd", "cm⁻³", 1e16, 1e13, 1e19, 1e15),
            _param("acceptor_cm3", "Acceptor density Na", "چگالی پذیرنده Na", "cm⁻³", 1e16, 1e13, 1e19, 1e15),
        ],
        "output": {"name": "width", "label_en": "Depletion width W", "label_fa": "پهنای ناحیهٔ تهی W", "unit": "m"},
        "sweep": "bias_voltage",
    },
}


def _check(model_id: str, values: dict) -> dict:
    if model_id not in MODELS:
        raise ValueError(f"Unknown model: {model_id}")
    merged = {}
    for param in MODELS[model_id]["parameters"]:
        value = float(values.get(param["name"], param["default"]))
        if not math.isfinite(value):
            raise ValueError(f"Parameter {param['name']} must be finite.")
        merged[param["name"]] = value
    return merged


def evaluate(model_id: str, values: dict | None = None) -> dict:
    """Evaluate a model and report where the simple physics breaks down."""
    v = _check(model_id, values or {})
    warnings = []
    extras = {}

    if model_id == "shockley_diode":
        vt = K_BOLTZMANN * v["temperature"] / Q_ELECTRON
        exponent = v["voltage"] / (v["ideality"] * vt)
        current = v["saturation_current"] * (math.exp(min(exponent, 700.0)) - 1.0)
        extras["thermal_voltage"] = vt
        if v["voltage"] > 0.9:
            warnings.append("مدل می‌شکند: در ولتاژ بالا مقاومت سری و تزریق سطح بالا جریان واقعی را محدود می‌کنند؛ عدد شاکلی بیش‌برآورد است.")
        if v["voltage"] < -0.5:
            warnings.append("در بایاس معکوس، شکست و نشت واقعی در این مدل ساده نیستند.")
        if v["temperature"] > 400:
            warnings.append("دمای بالا: جریان اشباع به‌شدت دمایی است و مقدار ثابت Is دیگر واقع‌بینانه نیست.")
        output = current

    elif model_id == "parallel_plate_capacitor":
        area = v["area_mm2"] * 1e-6
        distance = v["distance_um"] * 1e-6
        output = EPSILON_0 * v["relative_permittivity"] * area / distance
        aspect = math.sqrt(area) / distance
        extras["aspect_ratio"] = aspect
        if aspect < 10:
            warnings.append("مدل می‌شکند: وقتی فاصله نسبت به ابعاد صفحه بزرگ است، میدان لبه‌ای (fringing) ظرفیت واقعی را بیشتر می‌کند.")
        if v["distance_um"] < 1:
            warnings.append("فاصلهٔ زیر میکرون: زبری سطح و تونل‌زنی، مدل کلاسیک صفحه‌ای را بی‌اعتبار می‌کنند.")

    elif model_id == "ohm_power":
        current = v["voltage"] / v["resistance"]
        output = v["voltage"] * current
        extras["current"] = current
        if output > 1.0:
            warnings.append("توان بالای ۱ وات: گرمایش مقاومت را تغییر می‌دهد و قطعهٔ معمولی آسیب می‌بیند؛ قانون اهم خطی دیگر کافی نیست.")
        if v["resistance"] < 10 and v["voltage"] > 5:
            warnings.append("جریان بالا: مقاومت سیم و منبع را هم باید حساب کرد.")

    elif model_id == "lc_resonance":
        inductance = v["inductance_uh"] * 1e-6
        capacitance = v["capacitance_pf"] * 1e-12
        output = 1.0 / (2.0 * math.pi * math.sqrt(inductance * capacitance))
        if output > 100e6:
            warnings.append("فرکانس بالای ۱۰۰ مگاهرتز: ظرفیت پارازیتی سلف و چیدمان برد، فرکانس واقعی را جابه‌جا می‌کنند.")
        if output < 1000:
            warnings.append("فرکانس پایین با قطعات بزرگ: مقاومت سری سلف ضریب کیفیت را پایین می‌آورد.")

    elif model_id == "pn_depletion":
        epsilon_si = 11.7 * EPSILON_0
        na = v["acceptor_cm3"] * 1e6
        nd = v["donor_cm3"] * 1e6
        headroom = v["built_in_voltage"] - v["bias_voltage"]
        if headroom <= 0:
            warnings.append("مدل می‌شکند: بایاس مستقیم به پتانسیل داخلی رسیده؛ تقریب تهی و این فرمول دیگر معتبر نیستند.")
            output = 0.0
        else:
            output = math.sqrt(2 * epsilon_si * headroom / Q_ELECTRON * (1.0 / na + 1.0 / nd))
        if v["bias_voltage"] < -5:
            warnings.append("بایاس معکوس زیاد: به شکست بهمنی/زنر نزدیک می‌شوی؛ این مدل شکست را پیش‌بینی نمی‌کند.")
        if max(v["donor_cm3"], v["acceptor_cm3"]) > 1e18:
            warnings.append("آلایش سنگین: آمار بولتزمن و تقریب‌های سادهٔ این مدل ضعیف می‌شوند.")

    else:  # pragma: no cover - guarded by _check
        raise ValueError(model_id)

    return {
        "model": model_id,
        "parameters": v,
        "output": {"name": MODELS[model_id]["output"]["name"], "value": output,
                   "unit": MODELS[model_id]["output"]["unit"]},
        "extras": extras,
        "warnings": warnings,
    }


def sweep(model_id: str, values: dict | None = None, points: int = 60) -> list[dict]:
    """Sample the output across the sweep parameter's full range."""
    if points < 2:
        raise ValueError("points must be at least 2")
    model = MODELS[model_id]
    sweep_name = model["sweep"]
    param = next(p for p in model["parameters"] if p["name"] == sweep_name)
    base = _check(model_id, values or {})
    rows = []
    for index in range(points):
        fraction = index / (points - 1)
        # Logarithmic spacing for parameters spanning decades.
        if param["min"] > 0 and param["max"] / param["min"] >= 100:
            value = param["min"] * (param["max"] / param["min"]) ** fraction
        else:
            value = param["min"] + fraction * (param["max"] - param["min"])
        trial = dict(base, **{sweep_name: value})
        rows.append({"x": value, "y": evaluate(model_id, trial)["output"]["value"]})
    return rows


def detect_models(text: str) -> list[str]:
    """Return model IDs whose engineering keywords appear in the text."""
    lowered = text.lower()
    found = []
    for model_id, model in MODELS.items():
        for keyword in model["keywords"]:
            if keyword.lower() in lowered:
                found.append(model_id)
                break
    return found


def public_catalog() -> list[dict]:
    """JSON-safe model definitions for the generated HTML laboratory."""
    catalog = []
    for model_id, model in MODELS.items():
        catalog.append({
            "id": model_id,
            "title_en": model["title_en"], "title_fa": model["title_fa"],
            "equation": model["equation"], "parameters": model["parameters"],
            "output": model["output"], "sweep": model["sweep"],
            "defaults": evaluate(model_id),
        })
    return catalog
