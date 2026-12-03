import { beforeEach, describe, expect, it } from "vitest";
import { initDraft } from "./draft";
import { useDraft } from "./store";

describe("draft store", () => {
  beforeEach(() => useDraft.getState().reset("Bo3"));

  it("advances the draft step for a valid champion", () => {
    useDraft.getState().act("Aatrox");

    expect(useDraft.getState().draft.step).toBe(1);
    expect(useDraft.getState().error).toBeNull();
  });

  it("sets an error without changing the draft for a fearless-locked champion", () => {
    const draft = { ...initDraft(), locked: ["Aatrox"] };
    useDraft.setState({ draft, error: null });

    useDraft.getState().act("Aatrox");

    expect(useDraft.getState().draft).toBe(draft);
    expect(useDraft.getState().error).toMatch(/fearless-locked/);
  });

  it("auto-fills the draft and reports catalog exhaustion", () => {
    const catalog = Array.from({ length: 20 }, (_, i) => `C${i}`);
    useDraft.getState().autoFill(catalog);
    expect(useDraft.getState().draft.step).toBe(20);
    expect(useDraft.getState().error).toBeNull();

    useDraft.getState().reset();
    const draft = useDraft.getState().draft;
    useDraft.getState().autoFill(["C0"]);

    expect(useDraft.getState().draft).toBe(draft);
    expect(useDraft.getState().error).toMatch(/catalog/i);
  });

  it("sets an error when finishing before the draft is complete", () => {
    const draft = useDraft.getState().draft;

    useDraft.getState().finish("blue");

    expect(useDraft.getState().draft).toBe(draft);
    expect(useDraft.getState().error).toMatch(/finish the draft first/i);
  });

  it("resets the draft to its initial state and clears the error", () => {
    useDraft.getState().act("Aatrox");
    useDraft.getState().act("Aatrox");

    useDraft.getState().reset();

    expect(useDraft.getState().draft).toEqual(initDraft());
    expect(useDraft.getState().error).toBeNull();
  });

  it("changes the format when resetting with an explicit format", () => {
    useDraft.getState().act("Aatrox");
    useDraft.getState().act("Aatrox");

    useDraft.getState().reset("Bo5");

    expect(useDraft.getState().draft).toEqual(initDraft("Bo5"));
    expect(useDraft.getState().error).toBeNull();
  });
});