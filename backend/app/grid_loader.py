"""Load real GRID League of Legends data into DuckDB (same tables the API already reads).
The data and the resulting DB stay OUTSIDE the project repo: the hackathon licence forbids committing them.

  python -m app.grid_loader ~/stl-hackathon-2026-grid-starter --list-files   # feed files to fetch
  python -m app.grid_loader ~/stl-hackathon-2026-grid-starter                # build ~/c9-data/grid.duckdb
Scope: --scope "Cloud9,LYON" (team-name substrings) or "all". Feeds give KDA, bans and objective data;
rosters/games CSVs alone give picks, sides, win rates and pools for every team."""
import argparse, csv, json, os, re, tempfile
from collections import Counter, defaultdict
from itertools import permutations
from pathlib import Path
import duckdb
from .champs import CHAMPS, ROLES
from .ddragon import fetch_meta

try:
    from compression import zstd  # Python 3.14+
except ImportError:
    import zstandard as zstd  # pip install zstandard

DEFAULT_DB = Path.home() / "c9-data" / "grid.duckdb"
KEEP_APOS = {"K'Sante", "Kog'Maw", "Rek'Sai"}
SPECIAL = {"Wukong": "MonkeyKing", "Nunu & Willump": "Nunu", "Renata Glasc": "Renata", "LeBlanc": "Leblanc"}


def ddragon_id(name: str) -> str:
    if name in SPECIAL:
        return SPECIAL[name]
    if name not in KEEP_APOS:
        name = re.sub(r"'(\w)", lambda m: m.group(1).lower(), name)
    return re.sub(r"[^A-Za-z0-9]", "", name)


def infer_roles_by_player(prow):
    """Roster order is NOT lane order. Learn each player's role from the champions they play,
    then give every team-game five distinct roles; champion roles are re-learned from the result."""
    groups = defaultdict(list)
    for i, r in enumerate(prow):
        groups[(r[0], r[1])].append(i)
    dist = {c: {m[0]: 1.0} for c, m in CHAMPS.items()}
    assign = {}
    for _ in range(4):
        score = defaultdict(lambda: dict.fromkeys(ROLES, 0.0))
        for r in prow:
            for role, w in dist.get(r[4], {}).items():
                score[r[11]][role] += w
        pr = {}
        for pid, sc in score.items():
            tot = sum(sc.values())
            pr[pid] = {k: v / tot for k, v in sc.items()} if tot else dict.fromkeys(ROLES, 0.2)
        assign = {}
        for idx in groups.values():
            if len(idx) != 5:
                continue
            best = max(permutations(ROLES), key=lambda perm: sum(pr.get(prow[i][11], dict.fromkeys(ROLES, 0.2))[perm[j]] for j, i in enumerate(idx)))
            for j, i in enumerate(idx):
                assign[i] = best[j]
        cnt = defaultdict(Counter)
        for i, role in assign.items():
            cnt[prow[i][4]][role] += 1
        for c, m in CHAMPS.items():
            cnt[c][m[0]] += 3  # keep known champions anchored to their primary role
        dist = {c: {k: v / sum(cc.values()) for k, v in cc.items()} for c, cc in cnt.items()}
    return [r[:5] + (assign[i], assign[i] == "Jungle") + r[7:] for i, r in enumerate(prow)]


def parse_feed(path):
    """Returns (stats, bans, sides, objectives) from one series feed."""
    last, objs = None, []
    with zstd.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            for e in json.loads(line)["events"]:
                ss = e.get("seriesState")
                if ss:
                    last = ss
                t = e["type"]
                if not (t.startswith("player-completed-slay") and ss):
                    continue
                cur = (ss.get("games") or [None])[-1]
                tid = str((e["actor"].get("state") or {}).get("teamId") or "")
                tm = next((x for x in (cur or {}).get("teams", []) if str(x.get("id")) == tid), None)
                if tm is None:
                    continue
                pts = [(q["x"], q["y"]) for q in ((p.get("position") or {}) for p in tm.get("players", [])) if "x" in q and "y" in q]
                objs.append((cur["id"], tm["id"], t.replace("player-completed-", ""), pts))
    stats, bans, sides = {}, [], {}
    for g in (last or {}).get("games", []):
        for tm in g.get("teams", []):
            sides[(g["id"], tm["id"])] = tm.get("side")
            for p in tm.get("players", []):
                stats[(g["id"], p["id"])] = (p.get("kills"), p.get("deaths"), p.get("killAssistsGiven"))
        for d in g.get("draftActions", []):
            if d.get("type") == "ban":
                bans.append((g["id"], d["drafter"]["id"], d["draftable"]["name"]))
    return stats, bans, sides, objs


def _populate_database(con, R, want, games, names, ros, a):
    con.execute("CREATE TABLE games(game_id VARCHAR, series_id VARCHAR, game_no INT, blue VARCHAR, red VARCHAR, winner VARCHAR)")
    con.execute("CREATE TABLE picks(game_id VARCHAR, team VARCHAR, side VARCHAR, player VARCHAR, champion VARCHAR, role VARCHAR, smite BOOLEAN, kills INT, deaths INT, assists INT, win BOOLEAN, pid VARCHAR)")
    con.execute("CREATE TABLE bans(game_id VARCHAR, team VARCHAR, side VARCHAR, champion VARCHAR)")
    con.execute("CREATE TABLE macro(game_id VARCHAR, team VARCHAR, side VARCHAR, first_route VARCHAR, voidgrub_first BOOLEAN, dragon_first BOOLEAN)")
    con.execute("CREATE TABLE wards(team VARCHAR, cell_x INT, cell_y INT, n INT)")
    con.execute("CREATE TABLE champions(id VARCHAR, name VARCHAR, role VARCHAR, ad INT, ap INT, true_dmg INT, engage INT, scaling INT)")

    grows = []
    for gid, g in games.items():
        blue, red = (g["team1_name"], g["team2_name"]) if g["team1_side"] == "blue" else (g["team2_name"], g["team1_name"])
        grows.append((gid, g["series_id"], int(g["game_number"]), blue, red, names[g["winner_team_id"]]))
    con.executemany("INSERT INTO games VALUES (?,?,?,?,?,?)", grows)

    prow, skipped = [], 0
    for (gid, tid), rows in ros.items():
        if len(rows) != 5:
            skipped += 1
            continue
        win = tid == games[gid]["winner_team_id"]
        for r in rows:
            prow.append((gid, names[tid], r["side"], r["player_name"].strip(), ddragon_id(r["character_name"]), "", False, None, None, None, win, r["player_id"]))
    prow = infer_roles_by_player(prow)
    agree, roles_by_champ = Counter(), defaultdict(Counter)
    for r in prow:
        roles_by_champ[r[4]][r[5]] += 1
        if r[4] in CHAMPS:
            agree["match" if CHAMPS[r[4]][0] == r[5] else "miss"] += 1
    con.executemany("INSERT INTO picks VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", prow)
    meta = {} if a.no_ddragon else fetch_meta()
    crow, missing = [], 0
    for c in sorted(set(roles_by_champ) | set(meta)):
        champion_meta = meta.get(c)
        if c in CHAMPS:
            vals = CHAMPS[c][1:]
            role = roles_by_champ[c].most_common(1)[0][0] if c in roles_by_champ else champion_meta[5]
        elif champion_meta:
            vals = champion_meta[:5]
            role = roles_by_champ[c].most_common(1)[0][0] if c in roles_by_champ else champion_meta[5]
        else:
            role = roles_by_champ[c].most_common(1)[0][0]
            vals = (0, 0, 0, 0, 0)
            missing += 1
        crow.append((c, c, role, *vals))
    con.executemany("INSERT INTO champions VALUES (?,?,?,?,?,?,?,?)", crow)

    n_feed = n_stats = n_bans = n_macro = 0
    heat = defaultdict(Counter)
    for s in want:
        p = R / s["file"]
        if not p.exists() or not any(g["series_id"] == s["series_id"] for g in games.values()):
            continue
        n_feed += 1
        if n_feed % 10 == 0:
            print(f"  parsed {n_feed}/{len(want)} feeds", flush=True)
        stats, bans, sides, objs = parse_feed(p)
        n_stats += len(stats)
        con.executemany("UPDATE picks SET kills=?, deaths=?, assists=? WHERE game_id=? AND pid=?",
                        [(k, d, a_, gid, pid) for (gid, pid), (k, d, a_) in stats.items()])
        for gid, tid, champ in bans:
            if gid in games and tid in names:
                con.execute("INSERT INTO bans VALUES (?,?,?,?)", [gid, names[tid], sides.get((gid, tid)), ddragon_id(champ)])
                n_bans += 1
        per = defaultdict(list)
        for gid, tid, typ, pts in objs:
            per[gid].append((tid, typ))
            for x, y in pts:
                heat[names.get(tid, tid)][(min(7, max(0, int(x / 15000 * 8))), 7 - min(7, max(0, int(y / 15000 * 8))))] += 1
        for (gid, tid), side in sides.items():
            if gid not in games:
                continue
            ev = per.get(gid, [])
            grub = next((t for t, ty in ev if "VoidGrub" in ty), None)
            drag = next((t for t, ty in ev if ty.endswith(("Drake", "Dragon"))), None)
            crab = next((ty for t, ty in ev if t == tid and "RiftScuttler" in ty), None)
            route = "Top scuttle first" if crab and crab.endswith("Top") else "Bot scuttle first" if crab else "No early scuttle"
            con.execute("INSERT INTO macro VALUES (?,?,?,?,?,?)", [gid, names[tid], side, route, grub == tid, drag == tid])
            n_macro += 1
    for team in {r[1] for r in prow}:
        for x in range(8):
            for y in range(8):
                con.execute("INSERT INTO wards VALUES (?,?,?,?)", [team, x, y, heat[team][(x, y)]])

    print(f"DB: {a.db}\ngames={len(grows)} pick rows={len(prow)} (skipped {skipped} rosters without 5 players)")
    tot = sum(agree.values())
    print(f"role inference vs known champions: {agree['match']}/{tot} agree" + (f" ({100 * agree['match'] // tot}%)" if tot else ""))
    print(f"feeds parsed={n_feed} player-stat rows={n_stats} bans={n_bans} macro rows={n_macro} "
          f"objective positions={sum(sum(c.values()) for c in heat.values())}")
    print(f"champions={len(crow)} without damage metadata={missing}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--db", default=os.environ.get("C9_DB", str(DEFAULT_DB)))
    ap.add_argument("--scope", default="Cloud9")
    ap.add_argument("--list-files", action="store_true")
    ap.add_argument("--no-ddragon", action="store_true", help="skip the Data Dragon metadata download")
    a = ap.parse_args()
    R = Path(a.repo).expanduser()
    series = list(csv.DictReader(open(R / "lol" / "series.csv", encoding="utf-8")))
    keys = [k.strip().lower() for k in a.scope.split(",")]
    want = [r for r in series if a.scope == "all" or any(k in r["teams"].lower() for k in keys)]
    if a.list_files:
        for r in want:
            print("/" + r["file"])
        return

    games = {r["game_id"]: r for r in csv.DictReader(open(R / "meta" / "games.csv", encoding="utf-8"))
             if r["title"] == "lol" and r["winner_team_id"] and r["session_valid"] == "True"}
    names = {}
    for g in games.values():
        names[g["team1_id"]], names[g["team2_id"]] = g["team1_name"], g["team2_name"]
    ros = defaultdict(list)
    for r in csv.DictReader(open(R / "meta" / "rosters.csv", encoding="utf-8")):
        if r["title"] == "lol" and r["participation_status"] == "active" and r["game_id"] in games:
            ros[(r["game_id"], r["team_id"])].append(r)

    target_db = Path(a.db)
    target_db.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_db = tempfile.mkstemp(prefix=f".{target_db.name}.", suffix=".tmp", dir=target_db.parent)
    try:
        os.close(fd)
        Path(temp_db).unlink()
        con = duckdb.connect(temp_db)
        try:
            _populate_database(con, R, want, games, names, ros, a)
        finally:
            con.close()
        os.replace(temp_db, target_db)
    except BaseException:
        Path(temp_db).unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    main()
