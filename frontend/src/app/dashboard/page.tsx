"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/hooks/use-auth";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { getInitials } from "@/lib/utils";

export default function DashboardPage() {
  const router = useRouter();
  const { user, isLoading, isAuthenticated, logout } = useAuth();

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.push("/login");
    }
  }, [isLoading, isAuthenticated, router]);

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="shimmer h-8 w-8 rounded-full" />
      </div>
    );
  }

  if (!user) return null;

  return (
    <div className="flex min-h-screen">
      <aside className="glass-sidebar flex w-64 flex-col p-6">
        <Link href="/" className="mb-8 flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary">
            <span className="text-sm font-bold text-primary-foreground">K</span>
          </div>
          <span className="text-lg font-semibold">Kazana</span>
        </Link>

        <nav className="flex flex-1 flex-col gap-1">
          <Link
            href="/dashboard"
            className="flex items-center gap-3 rounded-lg bg-accent px-3 py-2 text-sm font-medium text-accent-foreground"
          >
            <span>Dashboard</span>
          </Link>
          <Link
            href="/marketplace"
            className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground"
          >
            <span>Marketplace</span>
          </Link>
          <Link
            href="/assessments"
            className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground"
          >
            <span>Assessments</span>
          </Link>
          <Link
            href="/coach"
            className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground"
          >
            <span>AI Career Coach</span>
          </Link>
          <Link
            href="/portfolio"
            className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground"
          >
            <span>Portfolio</span>
          </Link>
        </nav>

        <div className="flex items-center gap-3 border-t pt-4">
          <Avatar className="h-9 w-9">
            <AvatarImage src={user.avatar_url || undefined} />
            <AvatarFallback>{getInitials(user.display_name || user.email)}</AvatarFallback>
          </Avatar>
          <div className="flex-1 truncate">
            <p className="text-sm font-medium">{user.display_name || user.email}</p>
            <p className="text-xs text-muted-foreground truncate">{user.email}</p>
          </div>
          <Button variant="ghost" size="sm" onClick={logout}>
            Logout
          </Button>
        </div>
      </aside>

      <main className="flex-1 p-8">
        <div className="mx-auto max-w-4xl">
          <div className="mb-8 flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold">Dashboard</h1>
              <p className="mt-1 text-muted-foreground">
                Welcome back, {user.display_name || "there"}!
              </p>
            </div>
            <Badge variant={user.is_verified ? "success" : "warning"}>
              {user.is_verified ? "Verified" : "Unverified"}
            </Badge>
          </div>

          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            <div className="glass-card rounded-xl p-6">
              <h3 className="mb-1 text-sm font-medium text-muted-foreground">Projects</h3>
              <p className="text-3xl font-bold">0</p>
              <p className="mt-1 text-xs text-muted-foreground">Browse the marketplace</p>
            </div>
            <div className="glass-card rounded-xl p-6">
              <h3 className="mb-1 text-sm font-medium text-muted-foreground">Assessments</h3>
              <p className="text-3xl font-bold">0</p>
              <p className="mt-1 text-xs text-muted-foreground">Complete to verify skills</p>
            </div>
            <div className="glass-card rounded-xl p-6">
              <h3 className="mb-1 text-sm font-medium text-muted-foreground">Portfolio Score</h3>
              <p className="text-3xl font-bold">—</p>
              <p className="mt-1 text-xs text-muted-foreground">Start building</p>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
