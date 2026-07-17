"use client";

import { cn } from "@/lib/utils";

/** Minimal syntax-highlighted JSON viewer (no heavy deps). */
export function JsonView({ data, className }: { data: unknown; className?: string }) {
  const json = JSON.stringify(data, null, 2);
  const highlighted = json
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(
      /("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d*)?(?:[eE][+-]?\d+)?)/g,
      (match) => {
        let cls = "text-primary"; // numbers
        if (/^"/.test(match)) {
          cls = /:$/.test(match) ? "text-sky-400" : "text-emerald-400";
        } else if (/true|false/.test(match)) {
          cls = "text-amber-400";
        } else if (/null/.test(match)) {
          cls = "text-muted-foreground";
        }
        return `<span class="${cls}">${match}</span>`;
      },
    );

  return (
    <pre
      className={cn(
        "overflow-auto rounded-md border border-border bg-background/60 p-3 text-xs font-mono leading-relaxed",
        className,
      )}
      dangerouslySetInnerHTML={{ __html: highlighted }}
    />
  );
}
