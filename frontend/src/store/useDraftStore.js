import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";

function stampDraft(draft, label) {
  return {
    ...draft,
    historyLabel: label,
    cachedAt: new Date().toISOString()
  };
}

export const useDraftStore = create(
  persist(
    (set) => ({
      drafts: [],
      currentDraftId: null,
      savedArticles: [],
      isGenerating: false,
      isSaving: false,
      error: null,
      setGenerating: (isGenerating) => set({ isGenerating }),
      setSaving: (isSaving) => set({ isSaving }),
      setError: (error) => set({ error }),
      clearError: () => set({ error: null }),
      addDraft: (draft, label = "Generated") =>
        set((state) => {
          const stamped = stampDraft(draft, label);
          return {
            drafts: [stamped, ...state.drafts],
            currentDraftId: stamped.draft_id,
            error: null
          };
        }),
      selectDraft: (draftId) => set({ currentDraftId: draftId }),
      updateCurrentDraft: (updates) =>
        set((state) => ({
          drafts: state.drafts.map((draft) =>
            draft.draft_id === state.currentDraftId ? { ...draft, ...updates } : draft
          )
        })),
      setSavedArticles: (savedArticles) => set({ savedArticles }),
      prependSavedArticle: (article) =>
        set((state) => ({ savedArticles: [article, ...state.savedArticles] }))
    }),
    {
      name: "article-studio-drafts",
      storage: createJSONStorage(() => sessionStorage),
      partialize: (state) => ({
        drafts: state.drafts,
        currentDraftId: state.currentDraftId,
        savedArticles: state.savedArticles
      })
    }
  )
);
