"use client";

const LOGOS = [
  "LangChain",
  "OpenAI",
  "Anthropic",
  "FastAPI",
  "Python",
  "Redis",
  "Docker",
  "Next.js",
  "Stripe",
  "Slack",
];

export function LogoMarquee() {
  const items = [...LOGOS, ...LOGOS];

  return (
    <section className="border-y border-white/[0.06] bg-white/[0.02] py-10">
      <p className="mb-6 text-center text-xs font-medium uppercase tracking-[0.2em] text-white/35">
        Works with your stack
      </p>
      <div className="relative overflow-hidden">
        <div className="pointer-events-none absolute inset-y-0 left-0 z-10 w-24 bg-gradient-to-r from-[#050810] to-transparent" />
        <div className="pointer-events-none absolute inset-y-0 right-0 z-10 w-24 bg-gradient-to-l from-[#050810] to-transparent" />
        <div className="flex w-max animate-marquee gap-12 px-6">
          {items.map((name, i) => (
            <span
              key={`${name}-${i}`}
              className="shrink-0 text-sm font-semibold tracking-wide text-white/25 transition-colors hover:text-white/50"
            >
              {name}
            </span>
          ))}
        </div>
      </div>
    </section>
  );
}
