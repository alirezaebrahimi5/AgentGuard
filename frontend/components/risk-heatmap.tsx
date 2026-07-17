"use client";

import type { AgentRisk } from "@/lib/types";
import { cn } from "@/lib/utils";

function riskClass(score: number): string {
  if (score >= 50) return "bg-danger/80 text-white";
  if (score >= 25) return "bg-warning/70 text-black";
  if (score > 0) return "bg-primary/40";
  return "bg-success/30";
}

export function RiskHeatmap({ data }: { data: AgentRisk[] }) {
  return (
    <div className="space-y-2">
      {data.slice(0, 8).map((a) => (
        <div key={a.agent_id} className="flex items-center gap-3">
          <span className="w-28 truncate text-sm" title={a.name}>
            {a.name}
          </span>
          <div className="flex-1">
            <div
              className={cn("h-6 rounded-md", riskClass(a.risk_score))}
              style={{ width: `${Math.max(a.risk_score, 6)}%` }}
              title={`${a.risk_score}% risk · ${a.violations}/${a.runs} runs`}
            />
          </div>
          <span className="w-10 text-right text-xs text-muted-foreground">{a.risk_score}%</span>
        </div>
      ))}
    </div>
  );
}
