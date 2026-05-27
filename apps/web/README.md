# Web App

This workspace now serves a runnable first dashboard page for the Enterprise Trust Readiness Platform.

The source of truth is the TypeScript tree under `src/`. The local scripts transpile those files into browser-ready JavaScript without introducing an external bundler.

## Commands

- `npm run dev` transpiles the TypeScript source into `apps/web/.dev` and starts a local static server
- `npm run build` transpiles a previewable bundle into `apps/web/dist`
- `npm run preview` serves the built output from `apps/web/dist`
- `npm test` runs the frontend view-model tests

## Runtime configuration

The frontend does not proxy the backend. It reads the API runtime directly from query params or `window.__ETRP_CONFIG__`.

- `?api=http://127.0.0.1:8000`
- `?repo=repo_demo`
- `?mode=default`

## Current first-page surfaces

- overall trust readiness hero
- supporting scorecard
- top findings
- prioritized remediation queue
- recommended next actions
