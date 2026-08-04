"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowUpRight, Bot, FolderKanban, MessageSquare, Files } from "lucide-react";
import {
  DEMO_AGENTS,
  DEMO_ANALYTICS,
  DEMO_NOTIFICATIONS,
  DEMO_PROJECTS,
  DEMO_TASKS,
} from "@/lib/demo-data";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useAuthStore } from "@/stores/auth-store";

export default function DashboardPage() {
  const user = useAuthStore((s) => s.user);
  const stats = [
    { label: "Projects", value: DEMO_ANALYTICS.total_projects, icon: FolderKanban },
    { label: "AI Employees", value: DEMO_ANALYTICS.total_agents, icon: Bot },
    { label: "Open tasks", value: DEMO_TASKS.filter((t) => t.status !== "done").length, icon: MessageSquare },
    { label: "Documents", value: DEMO_ANALYTICS.total_documents, icon: Files },
  ];

  return (
    <div className="mx-auto max-w-6xl space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-sm text-muted-foreground">Good to see you</p>
          <h1 className="font-display text-3xl font-semibold sm:text-4xl">
            {user?.full_name?.split(" ")[0]}, your AI team is ready
          </h1>
        </div>
        <div className="flex gap-2">
          <Button asChild variant="outline">
            <Link href="/agents">Manage agents</Link>
          </Button>
          <Button asChild>
            <Link href="/chat/conv-1">Open team chat</Link>
          </Button>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map((stat, i) => {
          const Icon = stat.icon;
          return (
            <motion.div
              key={stat.label}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05 }}
            >
              <Card>
                <CardHeader className="flex-row items-center justify-between space-y-0 pb-2">
                  <CardDescription>{stat.label}</CardDescription>
                  <Icon className="h-4 w-4 text-primary" />
                </CardHeader>
                <CardContent>
                  <div className="font-display text-3xl font-semibold">{stat.value}</div>
                </CardContent>
              </Card>
            </motion.div>
          );
        })}
      </div>

      <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <Card>
          <CardHeader>
            <CardTitle>Active projects</CardTitle>
            <CardDescription>Assign agents, track kanban, ground answers with RAG.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {DEMO_PROJECTS.map((project) => (
              <Link
                key={project.id}
                href={`/projects/${project.id}`}
                className="flex items-center justify-between rounded-xl border border-border px-4 py-3 transition-colors hover:bg-muted/60"
              >
                <div className="flex items-center gap-3">
                  <span
                    className="h-3 w-3 rounded-full"
                    style={{ background: project.color }}
                  />
                  <div>
                    <div className="font-medium">{project.name}</div>
                    <div className="text-sm text-muted-foreground">{project.description}</div>
                  </div>
                </div>
                <ArrowUpRight className="h-4 w-4 text-muted-foreground" />
              </Link>
            ))}
          </CardContent>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>AI employees on duty</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {DEMO_AGENTS.slice(0, 5).map((agent) => (
                <div key={agent.id} className="flex items-center justify-between">
                  <div>
                    <div className="font-medium">{agent.name}</div>
                    <div className="text-xs text-muted-foreground">{agent.title}</div>
                  </div>
                  <Badge variant="success">active</Badge>
                </div>
              ))}
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle>Notifications</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {DEMO_NOTIFICATIONS.slice(0, 3).map((n) => (
                <div key={n.id} className="rounded-lg bg-muted/50 px-3 py-2">
                  <div className="text-sm font-medium">{n.title}</div>
                  <div className="text-xs text-muted-foreground">{n.body}</div>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
