"""Pydantic models for the Observatory provenance and license contract."""

from datetime import date, datetime
from typing import Literal, Optional, get_args

from pydantic import BaseModel, ConfigDict, Field, field_validator
import re

RightsUse = Literal[
    "ingest_internal",
    "extract_facts_ephemeral",
    "publish_metadata",
    "publish_geometry",
    "mirror_attachments",
    "commercial_use",
]
RightsDecision = Literal["allowed", "prohibited", "pending_review", "unknown"]
ApprovalStatus = Literal["unapproved", "under_review", "approved", "suspended"]
ExportOperation = Literal[
    "metadata_only",
    "geometry_only",
    "full_packet",
    "attachment_mirror",
]
RedactionStatus = Literal["applied", "not_required", "pending", "unknown"]

RIGHTS_USES = tuple(get_args(RightsUse))
_PLACEHOLDER_LICENSES = {"", "UNDECIDED", "UNKNOWN", "TBD", "NONE"}


class SourceRights(BaseModel):
    """A source's operation-specific rights assessment.

    ``permitted_uses`` must contain every right. Missing, null, or non-allowed
    values fail closed during export validation.
    """

    model_config = ConfigDict(extra="forbid")

    source_id: str = Field(min_length=1)
    authority_id: str = Field(min_length=1)
    approval_status: ApprovalStatus
    upstream_license: str
    permitted_uses: dict[RightsUse, RightsDecision]
    required_attribution: Optional[str] = None
    terms_url: Optional[str] = None
    terms_evidence: list[str] = Field(default_factory=list)
    reviewed_at: date
    reviewer: str
    redaction_profile: Optional[str] = None
    fee_schedule: Optional[dict] = None
    availability_window: Optional[str] = None
    robots_policy: Optional[str] = None
    terms_version: Optional[str] = None
    third_party_copyright: Optional[bool] = None
    third_party_copyright_cleared: Optional[bool] = None
    critical_infra_exclusion: bool = False
    archaeological_exclusion: bool = False
    unresolved_questions: list[str] = Field(default_factory=list)

    @field_validator("upstream_license")
    @classmethod
    def license_must_be_explicit(cls, value: str) -> str:
        if value.strip().upper() in _PLACEHOLDER_LICENSES:
            raise ValueError(
                "upstream_license must be an explicit license, not "
                "UNDECIDED/UNKNOWN/TBD/NONE"
            )
        return value.strip()

    @field_validator("permitted_uses")
    @classmethod
    def all_rights_present(cls, value: dict[RightsUse, RightsDecision]) -> dict[RightsUse, RightsDecision]:
        missing = set(RIGHTS_USES) - set(value)
        if missing:
            raise ValueError(f"permitted_uses missing: {sorted(missing)}")
        return value


class RecordProvenance(BaseModel):
    """Provenance for one record or record bundle.

    The export operation is a property of the release, not the record, so it is
    passed separately to :func:`validate_export`.
    """

    model_config = ConfigDict(extra="forbid")

    source_id: str = Field(min_length=1)
    authority_id: str = Field(min_length=1)
    retrieved_at: datetime
    upstream_license: str
    sha256: str
    redaction_status: RedactionStatus
    commercial_use: bool = False
    evidence_ref: str = Field(min_length=1)
    notes: Optional[str] = None

    @field_validator("sha256")
    @classmethod
    def sha256_must_be_hex_digest(cls, value: str) -> str:
        if not re.fullmatch(r"[0-9a-fA-F]{64}", value):
            raise ValueError("sha256 must be a 64-character hexadecimal digest")
        return value.lower()