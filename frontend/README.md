# AgentGuard Frontend (Next.js 15)

Production dashboard — dark-first, Linear/Sentry-inspired. React 19 + Next.js 15 App
Router + Tailwind + shadcn-style components + Recharts.

## Run

```bash
cd frontend
npm install --legacy-peer-deps
cp .env.local.example .env.local   # optional; defaults point at localhost:8000
npm run dev                        # http://localhost:3000
```

The backend must be running (`cd backend && uvicorn app.main:app --reload`). Connect
with the seeded demo key `agk_demo_local_key` (prefilled). Change it any time in
**Settings → Connection**.

## Screens
Dashboard · Agents · Runs explorer (split view + JSON viewer + comments) · Replay
(side-by-side diff) · Policies (templates + form/JSON editor + versioning + test panel) ·
Analytics (Recharts) · Audit log (CSV export) · Settings (connection, billing, team,
notifications, integrations) · Onboarding.

## Design tokens
Dark + light themes via CSS variables in `app/globals.css` (teal accent on slate).
Toggle in the top bar. Sidebar is collapsible.

## Build

```bash
npm run build
```
