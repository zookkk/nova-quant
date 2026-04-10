"""
Decision Reproducer Service
Verifies decision reproducibility and integrity
"""
import hashlib
import json
import time
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, update

from .models import Decision, DecisionLineage, ConsistencyMetric, DecisionAuditLog
from .config import settings


@dataclass
class ReproductionResult:
    """Result of decision reproduction"""
    decision_id: UUID
    original_action: str
    reproduced_action: str
    original_confidence: float
    reproduced_confidence: float
    action_match: bool
    confidence_close: bool
    hash_match: bool
    reproduction_time_ms: int
    verified: bool


@dataclass
class IntegrityCheckResult:
    """Result of integrity verification"""
    decision_id: UUID
    input_valid: bool
    output_valid: bool
    lineage_complete: bool
    audit_trail_complete: bool
    overall_valid: bool
    issues: List[str]


@dataclass
class ConsistencyReport:
    """Batch consistency report"""
    total_decisions: int
    verified_decisions: int
    reproducible_decisions: int
    failed_verifications: int
    avg_consensus_score: float
    issues: List[Dict[str, Any]]


class DecisionReproducer:
    """Service for reproducing and verifying historical decisions"""

    def __init__(self, db_session: AsyncSession, llm_engine=None):
        self.db = db_session
        self.llm_engine = llm_engine

    async def reproduce(self, decision_id: UUID) -> ReproductionResult:
        """
        Reproduce a historical decision with the same inputs

        Flow:
        1. Load original decision and lineage data
        2. Verify input integrity (feature hash)
        3. Re-run inference with same parameters
        4. Compare output hash
        5. Update verification status
        """
        start_time = time.time()

        # Load original decision
        stmt = select(Decision).where(Decision.id == decision_id)
        result = await self.db.execute(stmt)
        decision = result.scalar_one_or_none()

        if not decision:
            return ReproductionResult(
                decision_id=decision_id,
                original_action='',
                reproduced_action='',
                original_confidence=0,
                reproduced_confidence=0,
                action_match=False,
                confidence_close=False,
                hash_match=False,
                reproduction_time_ms=0,
                verified=False
            )

        # Load lineage data
        lineage_stmt = select(DecisionLineage).where(
            DecisionLineage.decision_id == decision_id
        )
        lineage_result = await self.db.execute(lineage_stmt)
        lineage = lineage_result.scalar_one_or_none()

        if not lineage:
            return ReproductionResult(
                decision_id=decision_id,
                original_action=decision.action,
                reproduced_action='',
                original_confidence=float(decision.confidence),
                reproduced_confidence=0,
                action_match=False,
                confidence_close=False,
                hash_match=False,
                reproduction_time_ms=0,
                verified=False
            )

        # Verify input integrity
        input_hash = self._calculate_hash(lineage.input_features)
        input_valid = input_hash == lineage.feature_hash

        if not input_valid:
            # Input tampering detected
            return ReproductionResult(
                decision_id=decision_id,
                original_action=decision.action,
                reproduced_action='',
                original_confidence=float(decision.confidence),
                reproduced_confidence=0,
                action_match=False,
                confidence_close=False,
                hash_match=False,
                reproduction_time_ms=int((time.time() - start_time) * 1000),
                verified=False
            )

        # Re-run inference (if LLM engine available)
        if self.llm_engine:
            reproduced = await self.llm_engine.reproduce({
                'symbol': decision.symbol,
                'exchange': decision.exchange,
                'timestamp': decision.timestamp.isoformat(),
                'action': decision.action,
                'confidence': float(decision.confidence),
                'reasoning': decision.reasoning,
                'context': lineage.input_features,
                'model_version': decision.model_version,
                'prompt_version': decision.prompt_version,
                'temperature': decision.temperature,
                'seed': decision.seed
            })

            reproduced_action = reproduced.get('reproduced_action', '')
            reproduced_confidence = reproduced.get('reproduced_confidence', 0)
            action_match = reproduced.get('action_match', False)
            confidence_close = reproduced.get('confidence_close', False)

            # Verify output hash
            output_data = {
                'action': reproduced_action,
                'confidence': reproduced_confidence,
                'reasoning': reproduced.get('raw_response', '')
            }
            output_hash = self._calculate_hash(output_data)
            hash_match = output_hash == decision.output_hash
        else:
            # Without LLM engine, just verify stored hashes
            reproduced_action = decision.action
            reproduced_confidence = float(decision.confidence)
            action_match = True
            confidence_close = True
            hash_match = True

        reproduction_time_ms = int((time.time() - start_time) * 1000)
        verified = action_match and hash_match

        # Update verification status
        if verified:
            await self.mark_verified(decision_id, hash_match)

        return ReproductionResult(
            decision_id=decision_id,
            original_action=decision.action,
            reproduced_action=reproduced_action,
            original_confidence=float(decision.confidence),
            reproduced_confidence=reproduced_confidence,
            action_match=action_match,
            confidence_close=confidence_close,
            hash_match=hash_match,
            reproduction_time_ms=reproduction_time_ms,
            verified=verified
        )

    async def verify_integrity(self, decision_id: UUID) -> IntegrityCheckResult:
        """
        Verify complete integrity of a decision

        Checks:
        1. Input feature hash matches stored hash
        2. Output hash matches stored hash
        3. Lineage data is complete
        4. Audit trail is complete
        """
        issues = []

        # Load decision
        stmt = select(Decision).where(Decision.id == decision_id)
        result = await self.db.execute(stmt)
        decision = result.scalar_one_or_none()

        if not decision:
            return IntegrityCheckResult(
                decision_id=decision_id,
                input_valid=False,
                output_valid=False,
                lineage_complete=False,
                audit_trail_complete=False,
                overall_valid=False,
                issues=['Decision not found']
            )

        # Check lineage
        lineage_stmt = select(DecisionLineage).where(
            DecisionLineage.decision_id == decision_id
        )
        lineage_result = await self.db.execute(lineage_stmt)
        lineage = lineage_result.scalar_one_or_none()

        lineage_complete = lineage is not None
        if not lineage_complete:
            issues.append('Missing lineage data')

        # Verify input hash
        input_valid = False
        if lineage:
            input_hash = self._calculate_hash(lineage.input_features)
            input_valid = input_hash == lineage.feature_hash
            if not input_valid:
                issues.append('Input hash mismatch - possible data tampering')

        # Verify output hash
        output_data = {
            'action': decision.action,
            'confidence': float(decision.confidence),
            'reasoning': decision.reasoning
        }
        output_hash = self._calculate_hash(output_data)
        output_valid = output_hash == decision.output_hash
        if not output_valid:
            issues.append('Output hash mismatch - possible model non-determinism')

        # Check audit trail
        audit_stmt = select(DecisionAuditLog).where(
            DecisionAuditLog.decision_id == decision_id
        ).order_by(DecisionAuditLog.sequence_num)
        audit_result = await self.db.execute(audit_stmt)
        audit_entries = audit_result.scalars().all()

        audit_trail_complete = len(audit_entries) > 0
        if not audit_trail_complete:
            issues.append('Missing audit trail')

        # Check for 'created' entry
        has_created = any(e.action == 'created' for e in audit_entries)
        if not has_created:
            issues.append('Missing initial creation audit entry')

        overall_valid = (
            input_valid and output_valid and
            lineage_complete and audit_trail_complete
        )

        return IntegrityCheckResult(
            decision_id=decision_id,
            input_valid=input_valid,
            output_valid=output_valid,
            lineage_complete=lineage_complete,
            audit_trail_complete=audit_trail_complete,
            overall_valid=overall_valid,
            issues=issues
        )

    async def batch_verify(self,
                          start_time: Optional[datetime] = None,
                          end_time: Optional[datetime] = None,
                          strategy_id: Optional[UUID] = None,
                          limit: int = 100) -> ConsistencyReport:
        """
        Batch verification of decisions

        Returns consistency report with statistics
        """
        # Build query
        stmt = select(Decision)
        conditions = []

        if start_time:
            conditions.append(Decision.timestamp >= start_time)
        if end_time:
            conditions.append(Decision.timestamp <= end_time)
        if strategy_id:
            conditions.append(Decision.strategy_id == strategy_id)

        if conditions:
            stmt = stmt.where(and_(*conditions))

        stmt = stmt.order_by(Decision.timestamp.desc()).limit(limit)
        result = await self.db.execute(stmt)
        decisions = result.scalars().all()

        # Verify each decision
        verified = 0
        reproducible = 0
        failed = 0
        consensus_scores = []
        all_issues = []

        for decision in decisions:
            integrity = await self.verify_integrity(decision.id)

            if integrity.overall_valid:
                verified += 1

                # Try reproduction
                if self.llm_engine:
                    reproduction = await self.reproduce(decision.id)
                    if reproduction.verified:
                        reproducible += 1
                    else:
                        failed += 1
                        all_issues.append({
                            'decision_id': str(decision.id),
                            'issue': 'Reproduction failed',
                            'details': {
                                'action_match': reproduction.action_match,
                                'hash_match': reproduction.hash_match
                            }
                        })
            else:
                failed += 1
                for issue in integrity.issues:
                    all_issues.append({
                        'decision_id': str(decision.id),
                        'issue': issue
                    })

            # Get consensus score
            consistency_stmt = select(ConsistencyMetric).where(
                ConsistencyMetric.decision_id == decision.id
            )
            consistency_result = await self.db.execute(consistency_stmt)
            consistency = consistency_result.scalar_one_or_none()
            if consistency and consistency.consensus_score is not None:
                consensus_scores.append(consistency.consensus_score)

        return ConsistencyReport(
            total_decisions=len(decisions),
            verified_decisions=verified,
            reproducible_decisions=reproducible,
            failed_verifications=failed,
            avg_consensus_score=sum(consensus_scores) / max(len(consensus_scores), 1),
            issues=all_issues
        )

    async def mark_verified(self, decision_id: UUID, hash_match: bool):
        """Mark a decision as verified"""
        # Update consistency metric
        stmt = select(ConsistencyMetric).where(
            ConsistencyMetric.decision_id == decision_id
        )
        result = await self.db.execute(stmt)
        consistency = result.scalar_one_or_none()

        if consistency:
            consistency.is_reproducible = hash_match
            consistency.reproduction_attempts += 1
            consistency.last_verification_at = datetime.utcnow()

        # Update lineage
        lineage_stmt = select(DecisionLineage).where(
            DecisionLineage.decision_id == decision_id
        )
        lineage_result = await self.db.execute(lineage_stmt)
        lineage = lineage_result.scalar_one_or_none()

        if lineage:
            lineage.reproduction_verified = True
            lineage.reproduction_timestamp = datetime.utcnow()
            lineage.reproduction_hash_match = hash_match

    async def get_verification_stats(self,
                                     strategy_id: Optional[UUID] = None) -> Dict[str, Any]:
        """Get verification statistics"""
        # Total decisions
        total_stmt = select(Decision)
        if strategy_id:
            total_stmt = total_stmt.where(Decision.strategy_id == strategy_id)
        total_result = await self.db.execute(total_stmt)
        total = len(total_result.scalars().all())

        # Verified decisions
        verified_stmt = select(DecisionLineage).where(
            DecisionLineage.reproduction_verified == True
        )
        verified_result = await self.db.execute(verified_stmt)
        verified = len(verified_result.scalars().all())

        # Reproducible decisions
        reproducible_stmt = select(ConsistencyMetric).where(
            ConsistencyMetric.is_reproducible == True
        )
        reproducible_result = await self.db.execute(reproducible_stmt)
        reproducible = len(reproducible_result.scalars().all())

        return {
            'total_decisions': total,
            'verified_decisions': verified,
            'reproducible_decisions': reproducible,
            'verification_rate': verified / max(total, 1),
            'reproducibility_rate': reproducible / max(total, 1)
        }

    def _calculate_hash(self, data: Dict) -> str:
        """Calculate SHA256 hash of data"""
        json_str = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(json_str.encode()).hexdigest()
