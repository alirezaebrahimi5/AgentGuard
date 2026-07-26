/**
 * Help centre content.
 *
 * Structured blocks rather than markdown strings: it keeps the content typed, searchable
 * without parsing, and renderable with the same components as the rest of the app — for
 * the cost of slightly noisier authoring. Keep the writing plain and assume the reader
 * has never seen this product before.
 */

export type Block =
  | { kind: "text"; body: string }
  | { kind: "heading"; body: string }
  | { kind: "code"; language: string; body: string }
  | { kind: "list"; items: string[] }
  | { kind: "steps"; items: { title: string; body: string }[] }
  | { kind: "note"; tone: "info" | "warning"; body: string }
  | { kind: "table"; headers: string[]; rows: string[][] }
  | { kind: "link"; href: string; label: string };

export interface Article {
  slug: string;
  title: string;
  summary: string;
  /** Grouping on the index page. */
  category: "Start here" | "Using AgentGuard" | "Billing" | "Operating";
  /** Extra words that should match in search but do not appear in the prose. */
  keywords: string[];
  blocks: Block[];
}

export const ARTICLES: Article[] = [
  {
    slug: "what-is-agentguard",
    title: "What is AgentGuard, and what do I do first?",
    summary:
      "A five-minute orientation: the problem it solves, the words it uses, and the first thing worth doing.",
    category: "Start here",
    keywords: ["intro", "overview", "beginner", "lost", "start", "new"],
    blocks: [
      {
        kind: "text",
        body: "AgentGuard watches AI agents in production. Every time your agent does something — answers a question, calls a tool, spends money on tokens — you send a record of it here. AgentGuard checks that record against rules you set, keeps it so you can look at it later, and tells you when something went wrong.",
      },
      {
        kind: "text",
        body: "The problem it exists for: an agent is non-deterministic, so you cannot test it once and be done. It can leak a customer's email address on Tuesday having behaved perfectly all Monday. You need a recording of what it actually did, and an alarm for when it does something it should not.",
      },
      { kind: "heading", body: "The five words you need" },
      {
        kind: "table",
        headers: ["Word", "What it means here"],
        rows: [
          ["Agent", "One AI system you want to watch. Usually one per feature or service."],
          ["Run", "One execution of that agent: its input, its output, the tools it used, what it cost."],
          ["Policy", "A rule a run must satisfy. For example: must not contain an email address."],
          ["Violation", "A run that broke a policy."],
          ["Replay", "Re-running a past run to see whether a change would have behaved better."],
        ],
      },
      { kind: "heading", body: "What to do first" },
      {
        kind: "text",
        body: "Nothing on the dashboard will show anything until a run arrives, so the first useful step is sending one. That takes about two minutes and does not require an LLM key — you can record a fake run by hand to see the whole thing light up.",
      },
      { kind: "link", href: "/help/quickstart", label: "Quickstart: record your first run" },
      {
        kind: "note",
        tone: "info",
        body: "The checklist at the top of your dashboard tracks this for you. It reads your actual account, so it is never out of date — and it disappears once you are set up.",
      },
    ],
  },
  {
    slug: "quickstart",
    title: "Quickstart: record your first run",
    summary: "Install the SDK, point it at your workspace, and get a run onto the dashboard.",
    category: "Start here",
    keywords: ["install", "sdk", "pip", "api key", "first run", "setup", "python", "download"],
    blocks: [
      {
        kind: "note",
        tone: "info",
        body: "The SDK page does all of this for you: it has a download button and the same code samples already filled in with your API URL and key. This article is the written version.",
      },
      { kind: "link", href: "/sdk", label: "Open the SDK page" },
      {
        kind: "steps",
        items: [
          {
            title: "Get an API key",
            body: "Go to Settings → Connection and press Rotate API key. It is shown once, so copy it now. The server only keeps a hash, so nobody — including you — can read it back later.",
          },
          {
            title: "Install the SDK",
            body: "It is a normal Python package with no heavy dependencies. Download it from the SDK page — it is not on PyPI yet, so pip needs the file.",
          },
          {
            title: "Point it at your workspace",
            body: "Two values: the key you just copied, and the API URL shown in Settings → Connection.",
          },
          {
            title: "Wrap a function",
            body: "Decorate any function that calls an LLM. Every call to it now becomes a run.",
          },
        ],
      },
      {
        kind: "code",
        language: "bash",
        body: "# Download from the SDK page first, then:\npip install ~/Downloads/agentguard-0.2.0.tar.gz",
      },
      {
        kind: "code",
        language: "python",
        body: `import agentguard

agentguard.configure(
    api_key="agk_…",                    # Settings → Connection
    api_url="http://localhost:8000",
)`,
      },
      {
        kind: "code",
        language: "python",
        body: `from agentguard import secure_agent, Policy, track_tool

@secure_agent(
    policies=[
        Policy.no_pii(),                 # no emails, phone numbers, card numbers
        Policy.max_tool_calls(10),       # stop runaway tool loops
        Policy.cost_guard(max_usd=0.50), # cap spend per run
    ],
    model="gpt-4o-mini",
)
def support_agent(question: str) -> str:
    with track_tool("search_docs", query=question):
        ...
    return "the answer"

support_agent("How do I reset my password?")`,
      },
      {
        kind: "text",
        body: "Call the function once and refresh your dashboard. The run appears under Recent activity, and Total runs goes up by one.",
      },
      {
        kind: "text",
        body: "If your agent is an async def, use exactly the same decorator — it awaits the function, so the output, timing, and tool calls it records are the real ones.",
      },
      { kind: "heading", body: "No Python to hand?" },
      {
        kind: "text",
        body: "You can post a run directly and see the same result. This is also the quickest way to prove your API key works.",
      },
      {
        kind: "code",
        language: "bash",
        body: `curl -X POST http://localhost:8000/runs/record \\
  -H "X-API-Key: agk_…" \\
  -H "Content-Type: application/json" \\
  -d '{"input": {"q": "hello"}, "output": {"a": "hi there"}}'`,
      },
      {
        kind: "note",
        tone: "warning",
        body: "Getting 401 Invalid or inactive API key? The key was probably truncated when copying, or you are pointing at a different deployment. Rotate it again and copy the whole string including the agk_ prefix.",
      },
    ],
  },
  {
    slug: "dashboard-tour",
    title: "A tour of every page",
    summary: "What each screen in the sidebar is for, and when you would actually open it.",
    category: "Start here",
    keywords: ["navigation", "sidebar", "pages", "lost", "where", "menu", "tour"],
    blocks: [
      {
        kind: "text",
        body: "The sidebar is roughly in the order you would use it: what happened, what to do about it, and then the settings you rarely touch.",
      },
      {
        kind: "table",
        headers: ["Page", "What it answers", "Open it when"],
        rows: [
          [
            "Dashboard",
            "Is anything on fire right now?",
            "Every morning. It is the summary of everything else.",
          ],
          [
            "Agents",
            "Which systems am I watching?",
            "You are adding a new agent, or checking which one is misbehaving.",
          ],
          [
            "Runs",
            "What exactly did the agent do?",
            "Something looks wrong and you want the specific input and output.",
          ],
          [
            "Replay",
            "Would a change have fixed it?",
            "You have a bad run and want to test a different prompt or policy against it.",
          ],
          [
            "Policies",
            "What counts as a violation?",
            "You want to add, loosen, or tighten a rule.",
          ],
          [
            "Analytics",
            "What are the trends?",
            "Weekly review — volume, violation rate, cost over time.",
          ],
          [
            "Audit Log",
            "Who changed what?",
            "Compliance questions, or working out why a setting is different.",
          ],
          [
            "Admin",
            "Workspace housekeeping",
            "Managing teammates and workspace-level settings.",
          ],
          [
            "Billing",
            "What plan am I on, and am I near the limit?",
            "You are close to your quota, or want to upgrade.",
          ],
          ["Settings", "Keys, team, notifications, integrations", "Initial setup, and rarely after."],
        ],
      },
      { kind: "heading", body: "Reading the dashboard" },
      {
        kind: "list",
        items: [
          "Total runs — everything ever recorded for your workspace.",
          "Active agents — how many distinct agents have been registered.",
          "Violations today — runs in the last 24 hours that broke a policy. This is the number to care about.",
          "Risk score — the share of all runs that had a violation. A steady low number is fine; a jump is worth investigating.",
          "Runs & violations (14d) — volume over time, with violations overlaid so you can see whether a spike in problems tracked a spike in traffic.",
          "Risk heatmap — which agent is responsible for the violations.",
          "Recent activity — the last handful of runs, newest first. Click a run id to open it.",
        ],
      },
      {
        kind: "note",
        tone: "info",
        body: "If everything reads zero, nothing is broken — no runs have arrived yet. The quickstart takes about two minutes.",
      },
      { kind: "link", href: "/help/quickstart", label: "Quickstart: record your first run" },
    ],
  },
  {
    slug: "policies",
    title: "Policies: deciding what counts as a violation",
    summary: "The rule types available, how they are evaluated, and how to roll one out safely.",
    category: "Using AgentGuard",
    keywords: ["rules", "pii", "cost", "guard", "enforce", "monitor", "violation", "llm judge"],
    blocks: [
      {
        kind: "text",
        body: "A policy is a rule every run is checked against. Policies are evaluated when the run is recorded, and a run that fails any of them is marked as a violation.",
      },
      { kind: "heading", body: "Rule types" },
      {
        kind: "table",
        headers: ["Type", "Catches"],
        rows: [
          ["no_pii", "Emails, phone numbers, card numbers, and similar personal data in the output."],
          ["max_tool_calls", "Runaway loops where the agent keeps calling tools."],
          ["cost_guard", "Single runs that spend more than you intended on tokens."],
          ["regex_block", "Anything you can express as a pattern — internal codenames, forbidden phrases."],
          ["llm_judge", "Fuzzy things a pattern cannot catch: rudeness, off-topic answers, unsafe advice."],
        ],
      },
      {
        kind: "note",
        tone: "info",
        body: "llm_judge sends the run to a language model to be graded, so it needs an LLM provider configured and it costs a little per run. The others are local and free.",
      },
      { kind: "heading", body: "Enforce or monitor" },
      {
        kind: "text",
        body: "A workspace is either in enforce mode or monitor mode. In monitor mode violations are recorded but nothing is blocked, which is how you should introduce any new rule: run it for a few days, look at what it flags, and only then switch to enforce. Rolling out a strict rule directly into enforce is the fastest way to break a working agent.",
      },
      { kind: "heading", body: "Severity" },
      {
        kind: "text",
        body: "Severity does not change whether a rule fires — it changes how loudly. Use critical for things that must never happen, and low for things you want to count but not be woken up for.",
      },
    ],
  },
  {
    slug: "runs-and-replay",
    title: "Runs and replay",
    summary: "How to investigate a bad run, and how to test a fix against it before shipping.",
    category: "Using AgentGuard",
    keywords: ["debug", "investigate", "rerun", "regression", "history"],
    blocks: [
      {
        kind: "text",
        body: "Every run stores its input, its output, which tools were used, how much it cost, and which policies passed or failed. The Runs page lists them; filter to only violations when you are hunting a problem rather than browsing.",
      },
      { kind: "heading", body: "Replay" },
      {
        kind: "text",
        body: "Replay takes a run that already happened and re-executes it. It is the answer to 'would this change have helped?' — you have a run that leaked something, you tighten a prompt or add a policy, and you replay the original input to see whether the new setup catches it.",
      },
      {
        kind: "list",
        items: [
          "Replaying against new policies is free and local — it just re-evaluates the stored output.",
          "Replaying with regeneration calls the model again, so it costs tokens and needs an LLM provider configured.",
          "A replay never overwrites the original run. You always keep the evidence of what actually happened.",
        ],
      },
    ],
  },
  {
    slug: "billing",
    title: "Plans, quotas, and upgrading",
    summary: "What each plan includes, what happens at the limit, and how test payments work.",
    category: "Billing",
    keywords: ["plan", "upgrade", "pay", "price", "quota", "limit", "stripe", "invoice", "buy"],
    blocks: [
      {
        kind: "table",
        headers: ["Plan", "Price", "Runs / month", "Includes"],
        rows: [
          ["Free", "$0", "1,000", "One workspace, community support"],
          ["Pro", "$49", "50,000", "Alerting, analytics, five seats"],
          ["Enterprise", "Custom", "Unlimited", "SSO, audit exports, an SLA"],
        ],
      },
      { kind: "heading", body: "Where to see your plan" },
      {
        kind: "text",
        body: "The card at the top of the dashboard shows your plan and how much of your monthly allowance you have used. The bar turns amber at 80% and red once you are at the limit. Billing has the same information plus the full comparison and the upgrade buttons.",
      },
      { kind: "link", href: "/billing", label: "Open plans & billing" },
      { kind: "heading", body: "Upgrading" },
      {
        kind: "text",
        body: "Press Upgrade to Pro on the Billing page. Where that takes you depends on how the deployment is configured:",
      },
      {
        kind: "table",
        headers: ["Setup", "What happens"],
        rows: [
          ["Stripe configured", "You go to Stripe, pay with a real card, and come back upgraded."],
          [
            "Dev mode on",
            "You go to a simulated payment page inside the app. Your plan really changes; no card is charged.",
          ],
          [
            "Neither",
            "Self-serve upgrades are off. The platform owner changes plans from the console instead.",
          ],
        ],
      },
      {
        kind: "note",
        tone: "warning",
        body: "The simulated gateway is clearly labelled as test mode on every screen. If you do not see that label, you are on a real payment page and a real card will be charged.",
      },
      { kind: "heading", body: "Going back to Free" },
      {
        kind: "text",
        body: "Switch to Free on the Billing page. This is only available where self-serve plan changes are — on a Stripe deployment, cancelling has to go through Stripe so the subscription actually stops, rather than just dropping your quota while the charges continue.",
      },
      { kind: "heading", body: "What happens at the quota" },
      {
        kind: "text",
        body: "Runs are counted, not blocked. Going over your allowance does not silently drop data — you will see the bar go red, which is your prompt to upgrade or talk to us.",
      },
    ],
  },
  {
    slug: "dev-mode",
    title: "Dev mode",
    summary: "What it changes, why it is fenced off, and when to use it.",
    category: "Operating",
    keywords: ["testing", "otp", "code", "email", "mock", "sandbox", "test payments"],
    blocks: [
      {
        kind: "text",
        body: "Dev mode makes a deployment testable without external services. It is a switch the platform owner controls from the platform console.",
      },
      {
        kind: "list",
        items: [
          "Sign-in codes are returned in the login API response, so you can sign in without a mail server.",
          "Buying a plan uses the simulated payment gateway, so you can exercise checkout without Stripe.",
        ],
      },
      {
        kind: "note",
        tone: "warning",
        body: "Dev mode is an authentication bypass: anyone who can reach the login endpoint can sign in as any account that exists. It is refused outright in production unless a second setting is also enabled, it logs a warning on every use, and it shows as a banner in the dashboard header. Leave it off on anything real.",
      },
      {
        kind: "text",
        body: "You can tell it is on from the amber Dev mode badge in the top bar.",
      },
    ],
  },
  {
    slug: "credentials",
    title: "API keys and signing in",
    summary: "The three kinds of credential, which one you need, and what to do when one leaks.",
    category: "Operating",
    keywords: ["login", "otp", "token", "session", "password", "rotate", "security", "auth"],
    blocks: [
      {
        kind: "table",
        headers: ["Credential", "Looks like", "Used by"],
        rows: [
          ["API key", "agk_…", "The SDK, your agents, CI. Long-lived until you rotate it."],
          ["Session token", "ags_…", "This dashboard, after you sign in with an email code."],
          ["Console token", "agp_…", "The platform console, after an admin signs in with a password."],
        ],
      },
      { kind: "heading", body: "Signing in to the dashboard" },
      {
        kind: "text",
        body: "Enter your email, and a six-digit code arrives in your inbox. There is no password to remember and nothing to reuse across sites. Codes last ten minutes, work once, and allow five attempts.",
      },
      {
        kind: "text",
        body: "If your address has never been used here before, verifying the code creates the account — there is no separate sign-up form. If the deployment is invite-only, the platform owner has to create your account first.",
      },
      { kind: "heading", body: "If a key leaks" },
      {
        kind: "text",
        body: "Go to Settings → Connection and rotate it. The old key stops working immediately. The server only ever stores a hash, so a leak of the database is not a leak of your keys.",
      },
    ],
  },
  {
    slug: "troubleshooting",
    title: "Troubleshooting",
    summary: "The handful of problems that actually come up, and what to do about each.",
    category: "Operating",
    keywords: ["error", "problem", "broken", "not working", "401", "empty", "fix", "help"],
    blocks: [
      {
        kind: "table",
        headers: ["Symptom", "Usually means", "Fix"],
        rows: [
          [
            "Every number is zero",
            "No runs have been recorded yet.",
            "Follow the quickstart. Nothing is broken.",
          ],
          [
            "Cannot reach API at …",
            "The backend is not running, or the URL is wrong.",
            "Check the API is up, then Settings → Connection.",
          ],
          [
            "401 Invalid or inactive API key",
            "Truncated key, or a key from a different deployment.",
            "Rotate in Settings → Connection and copy the whole string.",
          ],
          [
            "Session expired or revoked",
            "Your dashboard session ran out, or someone revoked it.",
            "Sign in again at /login.",
          ],
          [
            "A dashboard session cannot open the platform console",
            "You tried to reach /platform with a customer login.",
            "The console is a separate product with a separate password login.",
          ],
          [
            "llm_judge policies never fire",
            "No LLM provider is configured.",
            "Ask the operator to set a provider and key.",
          ],
          [
            "No sign-in code arrives",
            "No mail provider configured on this deployment.",
            "Turn on dev mode to test, or configure email.",
          ],
        ],
      },
      {
        kind: "note",
        tone: "info",
        body: "Still stuck? The Audit Log records every configuration change with who made it and when, which usually explains why something started behaving differently.",
      },
    ],
  },
  {
    slug: "faq",
    title: "Frequently asked questions",
    summary: "Short answers to the things people ask before they ask anything else.",
    category: "Start here",
    keywords: ["questions", "answers", "common", "why"],
    blocks: [
      { kind: "heading", body: "Do I need an OpenAI or Gemini key to try this?" },
      {
        kind: "text",
        body: "No. Recording runs and every policy except llm_judge work without any LLM provider. You can record a run by hand with curl and see the whole product work.",
      },
      { kind: "heading", body: "Does AgentGuard sit in front of my agent?" },
      {
        kind: "text",
        body: "No. Your agent runs where it always did, and reports to AgentGuard. If this service is down, your agent keeps working — you just lose the recording for that period.",
      },
      { kind: "heading", body: "Will it slow my agent down?" },
      {
        kind: "text",
        body: "Recording is a single HTTP call after your function returns. Local policies are evaluated server-side. The exception is llm_judge, which calls a model and therefore adds real latency — use it deliberately.",
      },
      { kind: "heading", body: "What happens to my data?" },
      {
        kind: "text",
        body: "Runs are stored in this deployment's own database. Audit log retention is configurable per workspace under Settings → Compliance.",
      },
      { kind: "heading", body: "Can I have more than one workspace?" },
      {
        kind: "text",
        body: "Every account gets a personal workspace automatically. Additional workspaces and teammates are managed from Admin and Settings → Team.",
      },
      { kind: "heading", body: "What is the difference between this and the platform console?" },
      {
        kind: "text",
        body: "This dashboard is for your workspace and your agents. The platform console at /platform is for whoever operates the whole deployment — every customer, every plan. They are separate products with separate logins.",
      },
    ],
  },
];

export const CATEGORIES: Article["category"][] = [
  "Start here",
  "Using AgentGuard",
  "Billing",
  "Operating",
];

export function articleBySlug(slug: string): Article | undefined {
  return ARTICLES.find((a) => a.slug === slug);
}

/** Flatten an article to plain text so search can match body content, not just titles. */
function searchableText(article: Article): string {
  const parts: string[] = [article.title, article.summary, ...article.keywords];
  for (const block of article.blocks) {
    switch (block.kind) {
      case "text":
      case "heading":
      case "note":
        parts.push(block.body);
        break;
      case "code":
        parts.push(block.body);
        break;
      case "list":
        parts.push(...block.items);
        break;
      case "steps":
        parts.push(...block.items.flatMap((i) => [i.title, i.body]));
        break;
      case "table":
        parts.push(...block.headers, ...block.rows.flat());
        break;
      case "link":
        parts.push(block.label);
        break;
    }
  }
  return parts.join(" ").toLowerCase();
}

const INDEX = new Map(ARTICLES.map((a) => [a.slug, searchableText(a)]));

export function searchArticles(query: string): Article[] {
  const q = query.trim().toLowerCase();
  if (!q) return ARTICLES;
  // Every word must appear somewhere, so extra words narrow rather than widen.
  const words = q.split(/\s+/);
  return ARTICLES.filter((a) => {
    const text = INDEX.get(a.slug) ?? "";
    return words.every((w) => text.includes(w));
  });
}
