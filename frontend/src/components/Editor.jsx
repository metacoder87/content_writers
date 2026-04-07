import ReactQuill from "react-quill";
import "react-quill/dist/quill.snow.css";

const modules = {
  toolbar: [
    [{ header: [1, 2, 3, false] }],
    ["bold", "italic", "underline", "blockquote"],
    [{ list: "ordered" }, { list: "bullet" }],
    ["link", "code-block"],
    ["clean"]
  ]
};

const formats = [
  "header",
  "bold",
  "italic",
  "underline",
  "blockquote",
  "list",
  "bullet",
  "link",
  "code-block"
];

export default function Editor({ title, value, onChange, disabled, sourceCount }) {
  return (
    <section className="rounded-[32px] border border-stone-200 bg-[rgba(255,253,250,0.92)] p-6 shadow-panel">
      <div className="mb-5 flex flex-col gap-3 border-b border-stone-200 pb-5 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.28em] text-stone-500">
            Working Draft
          </p>
          <h2 className="mt-2 text-3xl leading-tight text-slate-900">
            {title || "Your article will appear here"}
          </h2>
        </div>
        <p className="text-sm leading-7 text-slate-500">
          Edit directly in the document. Source cards on the right show what the researcher pulled in.
          {sourceCount > 0 ? ` ${sourceCount} sources captured for this draft.` : ""}
        </p>
      </div>

      <div className="editor-shell">
        <ReactQuill
          theme="snow"
          value={value}
          onChange={onChange}
          modules={modules}
          formats={formats}
          readOnly={disabled}
          placeholder="Generate an article to start editing..."
        />
      </div>
    </section>
  );
}
