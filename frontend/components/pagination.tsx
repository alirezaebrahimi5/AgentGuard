"use client";

import { ChevronLeft, ChevronRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/input";
import type { PageMeta } from "@/lib/types";

export const PAGE_SIZES = [10, 25, 50, 100] as const;

interface PaginationBarProps {
  page: PageMeta;
  onPageChange: (page: number) => void;
  onLimitChange?: (limit: number) => void;
}

export function PaginationBar({ page, onPageChange, onLimitChange }: PaginationBarProps) {
  if (page.total === 0) return null;

  const from = page.offset + 1;
  const to = Math.min(page.offset + page.limit, page.total);

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border px-4 py-3">
      <p className="text-xs text-muted-foreground">
        Showing {from}–{to} of {page.total.toLocaleString()}
      </p>
      <div className="flex items-center gap-2">
        {onLimitChange && (
          <Select
            value={String(page.limit)}
            onChange={(e) => onLimitChange(Number(e.target.value))}
            className="h-8 w-20 text-xs"
            aria-label="Rows per page"
          >
            {PAGE_SIZES.map((size) => (
              <option key={size} value={size}>
                {size}
              </option>
            ))}
          </Select>
        )}
        <Button
          variant="outline"
          size="sm"
          disabled={!page.has_prev}
          onClick={() => onPageChange(page.page - 1)}
        >
          <ChevronLeft className="h-4 w-4" />
          Prev
        </Button>
        <span className="min-w-[5.5rem] text-center text-xs text-muted-foreground">
          Page {page.page} of {page.pages}
        </span>
        <Button
          variant="outline"
          size="sm"
          disabled={!page.has_next}
          onClick={() => onPageChange(page.page + 1)}
        >
          Next
          <ChevronRight className="h-4 w-4" />
        </Button>
      </div>
    </div>
  );
}

export function pageOffset(page: number, limit: number): number {
  return Math.max(0, (page - 1) * limit);
}

export function pageMetaFrom<T>(page: {
  total: number;
  limit: number;
  offset: number;
  page: number;
  pages: number;
  has_next: boolean;
  has_prev: boolean;
}): PageMeta {
  return {
    total: page.total,
    limit: page.limit,
    offset: page.offset,
    page: page.page,
    pages: page.pages,
    has_next: page.has_next,
    has_prev: page.has_prev,
  };
}
