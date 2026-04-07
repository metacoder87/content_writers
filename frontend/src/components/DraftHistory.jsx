function formatTimestamp(value) {
  return new Date(value).toLocaleString([], {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit"
  });
}

export default function DraftHistory({ drafts, currentDraftId, onSelect }) {
  return (
    <section className="rounded-[28px] border border-stone-200 bg-[rgba(255,253,250,0.92)] p-5 shadow-panel">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.28em] text-stone-500">
            Draft History
          </p>
          <h2 className="mt-2 text-xl text-slate-900">Session cache</h2>
        </div>
        <span className="rounded-full bg-stone-100 px-3 py-1 text-xs font-medium text-stone-600">
          {drafts.length}
        </span>
      </div>

      {drafts.length === 0 ? (
        <p className="text-sm leading-7 text-slate-500">
          Generate a draft and each version will appear here for quick rollback.
        </p>
      ) : (
        <div className="space-y-3">
          {drafts.map((draft) => {
            const isActive = draft.draft_id === currentDraftId;
            return (
              <button
                key={draft.draft_id}
                type="button"
                onClick={() => onSelect(draft.draft_id)}
                className={`w-full rounded-2xl border px-4 py-3 text-left transition ${
                  isActive
                    ? "border-amber-400 bg-amber-50"
                    : "border-stone-200 bg-white hover:border-stone-300"
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="text-sm font-semibold text-slate-900">{draft.title}</p>
                    <p className="mt-1 text-xs uppercase tracking-[0.24em] text-stone-500">
                      {draft.historyLabel}
                    </p>
                  </div>
                  <span className="text-xs text-slate-500">{formatTimestamp(draft.cachedAt)}</span>
                </div>
              </button>
            );
          })}
        </div>
      )}
    </section>
  );
}
