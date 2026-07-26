"use client";

import { useState } from "react";
import { Check, Copy } from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

/** A code sample with a copy button. Shared by the help centre and the SDK page. */
export function CodeBlock({
  code,
  className,
  label,
}: {
  code: string;
  className?: string;
  /** Shown above the block; useful when several samples sit together. */
  label?: string;
}) {
  const [copied, setCopied] = useState(false);

  function copy() {
    void navigator.clipboard.writeText(code);
    setCopied(true);
    toast.success(label ? `${label} copied` : "Copied");
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <div className="relative">
      {label && (
        <p className="mb-1.5 text-xs font-medium uppercase tracking-wide text-muted-foreground">
          {label}
        </p>
      )}
      <pre
        className={cn(
          "overflow-auto rounded-md border border-border bg-background/60 p-3 pr-10 font-mono text-xs leading-relaxed",
          className,
        )}
      >
        {code}
      </pre>
      <button
        type="button"
        aria-label="Copy code"
        onClick={copy}
        className={cn(
          "absolute right-2 text-muted-foreground transition-colors hover:text-foreground",
          label ? "top-8" : "top-2",
        )}
      >
        {copied ? <Check className="h-4 w-4 text-success" /> : <Copy className="h-4 w-4" />}
      </button>
    </div>
  );
}
