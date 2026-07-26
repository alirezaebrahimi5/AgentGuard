"use client";

import { useEffect } from "react";
import { usePathname, useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { useSettings } from "@/lib/settings";

/**
 * Client-side gate for the signed-in app.
 *
 * This is a UX guard, not the security boundary — every endpoint it fronts is already
 * checked server-side. It exists so a signed-out visitor lands on the login screen
 * instead of a dashboard full of failed requests.
 */
export function RequireAuth({ children }: { children: React.ReactNode }) {
  const { status } = useSettings();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (status === "anonymous") {
      router.replace(`/login?next=${encodeURIComponent(pathname)}`);
    }
  }, [status, pathname, router]);

  if (status !== "authenticated") {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
      </div>
    );
  }
  return <>{children}</>;
}
