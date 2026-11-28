import { create } from "zustand";
import { DraftState, Format, Side, applyAction, finishGame, initDraft } from "./draft";

interface DraftStore {
  draft: DraftState; error: string | null;
  act: (champion: string) => void; finish: (winner: Side) => void; reset: (f?: Format) => void;
}
export const useDraft = create<DraftStore>((set, get) => ({
  draft: initDraft(), error: null,
  act: (c) => { try { set({ draft: applyAction(get().draft, c), error: null }); } catch (e) { set({ error: (e as Error).message }); } },
  finish: (w) => { try { set({ draft: finishGame(get().draft, w), error: null }); } catch (e) { set({ error: (e as Error).message }); } },
  reset: (f) => set({ draft: initDraft(f ?? get().draft.format), error: null }),
}));
