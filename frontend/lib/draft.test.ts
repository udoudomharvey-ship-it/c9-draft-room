import { describe, expect, it } from "vitest";
import { PHASES, applyAction, finishGame, initDraft, isDraftComplete, isSeriesOver, viablePool, DraftState } from "./draft";

const CH = Array.from({ length: 60 }, (_, i) => `C${i}`);
const fullDraft = (s: DraftState, from = 0): DraftState => PHASES.reduce((acc, _, i) => applyAction(acc, CH[from + i]), s);

describe("fearless draft", () => {
  it("has 20 steps starting with a blue ban", () => {
    expect(PHASES).toHaveLength(20);
    expect(PHASES[0]).toEqual({ side: "blue", type: "ban" });
    expect(PHASES.filter((p) => p.type === "pick")).toHaveLength(10);
  });
  it("rejects duplicates within a game", () => {
    const s = applyAction(initDraft(), "C0");
    expect(() => applyAction(s, "C0")).toThrow();
  });
  it("cannot finish before the draft completes", () => {
    expect(() => finishGame(initDraft(), "blue")).toThrow();
  });
  it("locks picks (not bans) for both teams in later games", () => {
    let s = fullDraft(initDraft());
    expect(isDraftComplete(s)).toBe(true);
    const picked = [...s.picks.blue, ...s.picks.red];
    const banned = [...s.bans.blue, ...s.bans.red];
    s = finishGame(s, "blue");
    expect(s.locked.sort()).toEqual(picked.sort());
    expect(() => applyAction(s, picked[0])).toThrow(/fearless/);
    expect(applyAction(s, banned[0]).step).toBe(1);
    expect(s.blueTeam).toBe("B");
  });
  it("ends a Bo3 at two wins and tracks wins by team across side swaps", () => {
    let s = finishGame(fullDraft(initDraft()), "blue"); // A wins (A was blue)
    s = finishGame(fullDraft(s, 20), "red"); // blue is B, so red = A wins
    expect(s.wins).toEqual({ A: 2, B: 0 });
    expect(isSeriesOver(s)).toBe(true);
    expect(() => applyAction(s, "C59")).toThrow();
  });
  it("shrinks viable pools", () => {
    const s = applyAction(initDraft(), "C0");
    expect(viablePool([{ champion: "C0" }, { champion: "C1" }], s)).toEqual([{ champion: "C1" }]);
  });
});
