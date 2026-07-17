"use client";

import { ThemeProvider } from "next-themes";
import { Toaster } from "sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { SettingsProvider } from "@/lib/settings";

export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <ThemeProvider attribute="class" defaultTheme="dark" enableSystem={false}>
      <TooltipProvider delayDuration={200}>
        <SettingsProvider>
          {children}
          <Toaster theme="dark" position="bottom-right" richColors closeButton />
        </SettingsProvider>
      </TooltipProvider>
    </ThemeProvider>
  );
}
