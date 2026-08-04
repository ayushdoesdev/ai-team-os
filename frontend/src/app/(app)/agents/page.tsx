"use client";

import { motion } from "framer-motion";
import { DEMO_AGENTS } from "@/lib/demo-data";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Avatar } from "@/components/ui/avatar";

export default function AgentsPage() {
  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="font-display text-3xl font-semibold">AI employees</h1>
        <p className="text-muted-foreground">
          Each agent has a system prompt, tools, memory, and specialized capabilities.
        </p>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {DEMO_AGENTS.map((agent, i) => (
          <motion.div
            key={agent.id}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.04 }}
          >
            <Card className="h-full">
              <CardHeader>
                <div className="flex items-center gap-3">
                  <Avatar name={agent.name} className="h-11 w-11" />
                  <div>
                    <CardTitle className="text-base">{agent.name}</CardTitle>
                    <CardDescription>{agent.title}</CardDescription>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-1.5">
                  {agent.capabilities.map((c) => (
                    <Badge key={c} variant="outline">
                      {c.replaceAll("_", " ")}
                    </Badge>
                  ))}
                </div>
                <div className="text-xs text-muted-foreground">
                  Tools: {agent.tools.join(", ")} · Model: {agent.model}
                </div>
                <Badge variant="success">memory enabled</Badge>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </div>
    </div>
  );
}
