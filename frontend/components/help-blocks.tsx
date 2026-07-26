"use client";

import Link from "next/link";
import { ArrowRight, Info, TriangleAlert } from "lucide-react";
import { CodeBlock } from "@/components/code-block";
import type { Block } from "@/lib/help-content";

export function HelpBlock({ block }: { block: Block }) {
  switch (block.kind) {
    case "heading":
      return <h2 className="mt-8 text-lg font-semibold tracking-tight">{block.body}</h2>;

    case "text":
      return <p className="text-sm leading-relaxed text-muted-foreground">{block.body}</p>;

    case "code":
      return <CodeBlock code={block.body} />;

    case "list":
      return (
        <ul className="space-y-2">
          {block.items.map((item) => (
            <li key={item} className="flex items-start gap-2.5 text-sm text-muted-foreground">
              <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-primary" />
              <span className="leading-relaxed">{item}</span>
            </li>
          ))}
        </ul>
      );

    case "steps":
      return (
        <ol className="space-y-4">
          {block.items.map((item, i) => (
            <li key={item.title} className="flex gap-3">
              <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary/15 text-xs font-semibold text-primary">
                {i + 1}
              </span>
              <div>
                <p className="text-sm font-medium">{item.title}</p>
                <p className="text-sm leading-relaxed text-muted-foreground">{item.body}</p>
              </div>
            </li>
          ))}
        </ol>
      );

    case "note": {
      const warning = block.tone === "warning";
      const Icon = warning ? TriangleAlert : Info;
      return (
        <div
          className={`flex items-start gap-3 rounded-md border p-3 text-sm ${
            warning
              ? "border-amber-500/40 bg-amber-500/[0.07] text-amber-200"
              : "border-primary/30 bg-primary/[0.05] text-foreground/90"
          }`}
        >
          <Icon
            className={`mt-0.5 h-4 w-4 shrink-0 ${warning ? "text-amber-400" : "text-primary"}`}
          />
          <p className="leading-relaxed">{block.body}</p>
        </div>
      );
    }

    case "table":
      return (
        <div className="overflow-x-auto rounded-md border border-border">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border bg-secondary/40 text-left">
                {block.headers.map((h) => (
                  <th key={h} className="px-3 py-2 font-medium">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {block.rows.map((row) => (
                <tr key={row.join("|")} className="border-b border-border/60 last:border-0">
                  {row.map((cell, i) => (
                    <td
                      key={i}
                      className={`px-3 py-2 align-top leading-relaxed ${
                        i === 0 ? "font-medium" : "text-muted-foreground"
                      }`}
                    >
                      {cell}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );

    case "link":
      return (
        <Link
          href={block.href}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-primary hover:underline"
        >
          {block.label}
          <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      );
  }
}
