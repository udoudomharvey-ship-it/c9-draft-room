"""DuckDB schema + deterministic sample-data seeding (GRID-shaped: games, picks, bans, macro, wards)."""
import os
import random
from pathlib import Path
from typing import Optional
import duckdb
from .champs import CHAMPS, ROLES
from .roles import infer_roles

DB_PATH = Path(os.environ.get("C9_DB") or Path(__file__).resolve().parent.parent / "data" / "scout.duckdb")
TEAMS = {t: [f"{t}_{r}" for r in ROLES] for t in ("C9", "T1", "G2", "FLY", "TL")}
ROUTES = ["Red buff -> Top gank", "Blue buff -> Mid gank", "Scuttle -> Bot dive", "Full clear -> Grubs", "Invade -> Raptors"]


def seed(con: duckdb.DuckDBPyConnection, n_series: int = 40, rng_seed: int = 7) -> None:
    rng = random.Random(rng_seed)
    con.execute("CREATE TABLE games(game_id INT, series_id INT, game_no INT, blue VARCHAR, red VARCHAR, winner VARCHAR)")
    con.execute("CREATE TABLE picks(game_id INT, team VARCHAR, side VARCHAR, player VARCHAR, champion VARCHAR, role VARCHAR, smite BOOLEAN, kills INT, deaths INT, assists INT, win BOOLEAN)")
    con.execute("CREATE TABLE bans(game_id INT, team VARCHAR, side VARCHAR, champion VARCHAR)")
    con.execute("CREATE TABLE macro(game_id INT, team VARCHAR, side VARCHAR, first_route VARCHAR, voidgrub_first BOOLEAN, dragon_first BOOLEAN)")
    con.execute("CREATE TABLE wards(team VARCHAR, cell_x INT, cell_y INT, n INT)")
    pools = {t: {r: rng.sample([c for c, v in CHAMPS.items() if v[0] == r], 4) for r in ROLES} for t in TEAMS}
    grub_bias = {t: rng.uniform(0.3, 0.8) for t in TEAMS}
    gid = 0
    for s in range(1, n_series + 1):
        a, b = rng.sample(list(TEAMS), 2)
        for g in range(rng.choice([2, 3])):
            gid += 1
            blue, red = (a, b) if g % 2 == 0 else (b, a)
            winner = rng.choice([blue, red])
            con.execute("INSERT INTO games VALUES (?,?,?,?,?,?)", [gid, s, g + 1, blue, red, winner])
            used = set()
            for team, side in ((blue, "blue"), (red, "red")):
                players = []
                for idx, r in enumerate(ROLES):
                    opts = [c for c in pools[team][r] if c not in used] or [c for c, v in CHAMPS.items() if v[0] == r and c not in used]
                    champ = rng.choices(opts, weights=[4, 3, 2, 1][: len(opts)])[0]
                    used.add(champ)
                    players.append({"player": TEAMS[team][idx], "champion": champ, "smite": r == "Jungle"})
                win = team == winner
                for p, role in zip(players, infer_roles(players)):
                    k, d, ast = (rng.randint(1, 8), rng.randint(0, 4), rng.randint(2, 12)) if win else (rng.randint(0, 5), rng.randint(2, 8), rng.randint(1, 8))
                    con.execute("INSERT INTO picks VALUES (?,?,?,?,?,?,?,?,?,?,?)", [gid, team, side, p["player"], p["champion"], role, p["smite"], k, d, ast, win])
                gf = rng.random() < grub_bias[team]
                con.execute("INSERT INTO macro VALUES (?,?,?,?,?,?)", [gid, team, side, rng.choice(ROUTES), gf, rng.random() < (0.35 if gf else 0.65)])
            bans = rng.sample([c for c in CHAMPS if c not in used], 10)
            for i, (team, side) in enumerate(((blue, "blue"), (red, "red"))):
                for c in bans[i * 5:(i + 1) * 5]:
                    con.execute("INSERT INTO bans VALUES (?,?,?,?)", [gid, team, side, c])
    for t in TEAMS:
        for x in range(8):
            for y in range(8):
                near = min((x - 2) ** 2 + (y - 2) ** 2, (x - 5) ** 2 + (y - 5) ** 2) <= 2
                con.execute("INSERT INTO wards VALUES (?,?,?,?)", [t, x, y, rng.randint(0, 5) + (12 if near else 0)])


def memory_con() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(":memory:")
    seed(con)
    return con


def get_con(path: Optional[Path] = None) -> duckdb.DuckDBPyConnection:
    p = path or DB_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(p))
    if not con.execute("SELECT count(*) FROM information_schema.tables WHERE table_name='games'").fetchone()[0]:
        seed(con)
    return con


if __name__ == "__main__":
    get_con().close()
    print(f"Seeded {DB_PATH}")
