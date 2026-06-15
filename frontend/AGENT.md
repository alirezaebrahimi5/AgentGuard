# Frontend Agent

React 19 + Next.js App Router. **Load `.agent/skills/real-engineer.md` first.**

## Primary Skills

| Guide | aitmpl |
|-------|--------|
| `.agent/skills/react-nextjs.md` | `/react-dev` `/nextjs-best-practices` `/nextjs-app-router-patterns` `/react-best-practices` |
| `.agent/skills/ui-ux-designer.md` | `/ui-ux-pro-max` |
| `.agent/skills/tester.md` | — |
| `.agent/skills/development.md` | — |

## Real-Engineer Defaults

- Server Components first; client islands only when needed
- Every async view: loading + error + empty states
- WCAG 2.1 AA — not optional
- Typed props; no `any`
- Challenge `useEffect` data fetching — prefer server fetch

## Focus

- Next.js App Router with RSC default
- Accessible components: keyboard, aria, contrast, focus
- Mobile-first, 44×44px touch targets
- Shared types with FastAPI backend (OpenAPI codegen or manual)
- Streaming UI for LLM responses (`useChat` / SSE)

## Before Building UI

1. Confirm design spec or run `/ui-ux-pro-max`
2. Define component API (props, variants, states)
3. Plan tests: render, interaction, accessibility

## Quality Gate

- [ ] WCAG 2.1 AA pass
- [ ] Works on mobile viewport
- [ ] No layout shift on load
- [ ] Error boundary on route segment
- [ ] Component + e2e tests pass
