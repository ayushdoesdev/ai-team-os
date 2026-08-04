import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { User, Workspace } from "@/types";
import { DEMO_USER, DEMO_WORKSPACE } from "@/lib/demo-data";

interface AuthState {
  token: string | null;
  user: User | null;
  workspace: Workspace | null;
  demoMode: boolean;
  setSession: (token: string, user: User) => void;
  setWorkspace: (workspace: Workspace) => void;
  enterDemo: () => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      user: null,
      workspace: null,
      demoMode: false,
      setSession: (token, user) => {
        if (typeof window !== "undefined") {
          localStorage.setItem("aiteamos_token", token);
        }
        set({ token, user, demoMode: false });
      },
      setWorkspace: (workspace) => set({ workspace }),
      enterDemo: () => {
        if (typeof window !== "undefined") {
          localStorage.setItem("aiteamos_token", "demo-token");
        }
        set({
          token: "demo-token",
          user: DEMO_USER,
          workspace: DEMO_WORKSPACE,
          demoMode: true,
        });
      },
      logout: () => {
        if (typeof window !== "undefined") {
          localStorage.removeItem("aiteamos_token");
        }
        set({ token: null, user: null, workspace: null, demoMode: false });
      },
    }),
    { name: "aiteamos-auth" },
  ),
);
