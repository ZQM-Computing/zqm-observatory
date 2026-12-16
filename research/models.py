"""Typed, fail-closed models for research plans and evidence workspaces."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from urllib.parse import urlparse


class ResearchIntent(str, Enum):
    EXPLAIN = "explain"
    COMPARE = "compare"
    INVESTIGATE = "investigate"
    SUMMARIZE = "summarize"
    ASSESS = "assess"
    FORECAST = "forecast"
    RECOMMEND = "recommend"


class ClaimType(str, Enum):
    SOURCE_FACT = "source_fact"
    CALCULATION = "calculation"
    INTERPRETATION = "interpretation"
    HYPOTHESIS = "hypothesis"
    RECOMMENDATION = "recommendation"


class RightsStatus(str, Enum):
    APPROVED = "approved"
    CONDITIONAL = "conditional"
    UNKNOWN = "unknown"
    BLOCKED = "blocked"


class Operation(str, Enum):
    QUERY = "query"
    DOWNLOAD = "download"
    RETAIN = "retain"
    TRANSFORM = "transform"
    EXTRACT_FACTS = "extract_facts"
    JOIN = "join"
    DISPLAY = "display"
    REDISTRIBUTE = "redistribute"


class ContentStorage(str, Enum):
    LINK_ONLY = "link_only"
    RETAINED = "retained"


class PrivacyReview(str, Enum):
    NOT_REVIEWED = "not_reviewed"
    PASSED = "passed"
    BLOCKED = "blocked"
    NOT_APPLICABLE = "not_applicable"


class ReviewStatus(str, Enum):
    DRAFT = "draft"
    NEEDS_REVIEW = "needs_review"
    REVIEWED = "reviewed"


class SupportRelation(str, Enum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    QUALIFIES = "qualifies"


class ConflictStatus(str, Enum):
    UNRESOLVED = "unresolved"
    EXPLAINED = "explained"


@dataclass(frozen=True)
class ResearchRequest:
    id: str
    original_question: str
    normalized_question: str
    intent: ResearchIntent
    domain: str
    geography: str | None
    date_start: date | None
    date_end: date | None
    audience: str
    decision_context: str
    assumptions: tuple[str, ...]
    exclusions: tuple[str, ...]
    acceptance_criteria: tuple[str, ...]
    sensitivity_flags: tuple[str, ...]


@dataclass(frozen=True)
class RetrievalBudget:
    maximum_sources: int
    maximum_pages: int
    maximum_records: int
    maximum_bytes: int
    maximum_requests: int
    maximum_runtime_seconds: int


@dataclass(frozen=True)
class ResearchSubquestion:
    id: str
    question: str
    evidence_needs: tuple[str, ...]
    source_ids: tuple[str, ...]
    counter_hypotheses: tuple[str, ...]


@dataclass(frozen=True)
class ResearchPlan:
    id: str
    request_id: str
    version: int
    created_at: datetime
    subquestions: tuple[ResearchSubquestion, ...]
    source_ids: tuple[str, ...]
    rights_prerequisites: tuple[str, ...]
    retrieval_budget: RetrievalBudget
    supersedes_plan_id: str | None


@dataclass(frozen=True)
class EvidenceItem:
    id: str
    source_id: str
    publisher: str
    canonical_url: str
    native_id: str | None
    source_class: str
    retrieval_method: str
    retrieval_operation: Operation
    passage_locator: str
    passage: str | None
    published_at: datetime | None
    observed_at: datetime | None
    retrieved_at: datetime
    captured_at: datetime
    rights_decision_id: str | None
    rights_status: RightsStatus
    authorized_operations: tuple[Operation, ...]
    conditions_satisfied: bool
    storage: ContentStorage
    privacy_review: PrivacyReview
    inspected: bool


@dataclass(frozen=True)
class AnalyticalClaim:
    id: str
    statement: str
    claim_type: ClaimType
    reasoning: str
    qualifiers: tuple[str, ...]
    confidence: float | None
    confidence_rationale: str
    review_status: ReviewStatus


@dataclass(frozen=True)
class ClaimSupport:
    id: str
    claim_id: str
    evidence_id: str
    support_locator: str
    relation: SupportRelation
    warrant: str


@dataclass(frozen=True)
class EvidenceConflict:
    id: str
    description: str
    evidence_ids: tuple[str, ...]
    claim_ids: tuple[str, ...]
    status: ConflictStatus
    resolution: str | None


@dataclass(frozen=True)
class AnswerVersion:
    id: str
    version: int
    created_at: datetime
    direct_answer: str
    claim_ids: tuple[str, ...]
    limitations: tuple[str, ...]
    review_status: ReviewStatus
    human_reviewer: str | None


@dataclass(frozen=True)
class ResearchWorkspace:
    schema_version: int
    request: ResearchRequest
    plan: ResearchPlan
    evidence: tuple[EvidenceItem, ...]
    claims: tuple[AnalyticalClaim, ...]
    supports: tuple[ClaimSupport, ...]
    conflicts: tuple[EvidenceConflict, ...]
    answers: tuple[AnswerVersion, ...]


def _is_aware(value: datetime | None) -> bool:
    return (
        isinstance(value, datetime)
        and value.tzinfo is not None
        and value.utcoffset() is not None
    )


def _is_https_url(value: str) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = urlparse(value)
    except ValueError:
        return False
    return (
        parsed.scheme == "https"
        and bool(parsed.hostname)
        and parsed.username is None
        and parsed.password is None
    )


def _operation_allowed(item: EvidenceItem, operation: Operation) -> bool:
    if item.rights_status not in {RightsStatus.APPROVED, RightsStatus.CONDITIONAL}:
        return False
    if item.rights_decision_id is None or operation not in item.authorized_operations:
        return False
    return item.rights_status is RightsStatus.APPROVED or item.conditions_satisfied


def validate_workspace(workspace: ResearchWorkspace) -> tuple[str, ...]:
    """Return structural and fail-closed policy errors for a workspace."""
    errors: list[str] = []
    if type(workspace.schema_version) is not int or workspace.schema_version != 1:
        errors.append("schema_version must be integer 1")

    request = workspace.request
    if not request.id.strip():
        errors.append("request.id must not be empty")
    if not request.original_question.strip() or not request.normalized_question.strip():
        errors.append("request questions must not be empty")
    if not request.domain.strip() or not request.audience.strip():
        errors.append("request domain and audience must not be empty")
    if request.date_start and request.date_end and request.date_start > request.date_end:
        errors.append("request date_start must not be after date_end")
    if not request.acceptance_criteria:
        errors.append("request must define acceptance_criteria")

    plan = workspace.plan
    if not plan.id.strip():
        errors.append("plan.id must not be empty")
    if plan.request_id != request.id:
        errors.append("plan.request_id must resolve to request.id")
    if plan.version < 1:
        errors.append("plan.version must be positive")
    if not _is_aware(plan.created_at):
        errors.append("plan.created_at must be timezone-aware")
    if not plan.subquestions:
        errors.append("plan must contain at least one subquestion")
    if not plan.rights_prerequisites:
        errors.append("plan must record rights_prerequisites")
    budget = plan.retrieval_budget
    for name in (
        "maximum_sources",
        "maximum_pages",
        "maximum_records",
        "maximum_bytes",
        "maximum_requests",
        "maximum_runtime_seconds",
    ):
        if getattr(budget, name) <= 0:
            errors.append(f"plan.retrieval_budget.{name} must be positive")
    if len(set(plan.source_ids)) != len(plan.source_ids):
        errors.append("plan.source_ids must be unique")
    if any(not source_id.strip() for source_id in plan.source_ids):
        errors.append("plan.source_ids must not contain empty IDs")
    subquestion_ids = [item.id for item in plan.subquestions]
    if len(set(subquestion_ids)) != len(subquestion_ids):
        errors.append("plan subquestion IDs must be unique")
    for subquestion in plan.subquestions:
        if not subquestion.id.strip() or not subquestion.question.strip():
            errors.append("subquestions require non-empty IDs and questions")
        if not subquestion.evidence_needs:
            errors.append(f"subquestion {subquestion.id} requires evidence_needs")
        if not set(subquestion.source_ids).issubset(plan.source_ids):
            errors.append(f"subquestion {subquestion.id} references an unplanned source")

    evidence_by_id: dict[str, EvidenceItem] = {}
    for item in workspace.evidence:
        if not item.id.strip() or item.id in evidence_by_id:
            errors.append("evidence IDs must be non-empty and unique")
        evidence_by_id[item.id] = item
        if item.source_id not in plan.source_ids:
            errors.append(f"evidence {item.id} references an unplanned source")
        if not _is_https_url(item.canonical_url):
            errors.append(f"evidence {item.id} canonical_url must be HTTPS")
        if not item.source_id.strip() or not item.publisher.strip() or not item.retrieval_method.strip():
            errors.append(f"evidence {item.id} requires source_id, publisher, and retrieval_method")
        if not item.passage_locator.strip():
            errors.append(f"evidence {item.id} requires passage_locator")
        if len(set(item.authorized_operations)) != len(item.authorized_operations):
            errors.append(f"evidence {item.id} authorized_operations must be unique")
        for field_name in ("retrieved_at", "captured_at"):
            field_value = getattr(item, field_name)
            if not _is_aware(field_value):
                errors.append(f"evidence {item.id} {field_name} must be timezone-aware")
        for field_name in ("published_at", "observed_at"):
            field_value = getattr(item, field_name)
            if field_value is not None and not _is_aware(field_value):
                errors.append(f"evidence {item.id} {field_name} must be timezone-aware")
        if item.inspected and not _operation_allowed(item, item.retrieval_operation):
            errors.append(f"evidence {item.id} lacks authorized {item.retrieval_operation.value}")
        if item.storage is ContentStorage.LINK_ONLY and item.passage is not None:
            errors.append(f"evidence {item.id} link_only storage must not retain passage text")
        if item.storage is ContentStorage.RETAINED:
            if not item.inspected:
                errors.append(f"evidence {item.id} retained content must be inspected")
            if not item.passage or not item.passage.strip():
                errors.append(f"evidence {item.id} retained storage requires passage text")
            for operation in (item.retrieval_operation, Operation.RETAIN):
                if not _operation_allowed(item, operation):
                    errors.append(f"evidence {item.id} retained content lacks authorized {operation.value}")
            if item.privacy_review not in {PrivacyReview.PASSED, PrivacyReview.NOT_APPLICABLE}:
                errors.append(f"evidence {item.id} retained content requires passed privacy review")
        if item.rights_status in {RightsStatus.APPROVED, RightsStatus.CONDITIONAL} and not (
            item.rights_decision_id or ""
        ).strip():
            errors.append(f"evidence {item.id} approved rights require a decision reference")
        if item.authorized_operations and item.rights_status not in {
            RightsStatus.APPROVED,
            RightsStatus.CONDITIONAL,
        }:
            errors.append(f"evidence {item.id} lists operations without a valid rights decision")

    claims_by_id: dict[str, AnalyticalClaim] = {}
    for claim in workspace.claims:
        if not claim.id.strip() or claim.id in claims_by_id:
            errors.append("claim IDs must be non-empty and unique")
        claims_by_id[claim.id] = claim
        if not claim.statement.strip() or not claim.reasoning.strip():
            errors.append(f"claim {claim.id} requires a statement and reasoning")
        if claim.confidence is not None and not 0 <= claim.confidence <= 1:
            errors.append(f"claim {claim.id} confidence must be between 0 and 1")
        if claim.confidence is not None and not claim.confidence_rationale.strip():
            errors.append(f"claim {claim.id} confidence requires a rationale")

    support_ids: set[str] = set()
    supported_claim_ids: set[str] = set()
    for support in workspace.supports:
        if not support.id.strip() or support.id in support_ids:
            errors.append("support IDs must be non-empty and unique")
        support_ids.add(support.id)
        if support.claim_id not in claims_by_id:
            errors.append(f"support {support.id} references an unknown claim")
            continue
        item = evidence_by_id.get(support.evidence_id)
        if item is None:
            errors.append(f"support {support.id} references unknown evidence")
            continue
        if not support.support_locator.strip() or not support.warrant.strip():
            errors.append(f"support {support.id} requires a locator and warrant")
        if not item.inspected:
            errors.append(f"support {support.id} requires inspected evidence")
        if not _operation_allowed(item, item.retrieval_operation):
            errors.append(f"support {support.id} lacks authorized {item.retrieval_operation.value}")
        if not _operation_allowed(item, Operation.EXTRACT_FACTS):
            errors.append(f"support {support.id} lacks authorized fact extraction")
        if item.privacy_review not in {PrivacyReview.PASSED, PrivacyReview.NOT_APPLICABLE}:
            errors.append(f"support {support.id} lacks a passed privacy review")
        supported_claim_ids.add(support.claim_id)
    for claim in workspace.claims:
        if claim.id not in supported_claim_ids:
            errors.append(f"claim {claim.id} has no claim-support link")

    conflict_ids: set[str] = set()
    for conflict in workspace.conflicts:
        if not conflict.id.strip() or conflict.id in conflict_ids:
            errors.append("conflict IDs must be non-empty and unique")
        conflict_ids.add(conflict.id)
        if not conflict.description.strip() or not conflict.claim_ids:
            errors.append(f"conflict {conflict.id} requires a description and linked claim")
        if len(set(conflict.evidence_ids)) < 2:
            errors.append(f"conflict {conflict.id} must link at least two evidence items")
        if any(evidence_id not in evidence_by_id for evidence_id in conflict.evidence_ids):
            errors.append(f"conflict {conflict.id} references unknown evidence")
        if any(claim_id not in claims_by_id for claim_id in conflict.claim_ids):
            errors.append(f"conflict {conflict.id} references unknown claims")
        for evidence_id in conflict.evidence_ids:
            item = evidence_by_id.get(evidence_id)
            if item is not None and (
                not item.inspected
                or not _operation_allowed(item, item.retrieval_operation)
                or not _operation_allowed(item, Operation.EXTRACT_FACTS)
                or item.privacy_review not in {PrivacyReview.PASSED, PrivacyReview.NOT_APPLICABLE}
            ):
                errors.append(f"conflict {conflict.id} includes evidence not cleared for analysis")
        if conflict.status is ConflictStatus.EXPLAINED and not (conflict.resolution or "").strip():
            errors.append(f"explained conflict {conflict.id} requires a resolution")

    answer_ids: set[str] = set()
    for answer in workspace.answers:
        if not answer.id.strip() or answer.id in answer_ids:
            errors.append("answer IDs must be non-empty and unique")
        answer_ids.add(answer.id)
        if answer.version < 1 or not _is_aware(answer.created_at):
            errors.append(f"answer {answer.id} requires a positive version and timezone-aware timestamp")
        if not answer.direct_answer.strip() or not answer.limitations:
            errors.append(f"answer {answer.id} requires a direct answer and explicit limitations")
        if any(claim_id not in claims_by_id for claim_id in answer.claim_ids):
            errors.append(f"answer {answer.id} references unknown claims")
        if answer.review_status is ReviewStatus.REVIEWED and not (answer.human_reviewer or "").strip():
            errors.append(f"reviewed answer {answer.id} requires a human reviewer")

    return tuple(errors)
