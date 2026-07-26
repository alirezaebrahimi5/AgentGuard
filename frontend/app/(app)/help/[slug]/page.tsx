import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, ArrowRight } from "lucide-react";
import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";
import { HelpBlock } from "@/components/help-blocks";
import { ARTICLES, articleBySlug } from "@/lib/help-content";

/**
 * A server component on purpose: the articles are known at build time, so every one is
 * prerendered and an unknown slug gets a real 404 rather than a 200 with an error in it.
 * The interactive parts (copy buttons) are client components underneath.
 */

export function generateStaticParams() {
  return ARTICLES.map((a) => ({ slug: a.slug }));
}

export const dynamicParams = false;

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const article = articleBySlug((await params).slug);
  if (!article) return { title: "Help — AgentGuard" };
  return { title: `${article.title} — AgentGuard help`, description: article.summary };
}

export default async function HelpArticlePage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const article = articleBySlug((await params).slug);
  if (!article) notFound();

  const index = ARTICLES.findIndex((a) => a.slug === article.slug);
  const previous = index > 0 ? ARTICLES[index - 1] : null;
  const next = index < ARTICLES.length - 1 ? ARTICLES[index + 1] : null;
  const related = ARTICLES.filter(
    (a) => a.category === article.category && a.slug !== article.slug,
  );

  return (
    <div className="mx-auto max-w-3xl">
      <Link
        href="/help"
        className="mb-4 inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="h-4 w-4" /> Help centre
      </Link>

      <PageHeader title={article.title} description={article.summary} />

      <article className="space-y-4">
        {article.blocks.map((block, i) => (
          <HelpBlock key={i} block={block} />
        ))}
      </article>

      {related.length > 0 && (
        <section className="mt-10 border-t border-border pt-6">
          <h2 className="mb-3 text-xs font-medium uppercase tracking-wider text-muted-foreground">
            More in {article.category}
          </h2>
          <ul className="space-y-1.5">
            {related.map((a) => (
              <li key={a.slug}>
                <Link
                  href={`/help/${a.slug}`}
                  className="inline-flex items-center gap-1.5 text-sm text-primary hover:underline"
                >
                  {a.title}
                  <ArrowRight className="h-3 w-3" />
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      <nav className="mt-8 flex justify-between gap-4 border-t border-border pt-6 text-sm">
        {previous ? (
          <Link
            href={`/help/${previous.slug}`}
            className="text-muted-foreground hover:text-foreground"
          >
            ← {previous.title}
          </Link>
        ) : (
          <span />
        )}
        {next && (
          <Link
            href={`/help/${next.slug}`}
            className="text-right text-muted-foreground hover:text-foreground"
          >
            {next.title} →
          </Link>
        )}
      </nav>
    </div>
  );
}
