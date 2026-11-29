export interface Champ { id: string; role: string; ad: number; ap: number; true: number; engage: number; scaling: number }
export interface PoolEntry { champion: string; games: number; wins: number; win_rate: number; kda: number }
export interface Player { player: string; role: string; games: number; pool: PoolEntry[] }
export interface SideStats { games: number; picks: { champion: string; count: number }[]; bans: { champion: string; count: number }[] }
export interface Scout {
  team: string; sides: Record<"blue" | "red", SideStats>; pools: Player[];
  macro: { games: number; jungle_routes: { route: string; count: number }[]; voidgrub_priority: number; dragon_priority: number; ward_heatmap: { x: number; y: number; n: number }[] };
}
export interface Callout { severity: "critical" | "warning" | "info"; player: string; message: string }
export interface ForecastPlayer {
  player: string; role: string; champions: PoolEntry[]; available_games: number; games: number; available_pct: number;
  risk: "critical" | "high" | "medium" | "low";
}
export interface Analysis { profile: Record<"ad" | "ap" | "true" | "engage" | "scaling", number>; win_rate_delta: number; predicted_win_rate: number; warnings: string[]; note: string }

async function j<T>(url: string, init?: RequestInit): Promise<T> {
  const r = await fetch(url, init);
  if (!r.ok) throw new Error(`${url} -> ${r.status}`);
  return r.json() as Promise<T>;
}
export const getTeams = () => j<string[]>("/api/teams");
export const getChamps = () => j<Champ[]>("/api/champions");
export const getScout = (t: string) => j<Scout>(`/api/scout/${t}`);
export const getHowToWin = (t: string, locked: string[]) => j<Callout[]>(`/api/howtowin/${t}?locked=${locked.join(",")}`);
export const getFearlessForecast = (t: string, locked: string[]) => j<ForecastPlayer[]>(`/api/forecast/${t}?locked=${locked.join(",")}`);
export const analyze = (picks: string[], enemy: string[]) =>
  j<Analysis>("/api/analyze", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ picks, enemy }) });
