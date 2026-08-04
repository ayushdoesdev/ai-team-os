"use client";

import { useMemo, useState } from "react";
import { useParams } from "next/navigation";
import {
  DndContext,
  DragEndEvent,
  PointerSensor,
  useSensor,
  useSensors,
  closestCorners,
  useDroppable,
} from "@dnd-kit/core";
import {
  SortableContext,
  useSortable,
  verticalListSortingStrategy,
} from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { DEMO_AGENTS, DEMO_TASKS } from "@/lib/demo-data";
import type { Task, TaskStatus } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

const COLUMNS: { id: TaskStatus; label: string }[] = [
  { id: "backlog", label: "Backlog" },
  { id: "todo", label: "To do" },
  { id: "in_progress", label: "In progress" },
  { id: "in_review", label: "In review" },
  { id: "done", label: "Done" },
  { id: "blocked", label: "Blocked" },
];

function TaskCard({ task }: { task: Task }) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: task.id,
  });
  const agent = DEMO_AGENTS.find((a) => a.id === task.assignee_agent_id);
  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };
  return (
    <div
      ref={setNodeRef}
      style={style}
      {...attributes}
      {...listeners}
      className={cn(
        "cursor-grab rounded-xl border border-border bg-card p-3 shadow-sm active:cursor-grabbing",
        isDragging && "opacity-70 ring-2 ring-primary",
      )}
    >
      <div className="text-sm font-medium">{task.title}</div>
      <div className="mt-2 flex items-center justify-between gap-2">
        <span className="text-xs text-muted-foreground">{agent?.name || "Unassigned"}</span>
        <Badge
          variant={
            task.priority === "urgent" || task.priority === "high" ? "warning" : "outline"
          }
        >
          {task.priority}
        </Badge>
      </div>
    </div>
  );
}

function Column({
  id,
  label,
  tasks,
}: {
  id: TaskStatus;
  label: string;
  tasks: Task[];
}) {
  const { setNodeRef, isOver } = useDroppable({ id });
  return (
    <div
      ref={setNodeRef}
      className={cn(
        "flex w-72 shrink-0 flex-col rounded-2xl border border-border bg-muted/30",
        isOver && "ring-2 ring-primary/40",
      )}
    >
      <div className="flex items-center justify-between px-3 py-3">
        <h3 className="text-sm font-semibold">{label}</h3>
        <Badge variant="outline">{tasks.length}</Badge>
      </div>
      <SortableContext items={tasks.map((t) => t.id)} strategy={verticalListSortingStrategy}>
        <div className="flex flex-1 flex-col gap-2 px-2 pb-3">
          {tasks.map((task) => (
            <TaskCard key={task.id} task={task} />
          ))}
        </div>
      </SortableContext>
    </div>
  );
}

export default function KanbanPage() {
  const params = useParams<{ id: string }>();
  const [tasks, setTasks] = useState(
    DEMO_TASKS.filter((t) => t.project_id === params.id || params.id === "proj-1"),
  );
  const [title, setTitle] = useState("");
  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 6 } }));

  const grouped = useMemo(() => {
    const map: Record<TaskStatus, Task[]> = {
      backlog: [],
      todo: [],
      in_progress: [],
      in_review: [],
      done: [],
      blocked: [],
    };
    for (const task of tasks) map[task.status].push(task);
    return map;
  }, [tasks]);

  function onDragEnd(event: DragEndEvent) {
    const { active, over } = event;
    if (!over) return;
    const taskId = String(active.id);
    let newStatus = over.id as TaskStatus;
    if (!COLUMNS.find((c) => c.id === newStatus)) {
      const overTask = tasks.find((t) => t.id === over.id);
      if (!overTask) return;
      newStatus = overTask.status;
    }
    setTasks((prev) =>
      prev.map((t) => (t.id === taskId ? { ...t, status: newStatus } : t)),
    );
  }

  function addTask() {
    if (!title.trim()) return;
    setTasks((prev) => [
      ...prev,
      {
        id: `local-${Date.now()}`,
        project_id: params.id,
        title: title.trim(),
        status: "todo",
        priority: "medium",
        position: prev.length,
        created_by: "demo-user",
        labels: [],
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
    ]);
    setTitle("");
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-semibold">Kanban board</h1>
          <p className="text-sm text-muted-foreground">
            Drag tasks across columns. Changes sync to the API when connected.
          </p>
        </div>
        <div className="flex gap-2">
          <Input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="New task title"
            className="w-64"
            onKeyDown={(e) => e.key === "Enter" && addTask()}
          />
          <Button onClick={addTask}>Add task</Button>
        </div>
      </div>
      <DndContext sensors={sensors} collisionDetection={closestCorners} onDragEnd={onDragEnd}>
        <div className="flex gap-3 overflow-x-auto pb-4 scrollbar-thin">
          {COLUMNS.map((col) => (
            <Column key={col.id} id={col.id} label={col.label} tasks={grouped[col.id]} />
          ))}
        </div>
      </DndContext>
    </div>
  );
}
