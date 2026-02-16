from __future__ import annotations
"""
Validation Engine

Decision gate before analysis. Validates both submission quality and repository
accessibility/suitability. No scoring here.

Returns ValidationResult:
- status: VALID | NEEDS_CORRECTION | REJECTED
- reasons: list[str]
- safe_to_scan: bool
- message_for_user: str
"""

import os
import re
import shutil
from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from git import Repo  # GitPython

TEXT_EXTS = {".js", ".ts", ".tsx", ".py", ".java", ".go", ".rb", ".c", ".cpp", ".cs", ".php", ".m", ".swift", ".json", ".yaml", ".yml", ".toml", ".md"}
SAFE_SIZE_BYTES = 200 * 1024 * 1024  # 200 MB total repo size threshold


class ValidationStatus(str, Enum):
    VALID = "VALID"
    NEEDS_CORRECTION = "NEEDS_CORRECTION"
    REJECTED = "REJECTED"


@dataclass
class ValidationResult:
    status: ValidationStatus
    reasons: List[str] = field(default_factory=list)
    safe_to_scan: bool = False
    message_for_user: str = ""
    repo_metadata: Optional[Dict[str, str]] = None


# -----------------------------
# Form validation
# -----------------------------

MANDATORY_FIELDS = [
    "component_name",
    "version",
    "business_purpose",
    "data_processing",
    "deployment_info",
    "repo_url",
]

REPO_URL_RE = re.compile(r"^(https?://|git@)[^\s]+\.(git|[^\s]+)$")


def validate_form(data: Dict[str, str]) -> Tuple[ValidationStatus, List[str]]:
    reasons: List[str] = []

    # Mandatory fields
    for field in MANDATORY_FIELDS:
        val = (data.get(field) or "").strip()
        if not val:
            reasons.append(f"Missing mandatory field: {field}")

    # Business purpose length
    bp = (data.get("business_purpose") or "").strip()
    if len(bp) <= 30:
        reasons.append("Business purpose must be longer than 30 characters")

    # Deployment info
    di = (data.get("deployment_info") or "").strip()
    if not di:
        reasons.append("Deployment information is required")

    # Repo URL format
    repo_url = (data.get("repo_url") or "").strip()
    if not REPO_URL_RE.match(repo_url):
        reasons.append("Repository URL format appears invalid (expect https://... or git@...)")

    if reasons:
        return ValidationStatus.NEEDS_CORRECTION, reasons
    return ValidationStatus.VALID, reasons


# -----------------------------
# Repository pre-check
# -----------------------------

def _count_files_and_size(root: str) -> Tuple[int, int, int]:
    total_files = 0
    text_files = 0
    total_size = 0
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            try:
                st = os.stat(fp)
                total_size += st.st_size
            except Exception:
                pass
            total_files += 1
            _, ext = os.path.splitext(fn)
            if ext.lower() in TEXT_EXTS:
                text_files += 1
    return total_files, text_files, total_size


def _looks_archived(root: str) -> bool:
    # Heuristic: README contains 'archived' or 'deprecated'
    for name in ("README.md", "README", "README.txt"):
        fp = os.path.join(root, name)
        if os.path.exists(fp):
            try:
                txt = open(fp, "r", encoding="utf-8", errors="ignore").read()
                if re.search(r"(?i)archived|deprecated", txt):
                    return True
            except Exception:
                pass
    return False


def repo_precheck(repo_url: str, temp_dir: str = "/tmp") -> Tuple[ValidationStatus, List[str], bool, Optional[Dict[str, str]]]:
    reasons: List[str] = []
    safe_to_scan = False
    meta: Optional[Dict[str, str]] = None

    # Attempt shallow clone
    os.makedirs(temp_dir, exist_ok=True)
    repo_name = os.path.splitext(os.path.basename(repo_url.rstrip("/")))[0]
    dest = os.path.join(temp_dir, f"ai_review_{repo_name}")
    if os.path.exists(dest):
        shutil.rmtree(dest)
    try:
        repo = Repo.clone_from(repo_url, dest, multi_options=["--depth=1", "--no-recurse-submodules"])  # shallow clone
        head = repo.head.commit.hexsha if repo.head and repo.head.is_valid() else None
        default_branch = None
        try:
            default_branch = repo.active_branch.name
        except Exception:
            default_branch = None
        meta = {"commit": head, "default_branch": default_branch}
    except Exception as e:
        reasons.append(f"Repository unreachable: {e}")
        return ValidationStatus.NEEDS_CORRECTION, reasons, False, None

    # Empty check
    total_files, text_files, total_size = _count_files_and_size(dest)
    if total_files == 0:
        reasons.append("Repository appears empty")
        return ValidationStatus.NEEDS_CORRECTION, reasons, False, meta

    # Source code presence
    if text_files == 0:
        reasons.append("No source code files detected; repository may be binary-only")
        return ValidationStatus.NEEDS_CORRECTION, reasons, False, meta

    # Size threshold
    if total_size > SAFE_SIZE_BYTES:
        reasons.append("Repository size exceeds safe analysis threshold")
        # Still reachable but not safe to scan
        return ValidationStatus.REJECTED, reasons, False, meta

    # Archived heuristic
    if _looks_archived(dest):
        reasons.append("Repository appears archived/deprecated based on README contents")
        # This is a warning; still safe to scan

    safe_to_scan = True
    return ValidationStatus.VALID if not reasons else ValidationStatus.NEEDS_CORRECTION, reasons, safe_to_scan, meta


# -----------------------------
# High-level entrypoint
# -----------------------------

def validate_submission(data: Dict[str, str], temp_dir: str = "/tmp") -> ValidationResult:
    form_status, form_reasons = validate_form(data)
    if form_status != ValidationStatus.VALID:
        return ValidationResult(
            status=form_status,
            reasons=form_reasons,
            safe_to_scan=False,
            message_for_user="Please correct the submission form and resubmit."
        )

    repo_status, repo_reasons, safe_to_scan, meta = repo_precheck(data.get("repo_url", ""), temp_dir=temp_dir)
    if repo_status == ValidationStatus.REJECTED:
        return ValidationResult(
            status=ValidationStatus.REJECTED,
            reasons=repo_reasons,
            safe_to_scan=False,
            message_for_user="Repository is not suitable for analysis."
        )
    if repo_status == ValidationStatus.NEEDS_CORRECTION:
        return ValidationResult(
            status=ValidationStatus.NEEDS_CORRECTION,
            reasons=repo_reasons,
            safe_to_scan=False,
            message_for_user="Please address the repository issues and resubmit."
        )

    return ValidationResult(
        status=ValidationStatus.VALID,
        reasons=[],
        safe_to_scan=safe_to_scan,
        message_for_user="Submission validated. Analysis can proceed.",
        repo_metadata=meta
    )
