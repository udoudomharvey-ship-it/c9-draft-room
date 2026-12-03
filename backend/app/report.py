"""Markdown scouting report generation."""
from . import scouting


def build_report(con, team: str) -> str:
    sides = scouting.side_tendencies(con, team)
    pools = scouting.player_pools(con, team)
    macro = scouting.macro_context(con, team)

    lines = [
        f"# {team} Scouting Report",
        "",
        f"Games in dataset: {sides['blue']['games'] + sides['red']['games']}",
        f"Games with feed data (bans, KDA, macro): {macro['games']}",
        "",
        "## Starters",
        "",
        "| Role | Player | Games | Top champions |",
        "| --- | --- | ---: | --- |",
    ]
    for player in pools:
        top_champions = "; ".join(
            f"{champ['champion']} ({champ['games']} games, {champ['win_rate']}% win rate)"
            for champ in player["pool"][:3]
        ) or "No champion data"
        lines.append(f"| {player['role']} | {player['player']} | {player['games']} | {top_champions} |")

    lines.extend(["", "## Side tendencies", ""])
    for side in ("blue", "red"):
        stats = sides[side]
        picks = ", ".join(f"{p['champion']} ({p['count']})" for p in stats["picks"][:3]) or "None"
        bans = ", ".join(f"{b['champion']} ({b['count']})" for b in stats["bans"][:3]) or "None"
        lines.append(f"- **{side.title()} ({stats['games']} games):** Top picks: {picks}. Top bans: {bans}.")

    routes = macro["jungle_routes"]
    opening = f"{routes[0]['route']} ({routes[0]['count']})" if routes else "No data"
    lines.extend([
        "",
        f"## Macro tendencies (feed data, {macro['games']} games)",
        "",
    ])
    if macro["games"] == 0:
        lines.append("No feed data for this team yet, so macro tendencies are unavailable. Picks, sides, win rates and pools are still shown.")
    else:
        lines.extend([
            f"- Voidgrub-first: {macro['voidgrub_priority'] * 100:.0f}%",
            f"- Dragon-first: {macro['dragon_priority'] * 100:.0f}%",
            f"- Most common jungle opening: {opening}",
        ])
    lines.extend(["", "## Deny first", ""])
    for player in pools:
        champion = player["pool"][0] if player["pool"] else None
        first = f"{champion['champion']} ({champion['games']} games)" if champion else "No champion data"
        lines.append(f"- **{player['role']} — {player['player']}:** {first}")

    return "\n".join(lines) + "\n"