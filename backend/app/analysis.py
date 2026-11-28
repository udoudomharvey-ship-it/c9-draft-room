"""Composition analyzer and heuristic draft win-rate delta."""
from typing import Dict, List, Optional
from .champs import CHAMPS


def profile(picks: List[str], meta: Optional[Dict] = None) -> Dict[str, float]:
    m = meta or CHAMPS
    known = [m[c] for c in picks if c in m]
    n = max(len(known), 1)
    return {"ad": sum(k[1] for k in known) / n, "ap": sum(k[2] for k in known) / n, "true": sum(k[3] for k in known) / n,
            "engage": sum(k[4] for k in known) / n, "scaling": sum(k[5] for k in known) / n}


def analyze(picks: List[str], enemy: List[str], meta: Optional[Dict] = None) -> Dict:
    p, e = profile(picks, meta), profile(enemy, meta)
    warnings = []
    if picks and max(p["ad"], p["ap"]) > 75:
        warnings.append("One-dimensional damage: easy to itemize against.")
    if picks and p["engage"] < 4:
        warnings.append("Low engage: struggles to start fights.")
    pen = lambda x, on: (3.0 if on and max(x["ad"], x["ap"]) > 75 else 0.0)
    delta = (p["engage"] - e["engage"]) * 0.5 + (p["scaling"] - e["scaling"]) * 0.4 - pen(p, bool(picks)) + pen(e, bool(enemy))
    delta = round(max(-15.0, min(15.0, delta)), 1)
    return {"profile": {k: round(v, 1) for k, v in p.items()}, "win_rate_delta": delta, "predicted_win_rate": round(50 + delta, 1),
            "warnings": warnings, "note": "Heuristic estimate from static champion metadata."}
