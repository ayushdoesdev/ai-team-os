"use client";

import { useTheme } from "next-themes";
import { useState } from "react";
import { toast } from "sonner";
import { useAuthStore } from "@/stores/auth-store";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export default function SettingsPage() {
  const user = useAuthStore((s) => s.user);
  const { theme, setTheme } = useTheme();
  const [name, setName] = useState(user?.full_name || "");
  const [githubConnected, setGithubConnected] = useState(false);

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="font-display text-3xl font-semibold">Settings</h1>
        <p className="text-muted-foreground">Profile, appearance, integrations, and billing.</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Profile</CardTitle>
          <CardDescription>Update how you appear to your AI team.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label>Full name</Label>
            <Input value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="space-y-2">
            <Label>Email</Label>
            <Input value={user?.email || ""} disabled />
          </div>
          <Button
            onClick={() => toast.success("Profile saved")}
          >
            Save changes
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Appearance</CardTitle>
          <CardDescription>Dark mode follows system or your preference.</CardDescription>
        </CardHeader>
        <CardContent className="flex items-center justify-between">
          <div>
            <div className="font-medium">Dark mode</div>
            <div className="text-sm text-muted-foreground">Current: {theme}</div>
          </div>
          <Switch
            checked={theme === "dark"}
            onCheckedChange={(v) => setTheme(v ? "dark" : "light")}
          />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>GitHub integration</CardTitle>
          <CardDescription>Import repository documentation into RAG.</CardDescription>
        </CardHeader>
        <CardContent className="flex items-center justify-between gap-4">
          <div className="text-sm text-muted-foreground">
            {githubConnected ? "Connected as northwind" : "Not connected"}
          </div>
          <Button
            variant={githubConnected ? "outline" : "default"}
            onClick={() => {
              setGithubConnected((v) => !v);
              toast.message(githubConnected ? "Disconnected GitHub" : "GitHub OAuth ready when keys are set");
            }}
          >
            {githubConnected ? "Disconnect" : "Connect GitHub"}
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Billing</CardTitle>
          <CardDescription>Billing-ready architecture with Stripe hooks.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-2">
            <Badge variant="accent">Free</Badge>
            <span className="text-sm text-muted-foreground">Upgrade for more seats & usage.</span>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            {[
              { plan: "Pro", price: "$29", desc: "Solo builders" },
              { plan: "Team", price: "$99", desc: "Growing studios" },
              { plan: "Enterprise", price: "Custom", desc: "SSO & SLA" },
            ].map((p) => (
              <div key={p.plan} className="rounded-xl border border-border p-4">
                <div className="font-display text-lg font-semibold">{p.plan}</div>
                <div className="text-2xl font-semibold">{p.price}</div>
                <div className="mb-3 text-xs text-muted-foreground">{p.desc}</div>
                <Button
                  size="sm"
                  variant="outline"
                  className="w-full"
                  onClick={() => toast.success(`${p.plan} checkout stub ready`)}
                >
                  Choose
                </Button>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Roles & permissions</CardTitle>
          <CardDescription>Owner · Admin · Member · Viewer</CardDescription>
        </CardHeader>
        <CardContent className="text-sm text-muted-foreground">
          Workspace membership is enforced on every API route. Viewers can read; members can
          create tasks and chat; admins manage agents; owners control billing and deletion.
        </CardContent>
      </Card>
    </div>
  );
}
