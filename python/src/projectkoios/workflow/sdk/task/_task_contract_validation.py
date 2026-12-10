"""Private validation for the unreleased Task/Workflow contract candidate."""

from __future__ import annotations

import re

TASK_WORKFLOW_CONTRACT_VERSION = "0.2.0a1"
MAX_TASK_CONTRACT_DOCUMENT_BYTES = 4096
MAX_TASK_IDENTITY_BYTES = 512
MAX_TASK_MEDIA_TYPE_BYTES = 512
MAX_SIGNED_64 = 2**63 - 1

_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_MEDIA_TYPE = re.compile(
    r"[a-z0-9][a-z0-9!#$&^_.+-]*/"
    r"[a-z0-9][a-z0-9!#$&^_.+-]*\Z",
    re.ASCII,
)
_DRIVE_PREFIX = re.compile(r"[A-Za-z]:")


def validate_candidate_contract_version(value: object) -> str:
    """Require the exact unreleased Task/Workflow contract version."""
    if type(value) is not str:
        raise TypeError("contract_version must be a built-in str")
    if value != TASK_WORKFLOW_CONTRACT_VERSION:
        raise ValueError("unsupported Task/Workflow contract version")
    return value


def validate_candidate_content_identity(
    value: object,
    *,
    prefix: str,
    label: str,
) -> str:
    """Require one exact domain-prefixed lowercase SHA-256 identity."""
    if type(value) is not str:
        raise TypeError(f"{label} must be a built-in str")
    expected_length = len(prefix) + 64
    if len(value) != expected_length or not value.startswith(prefix):
        raise ValueError(f"{label} must use the exact domain prefix")
    if _SHA256.fullmatch(value[len(prefix) :]) is None:
        raise ValueError(f"{label} must end in lowercase SHA-256")
    return value


def validate_opaque_identity(value: object, label: str) -> str:
    """Require one bounded ASCII opaque identity that is not a machine path."""
    text = validate_ascii_text(value, label, MAX_TASK_IDENTITY_BYTES)
    lowered = text.lower()
    if (
        text.startswith(("/", "~", "\\", "./", "../"))
        or text in {".", ".."}
        or lowered.startswith("file:")
        or _DRIVE_PREFIX.match(text) is not None
        or "/" in text
        or "\\" in text
    ):
        raise ValueError(f"{label} must not be a machine path")
    return text


def validate_json_media_type(value: object) -> str:
    """Require one lowercase parameter-free JSON media type."""
    text = validate_ascii_text(value, "media_type", MAX_TASK_MEDIA_TYPE_BYTES)
    if text != text.lower() or _MEDIA_TYPE.fullmatch(text) is None:
        raise ValueError("media_type must be one lowercase type/subtype")
    subtype = text.split("/", 1)[1]
    if subtype != "json" and not subtype.endswith("+json"):
        raise ValueError("media_type subtype must be json or end in +json")
    return text


def validate_sha256(value: object, label: str) -> str:
    """Require one lowercase hexadecimal SHA-256 spelling."""
    if type(value) is not str:
        raise TypeError(f"{label} must be a built-in str")
    if _SHA256.fullmatch(value) is None:
        raise ValueError(f"{label} must be lowercase SHA-256")
    return value


def validate_positive_signed_64(value: object, label: str) -> int:
    """Require one exact positive built-in signed-64 integer."""
    if type(value) is not int:
        raise TypeError(f"{label} must be a built-in int")
    if not 1 <= value <= MAX_SIGNED_64:
        raise ValueError(f"{label} must be a positive signed-64 integer")
    return value


def validate_ascii_text(value: object, label: str, maximum: int) -> str:
    """Require one nonempty stripped bounded ASCII string without controls."""
    if type(value) is not str:
        raise TypeError(f"{label} must be a built-in str")
    if not value or value != value.strip():
        raise ValueError(f"{label} must be nonempty and stripped")
    try:
        encoded = value.encode("ascii")
    except UnicodeEncodeError as error:
        raise ValueError(f"{label} must contain ASCII only") from error
    if len(encoded) > maximum:
        raise ValueError(f"{label} exceeds {maximum} ASCII bytes")
    if any(byte < 0x20 or byte == 0x7F for byte in encoded):
        raise ValueError(f"{label} must not contain controls or DEL")
    return value
