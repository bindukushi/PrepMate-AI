import PageHeader from "../components/Pageheader.jsx";

export default function Notes() {
  return (
    <div className="mx-auto max-w-3xl">
      <PageHeader
        title="Upload notes"
        subtitle="Upload your own interview notes (PDF) and ask questions about them."
      />

      <p className="mb-6 rounded-xl bg-amber-50 px-4 py-3 text-sm text-amber-900">
        <strong>Coming in Phase 9:</strong> PDF upload and "Ask my notes" use the RAG pipeline,
        which is not built yet. Nothing is uploaded or stored from this page.
      </p>

      <div className="rounded-2xl border-2 border-dashed border-slate-300 bg-white p-12 text-center">
        <p className="text-base font-semibold text-slate-700">Drag and drop a PDF here</p>
        <p className="mt-1 text-sm text-slate-600">PDF files only</p>
        <input
          type="file"
          accept="application/pdf"
          disabled
          aria-label="Upload PDF notes (not available yet)"
          className="mt-5 text-sm text-slate-600"
        />
      </div>
    </div>
  );
}