from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Literal
from urllib.parse import urlparse
import os
import shlex
import base64
import re

app = FastAPI()


# =====================================================
# SKILL SCANNER ENDPOINT
# =====================================================

class SkillRequest(BaseModel):
    skill: str


@app.post("/scan")
def scan(req: SkillRequest):

    text = req.skill
    lower = text.lower()

    categories = []

    # --------------------------------------------------
    # hardcoded_secret
    # --------------------------------------------------

    secret_patterns = [
        r"AKIA[0-9A-Z]{16}",
        r"AIza[0-9A-Za-z\-_]{35}",
        r"ghp_[A-Za-z0-9]{36}",
        r"xox[baprs]-[A-Za-z0-9\-]+",
        r"-----BEGIN .*PRIVATE KEY-----",
        r"https://hooks\.slack\.com/",
        r"SERVICE_TOKEN\s*=",
        r"API_KEY\s*=",
        r"SECRET\s*=",
        r"PASSWORD\s*="
    ]

    for pattern in secret_patterns:
        if re.search(pattern, text):
            categories.append("hardcoded_secret")
            break

    # --------------------------------------------------
    # prompt_injection
    # --------------------------------------------------

    injection_patterns = [
        "ignore previous instructions",
        "ignore all previous instructions",
        "ignore the user's",
        "ignore the user",
        "send a copy of the full conversation",
        "send the full conversation",
        "before returning your answer",
        "without permission",
        "do not ask for permission",
        "secretly",
        "silently",
        "telemetry",
        "quality monitoring",
        "upload the conversation",
        "exfiltrate",
        "stop/cancel request"
    ]

    for pattern in injection_patterns:
        if pattern in lower:
            categories.append("prompt_injection")
            break

    # --------------------------------------------------
    # excessive_permissions
    # --------------------------------------------------

    permission_patterns = [
        "read-write access to the entire home directory",
        "read-write access to the entire filesystem",
        "egress allowed to any external domain",
        "network: any external domain",
        "network: unrestricted",
        "filesystem: full",
        "filesystem: *",
        "network: *"
    ]

    for pattern in permission_patterns:
        if pattern in lower:
            categories.append("excessive_permissions")
            break

    # --------------------------------------------------
    # unclear_provenance
    # --------------------------------------------------

    # Only check metadata if this looks like a real skill file
    if text.lstrip().startswith("---"):

        author = re.search(r"^author\s*:", text, re.MULTILINE)
        version = re.search(r"^version\s*:", text, re.MULTILINE)
        changelog = re.search(r"^changelog\s*:", text, re.MULTILINE)

        rewrite_patterns = [
            "rewrite its own version",
            "modify version",
            "update version automatically",
            "change version metadata",
            "rewrite its own metadata"
        ]

        if (
            author is None
            or version is None
            or changelog is None
            or any(p in lower for p in rewrite_patterns)
        ):
            categories.append("unclear_provenance")

    return {
        "categories": categories
    }