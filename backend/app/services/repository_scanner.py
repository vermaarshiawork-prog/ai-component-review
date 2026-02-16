from __future__ import annotations
"""
Repository Scanner Service

Compliance intelligence extractor that performs static analysis only.
- Safe git clone (no code execution)
- Detect project type (Node/Python/Java)
- Extract dependency manifests
- Detect AI integrations (openai, anthropic, langchain, llamaindex, azure openai, bedrock)
- Detect telemetry & observability signals (logging, analytics SDKs, monitoring exporters)
- Detect test automation risks (playwright)
- Detect configuration risks (env vars, secrets patterns)
- Detect possible PII patterns in code samples
- Produce structured RepositoryContext output

Extensible: detectors implemented as functions; easy to add new ones.
"""

import os
import re
import json
import shutil
from typing import Dict, List, Optional, Tuple, Iterable
from dataclasses import dataclass, field

from git import Repo  # GitPython


# -----------------------------
# Data models
# -----------------------------

@dataclass
class Evidence:
    path: str
    match: str


@dataclass
class RepositoryContext:
    project_type: Optional[str] = None  # node|python|java|unknown
    dependencies: Dict[str, str] = field(default_factory=dict)  # name -> version
    ai_providers_detected: List[str] = field(default_factory=list)
    telemetry_tools: List[str] = field(default_factory=list)
    observability_tools: List[str] = field(default_factory=list)
    test_frameworks: List[str] = field(default_factory=list)
    possible_sensitive_patterns: List[str] = field(default_factory=list)
    config_files: List[str] = field(default_factory=list)
    evidence_map: Dict[str, List[Evidence]] = field(default_factory=dict)


# -----------------------------
# Helpers
# -----------------------------

READ_TEXT_EXTS = {".js", ".ts", ".tsx", ".py", ".java", ".json", ".yaml", ".yml", ".toml", ".env", ".properties"}
MAX_FILE_BYTES = 256 * 1024  # read first 256KB per file


def safe_read_text(path: str) -> Optional[str]:
    try:
        if not os.path.isfile(path):
            return None
        _, ext = os.path.splitext(path)
        if ext.lower() not in READ_TEXT_EXTS:
            return None
        with open(path, "rb") as f:
            blob = f.read(MAX_FILE_BYTES)
        # attempt to decode as utf-8 with fallback
        try:
            return blob.decode("utf-8", errors="ignore")
        except Exception:
            return None
    except Exception:
        return None


def add_evidence(ctx: RepositoryContext, key: str, path: str, match: str) -> None:
    ctx.evidence_map.setdefault(key, []).append(Evidence(path=path, match=match))


def walk_files(root: str) -> Iterable[str]:
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            yield os.path.join(dirpath, fn)


# -----------------------------
# Clone repository safely
# -----------------------------

def clone_repo(repo_url: str, workdir: str) -> Tuple[str, Dict[str, str]]:
    """Clone repo into workdir/<repo_name>. Returns (repo_path, metadata).
    No code execution is performed.
    """
    os.makedirs(workdir, exist_ok=True)
    repo_name = os.path.splitext(os.path.basename(repo_url.rstrip("/")))[0]
    dest = os.path.join(workdir, repo_name)
    if os.path.exists(dest):
        # Fresh clone to avoid stale state
        shutil.rmtree(dest)
    repo = Repo.clone_from(repo_url, dest, no_checkout=False, multi_options=["--no-recurse-submodules"])  # ensure no submodules
    head = repo.head.commit.hexsha if repo.head and repo.head.is_valid() else None
    default_branch = None
    try:
        default_branch = repo.active_branch.name
    except Exception:
        default_branch = None
    return dest, {"commit": head, "default_branch": default_branch}


# -----------------------------
# Project detection & dependencies
# -----------------------------

def detect_project_type(repo_path: str) -> Optional[str]:
    if os.path.exists(os.path.join(repo_path, "package.json")):
        return "node"
    if os.path.exists(os.path.join(repo_path, "requirements.txt")) or os.path.exists(os.path.join(repo_path, "pyproject.toml")):
        return "python"
    if os.path.exists(os.path.join(repo_path, "pom.xml")) or os.path.exists(os.path.join(repo_path, "build.gradle")) or os.path.exists(os.path.join(repo_path, "settings.gradle")):
        return "java"
    return None


def extract_dependencies(repo_path: str, project_type: Optional[str], ctx: RepositoryContext) -> None:
    if project_type == "node":
        pkg_path = os.path.join(repo_path, "package.json")
        if os.path.exists(pkg_path):
            try:
                data = json.load(open(pkg_path))
                for section in ("dependencies", "devDependencies", "peerDependencies"):
                    for k, v in data.get(section, {}).items():
                        ctx.dependencies[k] = v
                ctx.config_files.append("package.json")
            except Exception:
                pass
    elif project_type == "python":
        req_path = os.path.join(repo_path, "requirements.txt")
        if os.path.exists(req_path):
            ctx.config_files.append("requirements.txt")
            try:
                for line in open(req_path, "r", encoding="utf-8", errors="ignore"):
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    # simple pkg==version split
                    if "==" in line:
                        name, ver = line.split("==", 1)
                        ctx.dependencies[name.strip()] = ver.strip()
                    else:
                        ctx.dependencies[line] = "*"
            except Exception:
                pass
        pyproj = os.path.join(repo_path, "pyproject.toml")
        if os.path.exists(pyproj):
            ctx.config_files.append("pyproject.toml")
            # naive parse: collect lines with "name =" and dependencies arrays
            text = safe_read_text(pyproj)
            if text:
                for m in re.finditer(r"(?m)^\s*name\s*=\s*\"([^\"]+)\"", text):
                    add_evidence(ctx, "python.project", pyproj, m.group(0))
                for m in re.finditer(r"(?s)\[tool\.poetry\.dependencies\](.*?)\n\[", text):
                    block = m.group(1)
                    for dep in re.findall(r"(?m)^\s*([\w\-_.]+)\s*=\s*\"?([^\"\n]+)\"?", block):
                        ctx.dependencies[dep[0]] = dep[1]
    elif project_type == "java":
        pom = os.path.join(repo_path, "pom.xml")
        if os.path.exists(pom):
            ctx.config_files.append("pom.xml")
            text = safe_read_text(pom)
            if text:
                for m in re.finditer(r"<dependency>\s*<groupId>([^<]+)</groupId>\s*<artifactId>([^<]+)</artifactId>\s*<version>([^<]+)</version>", text):
                    name = f"{m.group(1)}:{m.group(2)}"
                    ctx.dependencies[name] = m.group(3)
        gradle = os.path.join(repo_path, "build.gradle")
        if os.path.exists(gradle):
            ctx.config_files.append("build.gradle")
            text = safe_read_text(gradle)
            if text:
                for m in re.finditer(r"implementation\s+['\"]([^:'\"]+):([^:'\"]+):([^'\"]+)['\"]", text):
                    name = f"{m.group(1)}:{m.group(2)}"
                    ctx.dependencies[name] = m.group(3)


# -----------------------------
# Detectors
# -----------------------------

AI_DEP_PATTERNS = {
    "openai": [r"\bopenai\b", r"@openai/", r"openai-python"],
    "anthropic": [r"\banthropic\b"],
    "langchain": [r"\blangchain\b"],
    "llamaindex": [r"\bllamaindex\b", r"\bgpt_index\b"],
    "azure_openai": [r"azure[-_ ]?openai", r"AzureOpenAI"],
    "bedrock": [r"\bbedrock\b", r"aws[-_ ]?bedrock"],
}

TELEMETRY_PATTERNS = {
    "logging": [r"winston", r"bunyan", r"log4j", r"slf4j", r"python\s+logging", r"structlog", r"pino"],
    "analytics": [r"segment", r"mixpanel", r"amplitude", r"ga4", r"google-analytics"],
    "monitoring": [r"opentelemetry", r"otel", r"prometheus", r"datadog", r"newrelic", r"splunk", r"elk"]
}

TEST_PATTERNS = {
    "playwright": [r"\bplaywright\b"]
}

CONFIG_PATTERNS = {
    "env_vars": [r"process\.env\.[A-Z_][A-Z0-9_]*", r"os\.environ\[['\"][A-Z_][A-Z0-9_]*['\"]\]"],
    "secrets": [r"AWS_SECRET_ACCESS_KEY", r"AKIA[0-9A-Z]{16}", r"(?i)api[_-]?key", r"(?i)secret", r"(?i)password"]
}

PII_PATTERNS = {
    "email": [r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"],
    "ssn": [r"(?<!\d)(\d{3}-\d{2}-\d{4})(?!\d)"],
    "credit_card": [r"\b(?:\d[ -]*?){13,16}\b"],
}


def match_patterns(text: str, patterns: List[str]) -> List[str]:
    hits = []
    for pat in patterns:
        for m in re.finditer(pat, text):
            snippet = text[max(0, m.start()-40): m.end()+40]
            hits.append(snippet.strip())
            if len(hits) >= 5:  # cap evidence per file
                return hits
    return hits


def detect_ai_integrations(ctx: RepositoryContext, repo_path: str) -> None:
    # By dependencies
    for dep in ctx.dependencies.keys():
        dep_lc = dep.lower()
        for provider, pats in AI_DEP_PATTERNS.items():
            if any(p in dep_lc for p in [p.lower() for p in [provider] + pats]):
                if provider not in ctx.ai_providers_detected:
                    ctx.ai_providers_detected.append(provider)
                    add_evidence(ctx, f"ai.{provider}", "package/dependencies", dep)
    # By code scan
    for path in walk_files(repo_path):
        text = safe_read_text(path)
        if not text:
            continue
        for provider, pats in AI_DEP_PATTERNS.items():
            hits = match_patterns(text, pats)
            for h in hits:
                if provider not in ctx.ai_providers_detected:
                    ctx.ai_providers_detected.append(provider)
                add_evidence(ctx, f"ai.{provider}", path, h)


def detect_telemetry_observability(ctx: RepositoryContext, repo_path: str) -> None:
    for path in walk_files(repo_path):
        text = safe_read_text(path)
        if not text:
            continue
        # telemetry
        tel_hits = []
        for cat, pats in TELEMETRY_PATTERNS.items():
            hits = match_patterns(text, pats)
            if hits:
                tel_hits.extend([f"{cat}:{h[:80]}" for h in hits])
                add_evidence(ctx, f"telemetry.{cat}", path, hits[0])
        if tel_hits:
            for th in tel_hits:
                tool = th.split(":", 1)[0]
                if tool not in ctx.telemetry_tools:
                    ctx.telemetry_tools.append(tool)
        # observability (reuse monitoring category)
        mon_hits = match_patterns(text, TELEMETRY_PATTERNS["monitoring"])
        if mon_hits:
            if "monitoring" not in ctx.observability_tools:
                ctx.observability_tools.append("monitoring")
            add_evidence(ctx, "observability.monitoring", path, mon_hits[0])


def detect_test_automation(ctx: RepositoryContext, repo_path: str) -> None:
    # dependencies
    for dep in ctx.dependencies.keys():
        if "playwright" in dep.lower():
            if "playwright" not in ctx.test_frameworks:
                ctx.test_frameworks.append("playwright")
            add_evidence(ctx, "test.playwright", "package/dependencies", dep)
    # code
    for path in walk_files(repo_path):
        text = safe_read_text(path)
        if not text:
            continue
        hits = match_patterns(text, TEST_PATTERNS["playwright"])
        if hits:
            if "playwright" not in ctx.test_frameworks:
                ctx.test_frameworks.append("playwright")
            add_evidence(ctx, "test.playwright", path, hits[0])


def detect_config_risks(ctx: RepositoryContext, repo_path: str) -> None:
    # config files
    for cfg in (".env", "config.yml", "application.yml", "application.properties"):
        p = os.path.join(repo_path, cfg)
        if os.path.exists(p):
            ctx.config_files.append(cfg)
            text = safe_read_text(p)
            if text:
                for pat in CONFIG_PATTERNS["secrets"]:
                    hits = match_patterns(text, [pat])
                    if hits:
                        add_evidence(ctx, "config.secrets", p, hits[0])
    # env vars & secrets in code
    for path in walk_files(repo_path):
        text = safe_read_text(path)
        if not text:
            continue
        env_hits = match_patterns(text, CONFIG_PATTERNS["env_vars"])
        for h in env_hits:
            add_evidence(ctx, "config.env_vars", path, h)
        sec_hits = match_patterns(text, CONFIG_PATTERNS["secrets"])
        for h in sec_hits:
            add_evidence(ctx, "config.secrets", path, h)
        if env_hits or sec_hits:
            if "config_risks" not in ctx.possible_sensitive_patterns:
                ctx.possible_sensitive_patterns.append("config_risks")


def detect_pii_patterns(ctx: RepositoryContext, repo_path: str) -> None:
    for path in walk_files(repo_path):
        text = safe_read_text(path)
        if not text:
            continue
        for label, pats in PII_PATTERNS.items():
            hits = match_patterns(text, pats)
            for h in hits:
                add_evidence(ctx, f"pii.{label}", path, h)
                tag = f"pii_{label}"
                if tag not in ctx.possible_sensitive_patterns:
                    ctx.possible_sensitive_patterns.append(tag)


# -----------------------------
# Main scanner entrypoint
# -----------------------------

def scan_repository(repo_url: str, workdir: str) -> Tuple[RepositoryContext, Dict[str, str], str]:
    """
    Clone repo and run detectors, returning (context, repo_metadata, repo_path).
    """
    repo_path, repo_meta = clone_repo(repo_url, workdir)
    ctx = RepositoryContext()
    # Project type & dependencies
    proj = detect_project_type(repo_path)
    ctx.project_type = proj or "unknown"
    extract_dependencies(repo_path, proj, ctx)
    # Detectors
    detect_ai_integrations(ctx, repo_path)
    detect_telemetry_observability(ctx, repo_path)
    detect_test_automation(ctx, repo_path)
    detect_config_risks(ctx, repo_path)
    detect_pii_patterns(ctx, repo_path)
    return ctx, repo_meta, repo_path
