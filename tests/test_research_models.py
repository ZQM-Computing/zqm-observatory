from dataclasses import replace
from datetime import date, datetime, timezone
import unittest

from research.models import (
    AnalyticalClaim,
    AnswerVersion,
    ClaimSupport,
    ClaimType,
    ConflictStatus,
    ContentStorage,
    EvidenceConflict,
    EvidenceItem,
    Operation,
    PrivacyReview,
    ResearchIntent,
    ResearchPlan,
    ResearchRequest,
    ResearchSubquestion,
    ResearchWorkspace,
    RetrievalBudget,
    ReviewStatus,
    RightsStatus,
    SupportRelation,
    validate_workspace,
)


SYNTHETIC_TIME = datetime(2026, 1, 1, tzinfo=timezone.utc)


def synthetic_workspace() -> ResearchWorkspace:
    request = ResearchRequest(
        id="synthetic-request",
        original_question="Does the synthetic indicator change?",
        normalized_question="Compare the synthetic indicator across two periods.",
        intent=ResearchIntent.COMPARE,
        domain="synthetic-evaluation",
        geography="synthetic-region",
        date_start=date(2020, 1, 1),
        date_end=date(2025, 12, 31),
        audience="test reviewer",
        decision_context="exercise deterministic validation",
        assumptions=("fixture values are invented",),
        exclusions=("no real-world inference",),
        acceptance_criteria=("all material claims link to synthetic evidence",),
        sensitivity_flags=(),
    )
    plan = ResearchPlan(
        id="synthetic-plan-v1",
        request_id=request.id,
        version=1,
        created_at=SYNTHETIC_TIME,
        subquestions=(
            ResearchSubquestion(
                id="change",
                question="What value is recorded in each synthetic period?",
                evidence_needs=("one synthetic value per period",),
                source_ids=("synthetic-source",),
                counter_hypotheses=("the apparent change may reflect a changed definition",),
            ),
        ),
        source_ids=("synthetic-source",),
        rights_prerequisites=("synthetic fixture only",),
        retrieval_budget=RetrievalBudget(1, 2, 10, 4096, 2, 30),
        supersedes_plan_id=None,
    )
    evidence = EvidenceItem(
        id="synthetic-evidence",
        source_id="synthetic-source",
        publisher="synthetic test fixture",
        canonical_url="https://synthetic.invalid/evidence",
        native_id="fixture-1",
        source_class="synthetic_fixture",
        retrieval_method="synthetic_fixture",
        retrieval_operation=Operation.QUERY,
        passage_locator="fixture.json#/values/period_a",
        passage="Synthetic value: 12.",
        published_at=None,
        observed_at=SYNTHETIC_TIME,
        retrieved_at=SYNTHETIC_TIME,
        captured_at=SYNTHETIC_TIME,
        rights_decision_id="synthetic-test-only",
        rights_status=RightsStatus.APPROVED,
        authorized_operations=(Operation.QUERY, Operation.RETAIN, Operation.EXTRACT_FACTS),
        conditions_satisfied=True,
        storage=ContentStorage.RETAINED,
        privacy_review=PrivacyReview.NOT_APPLICABLE,
        inspected=True,
    )
    claim = AnalyticalClaim(
        id="synthetic-claim",
        statement="The synthetic value is 12.",
        claim_type=ClaimType.SOURCE_FACT,
        reasoning="The fixture records 12 at the cited path.",
        qualifiers=("synthetic fixture only",),
        confidence=1.0,
        confidence_rationale="The value is directly present in the test fixture.",
        review_status=ReviewStatus.DRAFT,
    )
    support = ClaimSupport(
        id="synthetic-support",
        claim_id=claim.id,
        evidence_id=evidence.id,
        support_locator="fixture.json#/values/period_a",
        relation=SupportRelation.SUPPORTS,
        warrant="The fixture field directly supplies the value stated by the claim.",
    )
    answer = AnswerVersion(
        id="synthetic-answer-v1",
        version=1,
        created_at=SYNTHETIC_TIME,
        direct_answer="The synthetic value is 12.",
        claim_ids=(claim.id,),
        limitations=("This invented fixture is not real-world evidence.",),
        review_status=ReviewStatus.DRAFT,
        human_reviewer=None,
    )
    return ResearchWorkspace(
        schema_version=1,
        request=request,
        plan=plan,
        evidence=(evidence,),
        claims=(claim,),
        supports=(support,),
        conflicts=(),
        answers=(answer,),
    )


class ResearchWorkspaceValidationTests(unittest.TestCase):
    def test_boolean_schema_version_is_rejected(self):
        workspace = replace(synthetic_workspace(), schema_version=True)
        self.assertIn("schema_version must be integer 1", validate_workspace(workspace))

    def test_synthetic_workspace_passes_structural_and_rights_checks(self):
        self.assertEqual(validate_workspace(synthetic_workspace()), ())

    def test_unknown_rights_cannot_support_an_analytical_claim(self):
        workspace = synthetic_workspace()
        evidence = replace(
            workspace.evidence[0],
            rights_decision_id=None,
            rights_status=RightsStatus.UNKNOWN,
            authorized_operations=(),
            storage=ContentStorage.LINK_ONLY,
            passage=None,
        )
        errors = validate_workspace(replace(workspace, evidence=(evidence,)))
        self.assertIn("support synthetic-support lacks authorized fact extraction", errors)

    def test_approved_rights_require_a_decision_reference(self):
        workspace = synthetic_workspace()
        evidence = replace(workspace.evidence[0], rights_decision_id=None)
        errors = validate_workspace(replace(workspace, evidence=(evidence,)))
        self.assertIn("evidence synthetic-evidence approved rights require a decision reference", errors)

    def test_retained_content_requires_explicit_query_and_retention_rights(self):
        workspace = synthetic_workspace()
        evidence = replace(
            workspace.evidence[0],
            authorized_operations=(Operation.QUERY, Operation.EXTRACT_FACTS),
        )
        errors = validate_workspace(replace(workspace, evidence=(evidence,)))
        self.assertIn("evidence synthetic-evidence retained content lacks authorized retain", errors)

    def test_conditional_rights_require_conditions_to_be_satisfied(self):
        workspace = synthetic_workspace()
        evidence = replace(
            workspace.evidence[0],
            rights_status=RightsStatus.CONDITIONAL,
            conditions_satisfied=False,
        )
        errors = validate_workspace(replace(workspace, evidence=(evidence,)))
        self.assertIn("support synthetic-support lacks authorized fact extraction", errors)

    def test_conditional_rights_allow_support_after_conditions_are_satisfied(self):
        workspace = synthetic_workspace()
        evidence = replace(
            workspace.evidence[0],
            rights_status=RightsStatus.CONDITIONAL,
            conditions_satisfied=True,
        )
        self.assertEqual(validate_workspace(replace(workspace, evidence=(evidence,))), ())

    def test_blocked_privacy_review_prevents_claim_support(self):
        workspace = synthetic_workspace()
        evidence = replace(
            workspace.evidence[0],
            privacy_review=PrivacyReview.BLOCKED,
        )
        errors = validate_workspace(replace(workspace, evidence=(evidence,)))
        self.assertIn("support synthetic-support lacks a passed privacy review", errors)

    def test_support_cannot_reference_missing_evidence(self):
        workspace = synthetic_workspace()
        support = replace(workspace.supports[0], evidence_id="missing-evidence")
        errors = validate_workspace(replace(workspace, supports=(support,)))
        self.assertIn("support synthetic-support references unknown evidence", errors)

    def test_conflict_requires_two_resolvable_evidence_items(self):
        workspace = synthetic_workspace()
        conflict = EvidenceConflict(
            id="synthetic-conflict",
            description="Two invented values disagree.",
            evidence_ids=("synthetic-evidence",),
            claim_ids=("synthetic-claim",),
            status=ConflictStatus.UNRESOLVED,
            resolution=None,
        )
        errors = validate_workspace(replace(workspace, conflicts=(conflict,)))
        self.assertIn("conflict synthetic-conflict must link at least two evidence items", errors)

    def test_reviewed_answer_requires_named_human_reviewer(self):
        workspace = synthetic_workspace()
        answer = replace(workspace.answers[0], review_status=ReviewStatus.REVIEWED)
        errors = validate_workspace(replace(workspace, answers=(answer,)))
        self.assertIn("reviewed answer synthetic-answer-v1 requires a human reviewer", errors)


if __name__ == "__main__":
    unittest.main()
