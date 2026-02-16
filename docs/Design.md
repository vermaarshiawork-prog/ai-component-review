# Enterprise AI Compliance & Risk Assessment Platform

## 1. High-level architecture

- Frontend: React + TypeScript (Submission form, analysis status, report dashboard)
- Backend: FastAPI (API gateway + orchestration)
- Workers: Celery + Redis (background scanning and module execution)
- Database: PostgreSQL (submissions, analyses, findings, audit logs)
- Storage: Local disk or S3-compatible for cloned repos and artifacts
- Integrations: Git clone (read-only), ServiceNow link for escalation
- Plugin framework: Python entrypoint-based modules with clear interfaces
- Observability: Structured audit logs + metrics (e.g., Prometheus)

Data flow:
1. User submits component via frontend.
2. FastAPI validates and creates submission record; enqueues Celery job.
3. Worker clones repo, extracts metadata, runs risk modules, aggregates scores.
4. Findings and report stored in Postgres; dashboard fetches results.
5. Optional escalation via ServiceNow link.

## 2. Folder structure

```
ai-review-platform/
├─ backend/
│  ├─ app/
│  │  ├─ main.py
│  │  ├─ api/
│  │  │  ├─ submissions.py
│  │  │  ├─ analyses.py
│  │  │  └─ reports.py
│  │  ├─ services/
│  │  │  ├─ validation.py
│  │  │  ├─ repo_scanner.py
│  │  │  ├─ scoring.py
│  │  │  └─ audit.py
│  │  ├─ models/
│  │  │  ├─ ai_assessment.py
│  │  │  ├─ db.py
│  │  │  └─ orm.py
│  │  ├─ risk_modules/
│  │  │  ├─ base.py
│  │  │  ├─ integration_api.py
│  │  │  ├─ mcp_server.py
│  │  │  ├─ telemetry.py
│  │  │  ├─ playwright.py
│  │  │  ├─ observability.py
│  │  │  ├─ oss_dependencies.py
│  │  │  ├─ license_eval.py
│  │  │  ├─ embedded_artifacts.py
│  │  │  ├─ ai_provider.py
│  │  │  ├─ training_data.py
│  │  │  ├─ privacy_pii.py
│  │  │  ├─ residency.py
│  │  │  ├─ retention_policy.py
│  │  │  └─ security_vulns.py
│  │  ├─ jobs/
│  │  │  ├─ tasks.py
│  │  │  └─ celery_app.py
│  │  ├─ config/
│  │  │  ├─ settings.py
│  │  │  └─ policies.yaml
│  │  └─ utils/
│  │     ├─ git.py
│  │     ├─ parsing.py
│  │     └─ files.py
│  ├─ requirements.txt
│  ├─ alembic/
│  │  └─ migrations/
│  └─ README.md
├─ frontend/
│  ├─ src/
│  │  ├─ App.tsx
│  │  ├─ components/
│  │  │  ├─ SubmissionForm.tsx
│  │  │  ├─ AnalysisStatus.tsx
│  │  │  └─ ReportDashboard.tsx
│  │  ├─ api/
│  │  │  └─ client.ts
│  │  └─ types/
│  │     └─ index.ts
│  ├─ package.json
│  └─ README.md
├─ infra/
│  ├─ docker-compose.yml
│  └─ k8s/
│     ├─ deployment.yaml
│     └─ secrets.yaml
├─ docs/
│  └─ Design.md
└─ README.md
```

## 3. Database schema (PostgreSQL)

Tables:
- submissions(id, component_name, version, business_purpose, data_processing, deployment_info, repo_url, created_at, status)
- repositories(id, submission_id, commit_hash, default_branch, cloned_path)
- analyses(id, submission_id, started_at, completed_at, overall_score, overall_level, decision, escalated)
- findings(id, analysis_id, module_key, score, level, title, description, evidence_path, evidence_snippet)
- modules(id, key, name, category, weight, enabled, version)
- ai_component_assessments(id, analysis_id, json_blob)
- audit_logs(id, submission_id, analysis_id, actor, action, details_json, created_at)

Keys/indexes on submission_id, analysis_id for joins.

## 4. Plugin interface design (risk modules)

- Risk modules implement a common interface:
  - key: string
  - name: string
  - category: enum
  - weight: float
  - run(context) -> ModuleResult

ModuleResult:
- score: 0-100
- level: GREEN/YELLOW/RED
- findings: list of Finding
- evidence: paths/snippets

Registration:
- Entry-point or explicit registry in `policies.yaml` with enable/disable per policy.

## 5. Background job orchestration

- Celery app configured with Redis broker.
- Tasks:
  - clone_repo(submission_id)
  - analyze_repo(submission_id)
  - run_modules(analysis_id)
  - aggregate_scores(analysis_id)
- Retries with backoff on network errors.
- Idempotent operations using checkpoints.

## 6. Repository scanning strategy

- Clone read-only via SSH or HTTPS.
- Identify language and framework via files (package.json, pyproject.toml, pom.xml, etc.).
- Parse dependency manifests with parsers for each ecosystem.
- Detect AI integration via known SDK imports, config files, environment variables.
- Scan telemetry/observability via config (OpenTelemetry, Datadog, Splunk, ELK), log formats.
- Static analysis only (no executing code).

## 7. AI component detection strategy

- Heuristics:
  - Imports of AI SDKs (openai, anthropic, langchain, bedrock, azure-openai).
  - Config keys (API_KEY, model names).
  - Presence of prompts, embedding indexes, model files.
- Populate AIComponentAssessment model with evidence locations (file paths, lines).
- Cross-check vendor against approved registry.

## 8. Risk scoring formula

- Each module returns 0-100 score.
- Weighted aggregation per category:
  - overall_score = sum(module.score * module.weight) / sum(weights)
- Level mapping:
  - 0-33: GREEN
  - 34-66: YELLOW
  - 67-100: RED
- Overrides:
  - Any CVSS > 7 finding → overall RED.
  - Non-applicable checks → set score=0, level=GREEN unless policy dictates otherwise.
- Explainability:
  - Store reasons and evidence for each score in audit trail.

## 9. Report generation structure

- Report JSON:
  - submission
  - repo_metadata
  - analysis_summary(overall_score, level)
  - module_results[{key, score, level, findings, evidence}]
  - ai_component_assessment
  - recommendations[{title, remediation, priority}]
  - audit_trail
- Frontend renders:
  - Color-coded dashboard
  - Drill-down per module
  - Export PDF/JSON
  - ServiceNow escalation link

## 10. Audit logging design

- Structured logs at every decision point:
  - Validation events
  - Repo clone and parse steps
  - Module execution with inputs/outputs
  - Scoring computation with weights
- Persist to audit_logs table (JSON details)
- Correlation IDs per submission/analysis
- Retention configurable via policies.yaml

## 11. Future extensibility

- Policy-driven enabling/disabling modules and weights via `policies.yaml`.
- Versioned module interfaces to allow upgrades.
- New ecosystems supported by additional parsers.
- Multi-repo monorepo support.
- Webhooks to re-run scans on commits/tags.
- RBAC and SSO for user authentication later.

---

This document defines the architecture and design for a robust, extensible enterprise compliance platform that meets the specified requirements.
