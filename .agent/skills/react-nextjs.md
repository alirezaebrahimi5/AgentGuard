# React & Next.js Skill

Project guide for frontend work. Pair with aitmpl skills below.

| aitmpl Skill | Path | Invoke |
|--------------|------|--------|
| React Dev | `.claude/skills/react-dev/` | `/react-dev` |
| Next.js Best Practices | `.claude/skills/nextjs-best-practices/` | `/nextjs-best-practices` |
| Next.js App Router | `.claude/skills/nextjs-app-router-patterns/` | `/nextjs-app-router-patterns` |
| React Best Practices | `.claude/skills/react-best-practices/` | `/react-best-practices` |
| UI/UX Pro Max | `.claude/skills/ui-ux-pro-max/` | `/ui-ux-pro-max` |

## Stack Defaults

- Next.js 15+ App Router
- React 19 — Server Components default
- TypeScript strict mode
- Tailwind CSS or project design system
- Vitest + Testing Library; Playwright for e2e

## Real-Engineer Rules

- **Server Components first** — `'use client'` only for interactivity
- **No fetching waterfalls** — parallel `Promise.all` in server components
- **Typed API contracts** — shared types with backend (OpenAPI or tRPC)
- **Every async view** needs loading, error, and empty states
- **Accessibility** — WCAG 2.1 AA non-negotiable on user-facing UI

**Push back on:**
- `useEffect` for data that should be server-fetched
- Prop drilling past 2 levels without context or composition
- Client bundles bloated with server-only libraries
- Missing error boundaries on route segments
- Forms without validation and accessible error messages

## Rendering Strategy

| Route type | Strategy |
|------------|----------|
| Marketing / docs | Static |
| Dashboard data | RSC + Suspense + streaming |
| Personalized | SSR or RSC per request |
| Interactive widget | Client component island |

## Component Checklist

- [ ] Props typed with TypeScript interfaces
- [ ] Keyboard accessible
- [ ] Loading / error / empty states
- [ ] Responsive (mobile-first)
- [ ] No layout shift on load
- [ ] Tests: render + key interactions

## Next.js App Router Structure

```
app/
  (marketing)/
    page.tsx
  (dashboard)/
    layout.tsx
    loading.tsx
    error.tsx
    users/
      page.tsx          # Server Component — fetch here
      [id]/
        page.tsx
components/
  ui/                   # primitives
  features/             # domain components
lib/
  api.ts                # typed fetch helpers
```

## Design System Lookup

```bash
python3 .claude/skills/ui-ux-pro-max/scripts/search.py "saas dashboard" --design-system -p "AppName"
```

## Collaborate With

- **UI/UX Designer** — review before ship
- **Python/FastAPI** — API types and streaming endpoints
- **Tester** — component + e2e tests
- **Real Engineer** — challenge client-heavy architectures
