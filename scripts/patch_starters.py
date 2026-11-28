"""Apply the 'one starter per role + top-8 pool' fix to a project that Junie has already edited. Idempotent."""
import os, sys
ROOT = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/c9")


def sub(rel, old, new):
    p = os.path.join(ROOT, rel)
    s = open(p, encoding="utf-8").read()
    if new in s:
        print("already applied:", rel, "|", old[:40]); return
    assert old in s, f"pattern not found in {rel}: {old[:70]}"
    open(p, "w", encoding="utf-8").write(s.replace(old, new, 1)); print("patched:", rel, "|", old[:40])


sub("backend/app/scouting.py",
    '    return sorted(pools.values(), key=lambda x: ROLES.index(x["role"]))',
    '    best = {}  # substitutes and past players are noise for scouting: keep the player with most games per role\n'
    '    for pl in pools.values():\n'
    '        if pl["role"] not in best or pl["games"] > best[pl["role"]]["games"]:\n'
    '            best[pl["role"]] = pl\n'
    '    return [best[r] for r in ROLES if r in best]')

P = "frontend/app/page.tsx"
sub(P, "import { Analysis, Callout, Champ, Scout,", "import { Analysis, Callout, Champ, Player, Scout,")
sub(P, "type Hov = {", "const topPool = (p: Player) => p.pool.slice(0, 8);\ntype Hov = {")
sub(P, "a + p.pool.reduce((b, c) => b + c.games, 0), 0) || 1;", "a + topPool(p).reduce((b, c) => b + c.games, 0), 0) || 1;")
sub(P, "a + p.pool.filter((c) => !draft.locked.includes(c.champion))", "a + topPool(p).filter((c) => !draft.locked.includes(c.champion))")
sub(P, "{pl.pool.map((c, k) => {", "{topPool(pl).map((c, k) => {")
sub(P, "(k * 360) / pl.pool.length", "(k * 360) / topPool(pl).length")
sub(P, "{pl.pool.map((p) => (", "{topPool(pl).map((p) => (")

t = os.path.join(ROOT, "backend/tests/test_scouting.py")
s = open(t, encoding="utf-8").read()
if "one_starter_per_role" not in s:
    s += '''

def test_player_pools_keeps_one_starter_per_role():
    import duckdb
    c = duckdb.connect(":memory:")
    c.execute("CREATE TABLE picks(game_id VARCHAR, team VARCHAR, side VARCHAR, player VARCHAR, champion VARCHAR, role VARCHAR, smite BOOLEAN, kills INT, deaths INT, assists INT, win BOOLEAN, pid VARCHAR)")
    rows = [(f"g{i}", "X", "blue", "Starter", "Jax", "Top", False, 1, 1, 1, True, "p1") for i in range(5)]
    rows.append(("g9", "X", "blue", "Sub", "Ornn", "Top", False, 1, 1, 1, False, "p2"))
    c.executemany("INSERT INTO picks VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    assert [p["player"] for p in scouting.player_pools(c, "X")] == ["Starter"]
'''
    open(t, "w", encoding="utf-8").write(s); print("added test")
