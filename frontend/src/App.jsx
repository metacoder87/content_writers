import { useEffect, useMemo, useState } from "react";
import TurndownService from "turndown";

import { fetchArticles, generateArticle, regenerateArticle, saveArticle } from "./api/articles";
import DraftHistory from "./components/DraftHistory";
import Editor from "./components/Editor";
import { useDraftStore } from "./store/useDraftStore";


const turndownService = new TurndownService({
  headingStyle: "atx",
  codeBlockStyle: "fenced"
});

const TOPIC_MODULES = [
  {
    value: "tech_news",
    label: "Tech News",
    description: "Timely engineering, AI tooling, architecture, and dev workflow."
  },
  {
    value: "real_estate",
    label: "Real Estate",
    description: "Housing market, investing, lending, and property operations."
  },
  {
    value: "esoteric_philosophy",
    label: "Esoteric Philosophy",
    description: "Dense symbolic or philosophical subjects, written with clarity."
  }
];


function htmlToMarkdown(html) {
  return html ? turndownService.turndown(html) : "";
}


function extractTitleFromHtml(html, fallback = "Untitled Draft") {
  if (!html || typeof window === "undefined") {
    return fallback;
  }

  const parser = new window.DOMParser();
  const document = parser.parseFromString(html, "text/html");
  const heading = document.querySelector("h1, h2");
  const text = heading?.textContent?.trim();
  return text || fallback;
}


export default function App() {
  const drafts = useDraftStore((state) => state.drafts);
  const currentDraftId = useDraftStore((state) => state.currentDraftId);
  const savedArticles = useDraftStore((state) => state.savedArticles);
  const isGenerating = useDraftStore((state) => state.isGenerating);
  const isSaving = useDraftStore((state) => state.isSaving);
  const error = useDraftStore((state) => state.error);
  const setGenerating = useDraftStore((state) => state.setGenerating);
  const setSaving = useDraftStore((state) => state.setSaving);
  const setError = useDraftStore((state) => state.setError);
  const clearError = useDraftStore((state) => state.clearError);
  const addDraft = useDraftStore((state) => state.addDraft);
  const selectDraft = useDraftStore((state) => state.selectDraft);
  const updateCurrentDraft = useDraftStore((state) => state.updateCurrentDraft);
  const setSavedArticles = useDraftStore((state) => state.setSavedArticles);
  const prependSavedArticle = useDraftStore((state) => state.prependSavedArticle);

  const [topicModule, setTopicModule] = useState("tech_news");
  const [topic, setTopic] = useState("");
  const [guidancePrompt, setGuidancePrompt] = useState("");
  const [feedback, setFeedback] = useState("");

  const currentDraft = useMemo(
    () => drafts.find((draft) => draft.draft_id === currentDraftId) ?? null,
    [drafts, currentDraftId]
  );

  useEffect(() => {
    fetchArticles()
      .then(setSavedArticles)
      .catch((requestError) => setError(requestError.message));
  }, [setError, setSavedArticles]);

  useEffect(() => {
    if (!currentDraft) {
      return;
    }

    setTopicModule(currentDraft.topic_module);
    setTopic(currentDraft.topic ?? "");
    setGuidancePrompt(currentDraft.guidance_prompt ?? "");
  }, [currentDraft]);

  async function handleGenerate() {
    clearError();
    setGenerating(true);

    try {
      const draft = await generateArticle({
        topic_module: topicModule,
        topic: topic || undefined,
        guidance_prompt: guidancePrompt || undefined
      });
      addDraft(draft, "Generated");
      setTopic(draft.topic);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setGenerating(false);
    }
  }

  async function handleRegenerate() {
    if (!currentDraft) {
      return;
    }

    clearError();
    setGenerating(true);

    try {
      const draft = await regenerateArticle({
        topic_module: topicModule,
        topic: topic || currentDraft.topic,
        current_draft: currentDraft.content_markdown || htmlToMarkdown(currentDraft.content_html),
        user_feedback: feedback || undefined,
        guidance_prompt: guidancePrompt || undefined
      });
      addDraft(draft, "Regenerated");
      setFeedback("");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setGenerating(false);
    }
  }

  async function handleSave() {
    if (!currentDraft) {
      return;
    }

    clearError();
    setSaving(true);

    try {
      const article = await saveArticle({
        title: extractTitleFromHtml(currentDraft.content_html, currentDraft.title),
        topic_module: currentDraft.topic_module,
        topic: topic || currentDraft.topic,
        guidance_prompt: guidancePrompt || undefined,
        content_markdown: currentDraft.content_markdown || htmlToMarkdown(currentDraft.content_html),
        content_html: currentDraft.content_html,
        sources: currentDraft.sources ?? []
      });
      prependSavedArticle(article);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setSaving(false);
    }
  }

  function handleEditorChange(nextHtml) {
    if (!currentDraft) {
      return;
    }

    updateCurrentDraft({
      content_html: nextHtml,
      content_markdown: htmlToMarkdown(nextHtml),
      title: extractTitleFromHtml(nextHtml, currentDraft.title)
    });
  }

  return (
    <div className="min-h-screen px-5 py-8 lg:px-8">
      <div className="mx-auto max-w-7xl">
        <header className="mb-8 flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-3xl">
            <p className="text-xs font-semibold uppercase tracking-[0.32em] text-stone-500">
              Local Article Studio
            </p>
            <h1 className="mt-3 text-4xl leading-tight text-slate-900 lg:text-5xl">
              Generate, refine, and save long-form articles with a local CrewAI workflow.
            </h1>
          </div>
          <p className="max-w-xl text-sm leading-7 text-slate-600">
            Topic modules shape the crew. Draft history stays in the browser session, saved
            articles go to SQLite, and the researcher can pull live context through DuckDuckGo.
          </p>
        </header>

        {error ? (
          <div className="mb-6 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
            {error}
          </div>
        ) : null}

        <div className="grid gap-6 xl:grid-cols-[320px_minmax(0,1fr)_290px]">
          <aside className="space-y-6">
            <section className="rounded-[28px] border border-stone-200 bg-[rgba(255,253,250,0.92)] p-5 shadow-panel">
              <p className="text-xs font-semibold uppercase tracking-[0.28em] text-stone-500">
                Controls
              </p>
              <div className="mt-5 space-y-5">
                <label className="block">
                  <span className="mb-2 block text-sm font-medium text-slate-800">Topic module</span>
                  <select
                    value={topicModule}
                    onChange={(event) => setTopicModule(event.target.value)}
                    className="w-full rounded-2xl border border-stone-200 bg-white px-4 py-3 text-slate-900 outline-none transition focus:border-amber-400"
                  >
                    {TOPIC_MODULES.map((module) => (
                      <option key={module.value} value={module.value}>
                        {module.label}
                      </option>
                    ))}
                  </select>
                  <span className="mt-2 block text-sm leading-6 text-slate-500">
                    {TOPIC_MODULES.find((module) => module.value === topicModule)?.description}
                  </span>
                </label>

                <label className="block">
                  <span className="mb-2 block text-sm font-medium text-slate-800">Topic prompt</span>
                  <input
                    type="text"
                    value={topic}
                    onChange={(event) => setTopic(event.target.value)}
                    placeholder="Optional. Leave blank to let the strategist choose."
                    className="w-full rounded-2xl border border-stone-200 bg-white px-4 py-3 text-slate-900 outline-none transition focus:border-amber-400"
                  />
                </label>

                <label className="block">
                  <span className="mb-2 block text-sm font-medium text-slate-800">Guidance</span>
                  <textarea
                    value={guidancePrompt}
                    onChange={(event) => setGuidancePrompt(event.target.value)}
                    placeholder="Tone, angle, target audience, points to include, or constraints."
                    rows={5}
                    className="w-full rounded-2xl border border-stone-200 bg-white px-4 py-3 text-slate-900 outline-none transition focus:border-amber-400"
                  />
                </label>

                <label className="block">
                  <span className="mb-2 block text-sm font-medium text-slate-800">
                    Regeneration feedback
                  </span>
                  <textarea
                    value={feedback}
                    onChange={(event) => setFeedback(event.target.value)}
                    placeholder="Explain what to improve before regenerating."
                    rows={4}
                    className="w-full rounded-2xl border border-stone-200 bg-white px-4 py-3 text-slate-900 outline-none transition focus:border-amber-400"
                  />
                </label>

                <div className="grid gap-3">
                  <button
                    type="button"
                    onClick={handleGenerate}
                    disabled={isGenerating}
                    className="rounded-2xl bg-[var(--accent)] px-4 py-3 text-sm font-semibold text-white transition hover:opacity-95 disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {isGenerating ? "Generating..." : "Generate Article"}
                  </button>
                  <button
                    type="button"
                    onClick={handleRegenerate}
                    disabled={!currentDraft || isGenerating}
                    className="rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm font-semibold text-slate-800 transition hover:border-slate-400 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {isGenerating ? "Regenerating..." : "Regenerate From Feedback"}
                  </button>
                  <button
                    type="button"
                    onClick={handleSave}
                    disabled={!currentDraft || isSaving}
                    className="rounded-2xl border border-stone-200 bg-stone-100 px-4 py-3 text-sm font-semibold text-slate-800 transition hover:bg-stone-200 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {isSaving ? "Saving..." : "Save Article"}
                  </button>
                </div>
              </div>
            </section>

            <DraftHistory
              drafts={drafts}
              currentDraftId={currentDraftId}
              onSelect={selectDraft}
            />
          </aside>

          <Editor
            title={currentDraft?.title}
            value={currentDraft?.content_html ?? ""}
            onChange={handleEditorChange}
            disabled={!currentDraft}
            sourceCount={currentDraft?.sources?.length ?? 0}
          />

          <aside className="space-y-6">
            <section className="rounded-[28px] border border-stone-200 bg-[rgba(255,253,250,0.92)] p-5 shadow-panel">
              <p className="text-xs font-semibold uppercase tracking-[0.28em] text-stone-500">
                Source Notes
              </p>
              <div className="mt-4 space-y-3">
                {currentDraft?.sources?.length ? (
                  currentDraft.sources.map((source) => (
                    <a
                      key={source.url}
                      href={source.url}
                      target="_blank"
                      rel="noreferrer"
                      className="block rounded-2xl border border-stone-200 bg-white px-4 py-3 transition hover:border-stone-300"
                    >
                      <p className="text-sm font-semibold text-slate-900">{source.title}</p>
                      <p className="mt-1 text-sm leading-6 text-slate-500">
                        {source.snippet || source.content_preview || source.url}
                      </p>
                    </a>
                  ))
                ) : (
                  <p className="text-sm leading-7 text-slate-500">
                    Generate a draft to see the sources captured by the research tool.
                  </p>
                )}
              </div>
            </section>

            <section className="rounded-[28px] border border-stone-200 bg-[rgba(255,253,250,0.92)] p-5 shadow-panel">
              <p className="text-xs font-semibold uppercase tracking-[0.28em] text-stone-500">
                Saved Articles
              </p>
              <div className="mt-4 space-y-3">
                {savedArticles.length ? (
                  savedArticles.map((article) => (
                    <div
                      key={article.id}
                      className="rounded-2xl border border-stone-200 bg-white px-4 py-3"
                    >
                      <p className="text-sm font-semibold text-slate-900">{article.title}</p>
                      <p className="mt-1 text-xs uppercase tracking-[0.24em] text-stone-500">
                        {article.topic_module.replaceAll("_", " ")}
                      </p>
                    </div>
                  ))
                ) : (
                  <p className="text-sm leading-7 text-slate-500">
                    Saved articles will appear here after you commit a final version.
                  </p>
                )}
              </div>
            </section>
          </aside>
        </div>
      </div>
    </div>
  );
}
