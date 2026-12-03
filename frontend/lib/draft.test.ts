import { describe, expect, it } from "vitest";
import { DraftError, DraftState, PHASES, applyAction, autoFill, finishGame, initDraft, isDraftComplete, isSeriesOver, viablePool } from "./draft";

const CH = Array.from({ length: 100 }, (_, i) => `C${i}`);
const fullDraft = (s: DraftState, from = 0): DraftState => PHASES.reduce((acc, _, i) => applyAction(acc, CH[from + i]), s);
const finishForTeam = (s: DraftState, winner: "A" | "B", from: number): DraftState => {
  const complete = fullDraft(s, from);
  return finishGame(complete, complete.blueTeam === winner ? "blue" : "red");
};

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
  it("auto-fills a fresh draft with ten picks, ten bans, and no duplicates", () => {
    const first = autoFill(initDraft(), CH);
    const second = autoFill(initDraft(), CH);
    const champions = [...first.picks.blue, ...first.picks.red, ...first.bans.blue, ...first.bans.red];

    expect(isDraftComplete(first)).toBe(true);
    expect(first.picks.blue.length + first.picks.red.length).toBe(10);
    expect(first.bans.blue.length + first.bans.red.length).toBe(10);
    expect(new Set(champions).size).toBe(20);
    expect(second).toEqual(first);
  });
  it("respects fearless locks when auto-filling game two", () => {
    const firstGame = autoFill(initDraft(), CH);
    const secondGame = autoFill(finishGame(firstGame, "blue"), CH);
    const champions = [...secondGame.picks.blue, ...secondGame.picks.red, ...secondGame.bans.blue, ...secondGame.bans.red];

    expect(isDraftComplete(secondGame)).toBe(true);
    expect(champions.some((champion) => firstGame.locked.includes(champion))).toBe(false);
    expect(new Set(champions).size).toBe(20);
  });
  it("continues auto-filling from a half-finished draft", () => {
    const partial = applyAction(initDraft(), "C0");
    const complete = autoFill(partial, CH);
    const champions = [...complete.picks.blue, ...complete.picks.red, ...complete.bans.blue, ...complete.bans.red];

    expect(isDraftComplete(complete)).toBe(true);
    expect(champions).toContain("C0");
    expect(new Set(champions).size).toBe(20);
  });
  it("uses the first available preferred champion for a ban", () => {
    const partial = applyAction(initDraft(), "C0");

    expect(autoFill(partial, CH, ["C0", "C1"]).bans.red[0]).toBe("C1");
  });
  it("is a no-op when the draft is complete or the series is over", () => {
    const complete = autoFill(initDraft(), CH);
    let over = finishGame(complete, "blue");
    over = finishGame(autoFill(over, CH), "red");

    expect(autoFill(complete, CH)).toBe(complete);
    expect(isSeriesOver(over)).toBe(true);
    expect(autoFill(over, CH)).toBe(over);
  });
  it("throws a DraftError when the catalog runs out", () => {
    expect(() => autoFill(initDraft(), ["C0"])).toThrow(DraftError);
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
  it("ends a Bo5 after team A earns its third win in a 3-1 series", () => {
    let s = initDraft("Bo5");
    s = finishForTeam(s, "A", 0);
    s = finishForTeam(s, "B", 20);
    s = finishForTeam(s, "A", 40);
    expect(isSeriesOver(s)).toBe(false);

    s = finishForTeam(s, "A", 60);

    expect(s.wins).toEqual({ A: 3, B: 1 });
    expect(s.history).toHaveLength(4);
    expect(isSeriesOver(s)).toBe(true);
    expect(() => applyAction(s, "C99")).toThrow(/series is over/i);
  });
  it("locks ten unique picks per Bo5 game and alternates blue team", () => {
    let s = initDraft("Bo5");
    const winners: ("A" | "B")[] = ["A", "B", "A", "B", "A"];

    winners.forEach((winner, i) => {
      expect(s.blueTeam).toBe(i % 2 === 0 ? "A" : "B");
      s = finishForTeam(s, winner, i * PHASES.length);
      expect(s.locked).toHaveLength((i + 1) * 10);
      expect(new Set(s.locked).size).toBe(s.locked.length);
    });

    expect(s.history.map((game) => game.blueTeam)).toEqual(["A", "B", "A", "B", "A"]);
  });
  it("shrinks viable pools", () => {
    const s = applyAction(initDraft(), "C0");
    expect(viablePool([{ champion: "C0" }, { champion: "C1" }], s)).toEqual([{ champion: "C1" }]);
  });
});
