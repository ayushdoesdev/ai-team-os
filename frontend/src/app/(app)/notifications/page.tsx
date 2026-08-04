"use client";

import { useState } from "react";
import Link from "next/link";
import { DEMO_NOTIFICATIONS } from "@/lib/demo-data";
import type { NotificationItem } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function NotificationsPage() {
  const [items, setItems] = useState<NotificationItem[]>(DEMO_NOTIFICATIONS);

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-3xl font-semibold">Notifications</h1>
          <p className="text-muted-foreground">Task assignments, agent replies, and system events.</p>
        </div>
        <Button
          variant="outline"
          onClick={() => setItems((prev) => prev.map((n) => ({ ...n, is_read: true })))}
        >
          Mark all read
        </Button>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Inbox</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {items.map((n) => (
            <Link
              key={n.id}
              href={n.link || "/dashboard"}
              className="flex items-start justify-between gap-3 rounded-xl border border-border px-4 py-3 hover:bg-muted/50"
              onClick={() =>
                setItems((prev) => prev.map((x) => (x.id === n.id ? { ...x, is_read: true } : x)))
              }
            >
              <div>
                <div className="font-medium">{n.title}</div>
                <div className="text-sm text-muted-foreground">{n.body}</div>
              </div>
              {!n.is_read ? <Badge variant="accent">new</Badge> : <Badge variant="outline">read</Badge>}
            </Link>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
