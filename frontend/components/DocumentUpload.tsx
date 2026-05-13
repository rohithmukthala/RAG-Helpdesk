"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { fetchDocuments, uploadPDF, DocumentInfo } from "@/lib/api";

export function DocumentUpload() {
  const [docs, setDocs] = useState<DocumentInfo[]>([]);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const loadDocs = useCallback(async () => {
    try {
      setDocs(await fetchDocuments());
    } catch {
      // silently ignore — backend may not have docs yet
    }
  }, []);

  useEffect(() => {
    loadDocs();
  }, [loadDocs]);

  async function handleUpload(file: File) {
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Only PDF files are supported");
      return;
    }
    setError(null);
    setUploading(true);
    try {
      await uploadPDF(file);
      await loadDocs();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  }

  function onFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file) handleUpload(file);
    e.target.value = "";
  }

  function onDrop(e: React.DragEvent) {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) handleUpload(file);
  }

  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-gray-200 bg-white">
      <div className="border-b border-gray-200 px-4 py-3">
        <h2 className="text-sm font-semibold text-gray-700">Documents</h2>
        <p className="text-xs text-gray-400 mt-0.5">Upload PDFs to query</p>
      </div>

      {/* Drop zone */}
      <div
        className={`mx-3 mt-3 flex cursor-pointer flex-col items-center justify-center gap-1 rounded-lg border-2 border-dashed px-3 py-5 text-center transition-colors ${
          dragging
            ? "border-indigo-400 bg-indigo-50"
            : "border-gray-300 hover:border-indigo-400 hover:bg-gray-50"
        }`}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
      >
        <svg className="h-6 w-6 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
            d="M9 13h6m-3-3v6m5 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
        </svg>
        {uploading ? (
          <span className="text-xs text-indigo-600 font-medium animate-pulse">Uploading…</span>
        ) : (
          <>
            <span className="text-xs font-medium text-gray-600">Drop PDF here</span>
            <span className="text-xs text-gray-400">or click to browse</span>
          </>
        )}
        <input ref={inputRef} type="file" accept=".pdf" className="hidden" onChange={onFileChange} />
      </div>

      {error && (
        <p className="mx-3 mt-2 rounded bg-red-50 px-2 py-1 text-xs text-red-600">{error}</p>
      )}

      {/* Document list */}
      <div className="mt-3 flex-1 overflow-y-auto px-3 pb-4">
        {docs.length === 0 ? (
          <p className="text-center text-xs text-gray-400 mt-4">No documents yet</p>
        ) : (
          <ul className="flex flex-col gap-1">
            {docs.map((doc) => (
              <li
                key={doc.name}
                className="flex items-start gap-2 rounded-lg px-2 py-2 hover:bg-gray-50"
              >
                <svg className="mt-0.5 h-4 w-4 shrink-0 text-red-400" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4z" clipRule="evenodd" />
                </svg>
                <div className="min-w-0">
                  <p className="truncate text-xs font-medium text-gray-700">{doc.name}</p>
                  <p className="text-xs text-gray-400">{doc.size_kb} KB</p>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </aside>
  );
}
