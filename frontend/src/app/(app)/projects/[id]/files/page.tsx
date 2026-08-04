"use client";

import { useCallback, useState } from "react";
import { useParams } from "next/navigation";
import { Upload, FileText, CheckCircle2, AlertCircle } from "lucide-react";
import { DEMO_DOCUMENTS } from "@/lib/demo-data";
import type { DocumentFile } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";

export default function FilesPage() {
  const params = useParams<{ id: string }>();
  const [docs, setDocs] = useState<DocumentFile[]>(
    DEMO_DOCUMENTS.filter((d) => d.project_id === params.id || params.id === "proj-1"),
  );
  const [dragging, setDragging] = useState(false);

  const onFiles = useCallback((files: FileList | null) => {
    if (!files?.length) return;
    const next: DocumentFile[] = Array.from(files).map((file, i) => ({
      id: `upload-${Date.now()}-${i}`,
      project_id: params.id,
      filename: file.name,
      content_type: file.type || "application/octet-stream",
      size_bytes: file.size,
      status: "ready",
      source: "upload",
      created_at: new Date().toISOString(),
    }));
    setDocs((prev) => [...next, ...prev]);
  }, [params.id]);

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="font-display text-3xl font-semibold">Project files</h1>
        <p className="text-muted-foreground">
          Upload PDF, Markdown, Word, or text. Files are chunked and embedded into pgvector for RAG.
        </p>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          onFiles(e.dataTransfer.files);
        }}
        className={cn(
          "flex flex-col items-center justify-center rounded-3xl border-2 border-dashed border-border bg-card px-6 py-16 text-center transition-colors",
          dragging && "border-primary bg-primary/5",
        )}
      >
        <Upload className="mb-3 h-8 w-8 text-primary" />
        <div className="font-medium">Drag & drop documents</div>
        <p className="mt-1 text-sm text-muted-foreground">PDF, DOCX, MD, TXT — max 25MB</p>
        <label className="mt-4">
          <input
            type="file"
            className="hidden"
            multiple
            accept=".pdf,.md,.txt,.docx,.doc,.markdown"
            onChange={(e) => onFiles(e.target.files)}
          />
          <Button asChild variant="outline">
            <span>Browse files</span>
          </Button>
        </label>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Indexed knowledge</CardTitle>
          <CardDescription>Ready documents are retrieved before every AI reply.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {docs.map((doc) => (
            <div
              key={doc.id}
              className="flex items-center justify-between rounded-xl border border-border px-4 py-3"
            >
              <div className="flex items-center gap-3">
                <FileText className="h-4 w-4 text-primary" />
                <div>
                  <div className="text-sm font-medium">{doc.filename}</div>
                  <div className="text-xs text-muted-foreground">
                    {(doc.size_bytes / 1024).toFixed(1)} KB · {doc.source}
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {doc.status === "ready" ? (
                  <CheckCircle2 className="h-4 w-4 text-success" />
                ) : (
                  <AlertCircle className="h-4 w-4 text-warning" />
                )}
                <Badge variant={doc.status === "ready" ? "success" : "warning"}>{doc.status}</Badge>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
