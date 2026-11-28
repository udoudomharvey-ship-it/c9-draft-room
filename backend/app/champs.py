"""Static champion metadata: role, damage split (ad/ap/true, sums to 100), engage 0-10, scaling 0-10.
Keys are Data Dragon champion ids so icons resolve directly."""
from typing import Dict, Tuple

ROLES = ["Top", "Jungle", "Mid", "ADC", "Support"]
Meta = Tuple[str, int, int, int, int, int]  # role, ad, ap, true, engage, scaling
CHAMPS: Dict[str, Meta] = {
    "Aatrox": ("Top", 85, 5, 10, 6, 6), "Jax": ("Top", 70, 25, 5, 6, 9), "Ornn": ("Top", 35, 60, 5, 9, 6),
    "Gnar": ("Top", 65, 30, 5, 8, 5), "KSante": ("Top", 60, 35, 5, 8, 7),
    "Sejuani": ("Jungle", 30, 65, 5, 9, 5), "Viego": ("Jungle", 80, 15, 5, 6, 7), "LeeSin": ("Jungle", 85, 10, 5, 7, 4),
    "Vi": ("Jungle", 75, 20, 5, 9, 5), "Maokai": ("Jungle", 15, 80, 5, 8, 6),
    "Azir": ("Mid", 10, 85, 5, 5, 9), "Orianna": ("Mid", 5, 95, 0, 8, 7), "Syndra": ("Mid", 5, 90, 5, 3, 7),
    "Ahri": ("Mid", 5, 95, 0, 5, 5), "Taliyah": ("Mid", 5, 95, 0, 4, 6),
    "Jinx": ("ADC", 90, 5, 5, 2, 9), "Kaisa": ("ADC", 55, 45, 0, 3, 8), "Ezreal": ("ADC", 60, 40, 0, 0, 7),
    "Varus": ("ADC", 60, 40, 0, 5, 6), "Xayah": ("ADC", 95, 0, 5, 4, 7),
    "Rell": ("Support", 40, 55, 5, 10, 5), "Nautilus": ("Support", 20, 70, 10, 10, 4), "Lulu": ("Support", 0, 95, 5, 3, 8),
    "Rakan": ("Support", 10, 85, 5, 9, 3), "Alistar": ("Support", 20, 75, 5, 10, 4),
}
