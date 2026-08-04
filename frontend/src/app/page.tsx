"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, Bot, Layers, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useAuthStore } from "@/stores/auth-store";
import { useRouter } from "next/navigation";

export default function LandingPage() {
  const enterDemo = useAuthStore((s) => s.enterDemo);
  const router = useRouter();

  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-6">
        <div className="font-display text-2xl font-semibold">
          AI Team <span className="text-primary">OS</span>
        </div>
        <div className="flex items-center gap-3">
          <Link href="/login" className="text-sm text-muted-foreground hover:text-foreground">
            Sign in
          </Link>
          <Button asChild>
            <Link href="/signup">Get started</Link>
          </Button>
        </div>
      </header>

      <section className="relative mx-auto grid max-w-6xl gap-10 px-6 pb-20 pt-8 lg:grid-cols-[1.1fr_0.9fr] lg:items-center">
        <div>
          <motion.p
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-4 text-sm font-medium uppercase tracking-[0.2em] text-primary"
          >
            Multi-agent workspace
          </motion.p>
          <motion.h1
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.05 }}
            className="font-display text-5xl font-semibold leading-[1.05] tracking-tight sm:text-6xl"
          >
            Hire an AI team.
            <br />
            Ship real work.
          </motion.h1>
          <motion.p
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.12 }}
            className="mt-5 max-w-xl text-lg text-muted-foreground"
          >
            AI Team OS is where software engineers, designers, QA, researchers, and PMs —
            as AI employees — collaborate on projects with chat, kanban, files, and RAG.
          </motion.p>
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.18 }}
            className="mt-8 flex flex-wrap gap-3"
          >
            <Button
              size="lg"
              onClick={() => {
                enterDemo();
                router.push("/dashboard");
              }}
            >
              Explore live demo <ArrowRight className="h-4 w-4" />
            </Button>
            <Button size="lg" variant="outline" asChild>
              <Link href="/signup">Create workspace</Link>
            </Button>
          </motion.div>
        </div>

        <motion.div
          initial={{ opacity: 0, scale: 0.96 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.15, duration: 0.45 }}
          className="mesh-hero relative overflow-hidden rounded-[2rem] p-6 text-white shadow-2xl"
        >
          <div className="absolute inset-0 opacity-40" style={{
            backgroundImage:
              "url(\"data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23ffffff' fill-opacity='0.08'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E\")",
          }} />
          <div className="relative space-y-4">
            <div className="flex items-center gap-2 text-sm text-white/70">
              <Sparkles className="h-4 w-4 text-accent" /> Live team orbit
            </div>
            {[
              { name: "Ava Chen", role: "Software Engineer", note: "Implementing kanban move API" },
              { name: "Maya Brooks", role: "UI Designer", note: "Refining chat composition" },
              { name: "Casey Nguyen", role: "Product Manager", note: "Orchestrating launch week" },
            ].map((agent, i) => (
              <motion.div
                key={agent.name}
                initial={{ opacity: 0, x: 16 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.25 + i * 0.08 }}
                className="rounded-2xl border border-white/10 bg-white/5 p-4 backdrop-blur"
              >
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-full bg-accent/20 text-accent">
                    <Bot className="h-5 w-5" />
                  </div>
                  <div>
                    <div className="font-medium">{agent.name}</div>
                    <div className="text-xs text-white/60">{agent.role}</div>
                  </div>
                </div>
                <p className="mt-3 text-sm text-white/80">{agent.note}</p>
              </motion.div>
            ))}
            <div className="flex items-center gap-2 rounded-xl bg-black/20 px-3 py-2 text-xs text-white/70">
              <Layers className="h-3.5 w-3.5" /> RAG grounded · Multi-agent · Kanban synced
            </div>
          </div>
        </motion.div>
      </section>
    </div>
  );
}
