import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/** Per-run LLM spend, where the interesting digits are well below a cent. */
export function formatCurrency(value: number | null | undefined): string {
  return `$${(value ?? 0).toFixed(4)}`;
}

/** Plan prices and revenue, where four decimal places would just be noise. */
export function formatMoney(value: number | null | undefined): string {
  return (value ?? 0).toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  });
}

export function formatDate(iso: string): string {
  try {
    return new Date(iso).toLocaleString();
  } catch {
    return iso;
  }
}

export function severityColor(severity: string): string {
  switch (severity) {
    case "critical":
      return "text-danger";
    case "high":
      return "text-warning";
    case "medium":
      return "text-primary";
    default:
      return "text-muted-foreground";
  }
}
