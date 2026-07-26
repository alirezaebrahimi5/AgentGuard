"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { ArrowRight, BookOpen, CreditCard, Rocket, Search, Wrench } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ARTICLES, CATEGORIES, searchArticles, type Article } from "@/lib/help-content";

const CATEGORY_ICON = {
  "Start here": Rocket,
  "Using AgentGuard": BookOpen,
  Billing: CreditCard,
  Operating: Wrench,
} as const;

export default function HelpPage() {
  const [query, setQuery] = useState("");
  const results = useMemo(() => searchArticles(query), [query]);
  const searching = query.trim().length > 0;

  return (
    <div className="mx-auto max-w-4xl">
      <PageHeader
        title="Help centre"
        description="What this product does, how to set it up, and what to do when something looks wrong."
      />

      <div className="relative mb-8">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          className="pl-9"
          placeholder="Search help — try “api key”, “upgrade”, or “no runs”"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          autoFocus
        />
      </div>

      {!searching && (
        <div className="mb-8 grid gap-3 sm:grid-cols-3">
          <QuickLink
            href="/help/what-is-agentguard"
            title="New here?"
            body="Five minutes on what this is for."
          />
          <QuickLink
            href="/help/quickstart"
            title="Record a run"
            body="Get something onto the dashboard."
          />
          <QuickLink
            href="/help/dashboard-tour"
            title="Feeling lost?"
            body="What every page is actually for."
          />
        </div>
      )}

      {searching && results.length === 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Nothing matched “{query}”</CardTitle>
            <CardDescription>
              Try fewer words, or browse{" "}
              <button className="text-primary hover:underline" onClick={() => setQuery("")}>
                all {ARTICLES.length} articles
              </button>
              .
            </CardDescription>
          </CardHeader>
        </Card>
      )}

      {searching && results.length > 0 && (
        <section>
          <h2 className="mb-3 text-xs font-medium uppercase tracking-wider text-muted-foreground">
            {results.length} result{results.length === 1 ? "" : "s"}
          </h2>
          <div className="space-y-2">
            {results.map((a) => (
              <ArticleRow key={a.slug} article={a} />
            ))}
          </div>
        </section>
      )}

      {!searching && (
        <div className="space-y-8">
          {CATEGORIES.map((category) => {
            const items = ARTICLES.filter((a) => a.category === category);
            if (items.length === 0) return null;
            const Icon = CATEGORY_ICON[category];
            return (
              <section key={category}>
                <h2 className="mb-3 flex items-center gap-2 text-xs font-medium uppercase tracking-wider text-muted-foreground">
                  <Icon className="h-3.5 w-3.5" />
                  {category}
                </h2>
                <div className="space-y-2">
                  {items.map((a) => (
                    <ArticleRow key={a.slug} article={a} />
                  ))}
                </div>
              </section>
            );
          })}
        </div>
      )}

      <Card className="mt-10">
        <CardContent className="flex flex-wrap items-center justify-between gap-4 p-5">
          <div>
            <p className="font-medium">Did not find it?</p>
            <p className="text-sm text-muted-foreground">
              The API reference at <code className="font-mono text-xs">/docs</code> on your
              backend lists every endpoint with a try-it button.
            </p>
          </div>
          <a href="mailto:support@agentguard.dev" className="text-sm text-primary hover:underline">
            Email support
          </a>
        </CardContent>
      </Card>
    </div>
  );
}

function ArticleRow({ article }: { article: Article }) {
  return (
    <Link
      href={`/help/${article.slug}`}
      className="group flex items-start justify-between gap-4 rounded-lg border border-border bg-card p-4 transition-colors hover:border-primary/50 hover:bg-secondary/30"
    >
      <div className="min-w-0">
        <p className="font-medium">{article.title}</p>
        <p className="mt-0.5 text-sm text-muted-foreground">{article.summary}</p>
      </div>
      <ArrowRight className="mt-1 h-4 w-4 shrink-0 text-muted-foreground transition-transform group-hover:translate-x-0.5 group-hover:text-primary" />
    </Link>
  );
}

function QuickLink({ href, title, body }: { href: string; title: string; body: string }) {
  return (
    <Link
      href={href}
      className="rounded-lg border border-primary/25 bg-primary/[0.04] p-4 transition-colors hover:border-primary/60"
    >
      <p className="text-sm font-medium">{title}</p>
      <p className="mt-0.5 text-xs text-muted-foreground">{body}</p>
    </Link>
  );
}
