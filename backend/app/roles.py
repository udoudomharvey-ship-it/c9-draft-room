"""Role inference from champion + telemetry (smite => Jungle). GRID rows carry no role."""
from typing import Dict, List
from .champs import CHAMPS, ROLES


def infer_roles(players: List[Dict]) -> List[str]:
    roles: List[str] = [""] * len(players)
    free = list(ROLES)
    for i, p in enumerate(players):  # telemetry first: smite owner is the jungler
        if p.get("smite") and "Jungle" in free:
            roles[i] = "Jungle"
            free.remove("Jungle")
    for i, p in enumerate(players):  # then champion's primary role
        if roles[i]:
            continue
        r = CHAMPS.get(p["champion"], ("",))[0]
        if r in free:
            roles[i] = r
            free.remove(r)
    for i in range(len(players)):  # leftovers fill remaining slots
        if not roles[i]:
            roles[i] = free.pop(0)
    return roles
