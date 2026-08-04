"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { DEMO_PROJECTS, DEMO_TASKS, DEMO_DOCUMENTS, DEMO_AGENTS } from "@/lib/demo-data";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function ProjectPage() {
  const params = useParams<{ id: string }>();
  const project = DEMO_PROJECTS.find((p) => p.id === params.id) || DEMO_PROJECTS[0];
  const tasks = DEMO_TASKS.filter((t) => t.project_id === project.id);
  const docs = DEMO_DOCUMENTS.filter((d) => d.project_id === project.id);

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="mb-2 flex items-center gap-2">
            <span className="h-3 w-3 rounded-full" style={{ background: project.color }} />
            <Badge variant="outline">{project.status}</Badge>
          </div>
          <h1 className="font-display text-3xl font-semibold">{project.name}</h1>
          <p className="mt-2 max-w-2xl text-muted-foreground">{project.description}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button asChild variant="outline">
            <Link href={`/projects/${project.id}/files`}>Files & RAG</Link>
          </Button>
          <Button asChild variant="outline">
            <Link href={`/projects/${project.id}/board`}>Kanban board</Link>
          </Button>
          <Button asChild>
            <Link href={`/chat/conv-1`}>Chat with team</Link>
          </Button>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Task snapshot</CardTitle>
            <CardDescription>{tasks.length} tasks across the board</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            {tasks.map((task) => {
              const agent = DEMO_AGENTS.find((a) => a.id === task.assignee_agent_id);
              return (
                <div
                  key={task.id}
                  className="flex items-center justify-between rounded-xl border border-border px-4 py-3"
                >
                  <div>
                    <div className="font-medium">{task.title}</div>
                    <div className="text-xs text-muted-foreground">
                      {agent?.name || "Unassigned"} · {task.priority}
                    </div>
                  </div>
                  <Badge>{task.status.replace("_", " ")}</Badge>
                </div>
              );
            })}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Project knowledge</CardTitle>
            <CardDescription>Indexed for RAG retrieval</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {docs.map((doc) => (
              <div key={doc.id} className="rounded-lg bg-muted/50 px-3 py-2">
                <div className="text-sm font-medium">{doc.filename}</div>
                <div className="text-xs text-muted-foreground">
                  {doc.source} · {doc.status}
                </div>
              </div>
            ))}
            {project.github_repo ? (
              <div className="rounded-lg border border-dashed border-border px-3 py-2 text-sm text-muted-foreground">
                GitHub: {project.github_repo}
              </div>
            ) : null}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
