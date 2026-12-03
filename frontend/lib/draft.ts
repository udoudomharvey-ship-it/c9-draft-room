/** Pure Fearless Draft state machine (no React/Zustand) so it is trivially testable. */
export type Side = "blue" | "red";
export type Team = "A" | "B";
export type Format = "Bo3" | "Bo5";
export interface Step { side: Side; type: "ban" | "pick" }

const seq = (sides: string, type: Step["type"]): Step[] =>
  [...sides].map((c): Step => ({ side: c === "B" ? "blue" : "red", type }));
/** Ban1 BRBRBR, Pick1 BRRBBR, Ban2 RBRB, Pick2 RBBR (20 steps). */
export const PHASES: Step[] = [...seq("BRBRBR", "ban"), ...seq("BRRBBR", "pick"), ...seq("RBRB", "ban"), ...seq("RBBR", "pick")];

export interface GameRecord { gameNo: number; blueTeam: Team; picks: Record<Side, string[]>; bans: Record<Side, string[]>; winner: Team }
export interface DraftState {
  format: Format; gameNo: number; blueTeam: Team; step: number;
  picks: Record<Side, string[]>; bans: Record<Side, string[]>;
  wins: Record<Team, number>; history: GameRecord[]; locked: string[];
}
export class DraftError extends Error {}

const empty = (): Record<Side, string[]> => ({ blue: [], red: [] });
const other = (t: Team): Team => (t === "A" ? "B" : "A");
export const winsNeeded = (f: Format): number => (f === "Bo3" ? 2 : 3);
export const initDraft = (format: Format = "Bo3"): DraftState =>
  ({ format, gameNo: 1, blueTeam: "A", step: 0, picks: empty(), bans: empty(), wins: { A: 0, B: 0 }, history: [], locked: [] });
export const isDraftComplete = (s: DraftState): boolean => s.step >= PHASES.length;
export const isSeriesOver = (s: DraftState): boolean => s.wins.A >= winsNeeded(s.format) || s.wins.B >= winsNeeded(s.format);
export const currentStep = (s: DraftState): Step | null => (isDraftComplete(s) ? null : PHASES[s.step]);
export const unavailable = (s: DraftState): Set<string> =>
  new Set([...s.locked, ...s.picks.blue, ...s.picks.red, ...s.bans.blue, ...s.bans.red]);

const seededCatalog = (s: DraftState, catalog: string[]): string[] => {
  const seedText = JSON.stringify([s.gameNo, s.step, s.blueTeam, s.locked, s.picks, s.bans, catalog]);
  let seed = 2166136261;
  for (const char of seedText) seed = Math.imul(seed ^ char.charCodeAt(0), 16777619) >>> 0;
  const random = () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 0x100000000;
  };
  const order = [...catalog];
  for (let i = order.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [order[i], order[j]] = [order[j], order[i]];
  }
  return order;
};

export function applyAction(s: DraftState, champion: string): DraftState {
  if (isSeriesOver(s)) throw new DraftError("Series is over");
  const step = currentStep(s);
  if (!step) throw new DraftError("Draft complete - record the game result");
  if (s.locked.includes(champion)) throw new DraftError(`${champion} is fearless-locked`);
  if (unavailable(s).has(champion)) throw new DraftError(`${champion} is already used this game`);
  const side = step.side;
  return step.type === "ban"
    ? { ...s, step: s.step + 1, bans: { ...s.bans, [side]: [...s.bans[side], champion] } }
    : { ...s, step: s.step + 1, picks: { ...s.picks, [side]: [...s.picks[side], champion] } };
}

export function autoFill(s: DraftState, catalog: string[], prefer: string[] = []): DraftState {
  if (isDraftComplete(s) || isSeriesOver(s)) return s;

  const order = seededCatalog(s, catalog);
  let draft = s;
  while (!isDraftComplete(draft) && !isSeriesOver(draft)) {
    const step = currentStep(draft);
    if (!step) break;
    const used = unavailable(draft);
    const preferred = step.type === "ban" ? prefer.find((champion) => !used.has(champion)) : undefined;
    const champion = preferred ?? order.find((candidate) => !used.has(candidate));
    if (champion === undefined) throw new DraftError("Champion catalog is exhausted");
    draft = applyAction(draft, champion);
  }
  return draft;
}

/** Records the result; every champion PICKED (not banned) by either team becomes locked for later games. */
export function finishGame(s: DraftState, winnerSide: Side): DraftState {
  if (isSeriesOver(s)) throw new DraftError("Series is over");
  if (!isDraftComplete(s)) throw new DraftError("Finish the draft first");
  const winner: Team = winnerSide === "blue" ? s.blueTeam : other(s.blueTeam);
  const rec: GameRecord = { gameNo: s.gameNo, blueTeam: s.blueTeam, picks: s.picks, bans: s.bans, winner };
  return {
    ...s, gameNo: s.gameNo + 1, blueTeam: other(s.blueTeam), step: 0, picks: empty(), bans: empty(),
    wins: { ...s.wins, [winner]: s.wins[winner] + 1 }, history: [...s.history, rec],
    locked: [...s.locked, ...s.picks.blue, ...s.picks.red],
  };
}

/** Remaining viable champions for a player pool. */
export const viablePool = <T extends { champion: string }>(pool: T[], s: DraftState): T[] =>
  pool.filter((p) => !unavailable(s).has(p.champion));
