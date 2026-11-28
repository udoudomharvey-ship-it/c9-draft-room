"""Champion damage/engage/scaling ESTIMATES derived from Riot Data Dragon (public CDN). Not official stats."""
import json
import urllib.request
from typing import Dict, Tuple

BASE = "https://ddragon.leagueoflegends.com"
ENGAGE = {"Tank": 8, "Fighter": 6, "Assassin": 5, "Support": 4, "Mage": 3, "Marksman": 2}
SCALING = {"Marksman": 8, "Mage": 7, "Tank": 6, "Fighter": 6, "Assassin": 4, "Support": 6}
Meta = Tuple[int, int, int, int, int]  # ad, ap, true, engage, scaling


def _get(url: str):
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.load(r)


def estimate(c: dict) -> Meta:
    info, tags = c["info"], c.get("tags", [])
    ad = round(100 * info["attack"] / max(info["attack"] + info["magic"], 1))
    eng = [ENGAGE[t] for t in tags if t in ENGAGE] or [4]
    sca = [SCALING[t] for t in tags if t in SCALING] or [6]
    engage = round(min(10, max(0, sum(eng) / len(eng) + (info["defense"] - 5) * 0.3)))
    return (ad, 100 - ad, 0, engage, round(sum(sca) / len(sca)))


def fetch_meta() -> Dict[str, Meta]:
    """{ddragon_id: (ad, ap, true, engage, scaling)}; empty dict if offline."""
    try:
        v = _get(f"{BASE}/api/versions.json")[0]
        data = _get(f"{BASE}/cdn/{v}/data/en_US/champion.json")["data"]
        return {k: estimate(c) for k, c in data.items()}
    except Exception:
        return {}
