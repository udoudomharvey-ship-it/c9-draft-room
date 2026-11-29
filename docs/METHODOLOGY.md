# Methodology (Category 2: LoL Macro Scouting & Draft Management)

**Problem.** In Fearless draft every champion picked in a series is locked for both teams for the rest of the series, so an opponent's usable pool shrinks game by game. Scouting reports are static lists; coaches need to see how the pool collapses as the draft unfolds.

**Data.** GRID's LoL starter data. The metadata tables (games, rosters) give picks, sides, winners and player pools for 44 teams across 1,697 games. The event feeds give bans, per-player KDA, objective kills and player positions for the series that are parsed (Cloud9's 53 series by default). Everything is loaded into a local DuckDB file kept outside the repository; the repo ships a deterministic sample dataset so it runs offline.

**Role inference.** GRID's roster order is not lane order (a first attempt using order agreed with known champions only 59% of the time). Instead each player's role is learned from the champions they play, then every team-game is assigned five distinct roles by maximising fit; champion roles are re-learned from the result over several passes. Agreement with known champions rose to 98%.

**Macro signals.** Voidgrub-first and Dragon-first rates and the scuttle opening (top or bot first) come from objective events; the positioning map bins player positions at objective kills. The feeds contain no ward events, so ward heatmaps are not claimed.

**Draft engine.** A pure TypeScript state machine (20 steps: ban 6, pick 6, ban 4, pick 4) with Fearless locking, Bo3/Bo5 series tracking and side swaps, covered by unit tests, wrapped by a Zustand store.

**Decision support.** AD/AP/true damage split, engage and scaling profile, an estimated draft edge, and "How to win" callouts that fire as locks remove champions from each opposing player's pool. Damage/engage/scaling values are estimates derived from Riot Data Dragon metadata (hand-set for 25 common champions); the draft edge is a heuristic, not a trained model.

**The Pool Orrery.** Each opposing starter is a ring, each champion a planet sized by games played and outlined by win rate. Locked champions fall into a central vault and the remaining-pool percentage drops, turning Fearless pressure into something a coach can see at a glance.

**Verification.** 17 backend tests (role inference, aggregation, analyzer, loader on a fake fixture, failure safety) and 6 frontend state-machine tests, plus a strict TypeScript check.
