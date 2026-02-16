# Governance Dashboard UI (React + TypeScript)

This UI is a risk monitoring console for engineering teams to submit components and track compliance review status.

## Pages

1. Submission Page
   - Guided structured form with validation hints and field explanations
   - On submit, triggers backend workflow and navigates to Analysis Progress

2. Analysis Progress Page
   - Visual workflow tracker: SUBMITTED → VALIDATED → SCANNED → ANALYZED → AGGREGATED → COMPLETED
   - Live polling of `/submissions/{id}/status`
   - Actions: rerun failed stage, cancel, navigate to dashboard/report when completed

3. Risk Dashboard
   - Overall risk indicator (Green/Yellow/Red)
   - Module-level risk cards (Architecture, Open Source, AI Governance, Privacy, Security)
   - Expandable findings per module

4. Detailed Findings Page
   - Evidence and recommendations per module

5. Report Page
   - Exportable JSON view
   - "Request Compliance Review" placeholder button (ServiceNow)

## Tech and Architecture
- React + TypeScript (Vite)
- Component-driven: reusable `StatusBadge`, `RiskIndicator`, `ModuleCard`
- Separate API service layer (`src/services/api.ts`)
- Types in `src/types/api.ts` aligned to backend OpenAPI
- Routing via `react-router-dom`

## Setup

```bash
# macOS zsh
cd frontend
npm install

# Run dev server
npm run dev

# Optional: set API base URL (default http://localhost:8000)
export VITE_API_BASE_URL="http://localhost:8000"
```

## Notes
- Ensure FastAPI backend is running on the configured base URL and CORS is enabled for local dev.
- Submission ID is stored in `localStorage` and used by progress/dashboard/findings/report pages.
