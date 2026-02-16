# AI Compliance Workflow API

This API controls the compliance workflow. It does not perform analysis directly; it enqueues background tasks and exposes status and reports.

Base URL: `http://localhost:8000`

## Endpoints

### POST /submissions
Create a submission and start the workflow.

Request:
```json
{
  "component_name": "My AI Component",
  "version": "1.2.3",
  "business_purpose": "Generate code suggestions for developers to improve productivity in IDE.",
  "data_processing": "Processes source code snippets, no PII; telemetry events aggregated.",
  "deployment_info": "Deployed on Kubernetes in eu-central-1.",
  "repo_url": "https://github.com/example/my-ai-component.git"
}
```

Response (201):
```json
{
  "id": "0d78b8f2-1f0c-4b90-9c6a-8c20e4a2de01",
  "status": "SUBMITTED"
}
```

### GET /submissions/{id}/status
Returns the current workflow stage and last update time.

Response (200):
```json
{
  "stage": "VALIDATED",
  "last_update_time": "2026-02-13T10:21:33.245Z"
}
```

### GET /submissions/{id}/report
Returns the compliance report JSON (only when status == COMPLETED).

Response (200):
```json
{
  "report": {
    "submission": {
      "id": "0d78b8f2-1f0c-4b90-9c6a-8c20e4a2de01",
      "component_name": "My AI Component",
      "version": "1.2.3",
      "business_purpose": "...",
      "data_processing": "...",
      "deployment_info": "...",
      "repo_url": "https://github.com/example/my-ai-component.git",
      "status": "COMPLETED"
    },
    "repo_metadata": {
      "commit": "abc123def",
      "default_branch": "main"
    },
    "analysis_summary": {
      "overall_score": 62,
      "overall_level": "YELLOW",
      "reasons": ["Weighted aggregation across module categories"]
    },
    "module_results": [
      {
        "category": "ai_governance",
        "level": "YELLOW",
        "findings_count": 2,
        "findings": [
          {
            "title": "AI provider detected: openai",
            "description": "Detected AI provider integration: openai...",
            "evidence_path": "src/index.ts",
            "cvss": null
          }
        ],
        "recommendation": "Validate approved AI vendors/models..."
      }
    ],
    "ai_component_assessment": {
      "component_name": "My AI Component",
      "version": "1.2.3",
      "license": "Apache-2.0",
      "primary_use_cases": ["codegen"],
      "supported_providers": ["OpenAI", "Azure OpenAI"],
      "data_flow_type": "transit",
      "telemetry_structure": {
        "collected_fields": ["event", "duration"],
        "opt_in_method": "config flag",
        "opt_out_method": "env var",
        "retention_days": 30,
        "destinations": ["datadog"]
      },
      "account_requirement": true,
      "admin_controls": ["model_allowlist"],
      "dependencies_and_licenses": [
        { "package": "openai", "version": "1.0.0", "license": "MIT" }
      ],
      "security_claims": ["TLS"],
      "retention_policy": "30 days",
      "risk_flags": ["telemetry"],
      "evidence_location": { "provider_docs": "docs/ai.md" }
    },
    "recommendations": [
      {
        "title": "ServiceNow escalation",
        "remediation": "If issues persist...",
        "priority": "Medium",
        "link": null
      }
    ],
    "audit_trail": [
      {
        "actor": "system",
        "action": "validation_result",
        "details": { "status": "VALID", "reasons": [] },
        "timestamp": "2026-02-13T10:21:33.245Z"
      }
    ]
  }
}
```

### POST /submissions/{id}/rerun
Rerun only the failed stage; does not restart completed stages.

Response (200):
```json
{ "stage_triggered": "REPOSITORY_SCAN" }
```

### POST /submissions/{id}/cancel
Cancel pending background tasks.

Response (200):
```json
{ "status": "cancelled" }
```

## Error responses
- 404 Not Found: Submission or report not found
- 409 Conflict: Report not available until COMPLETED, or submission already completed
- 400 Bad Request: Unable to determine rerun stage

## OpenAPI
A full OpenAPI description is available in `docs/openapi.yaml`.
