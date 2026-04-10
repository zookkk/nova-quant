"""
Decision Logger Service
Records, retrieves, and streams AI Agent trading decisions
"""
import hashlib
import json
import time
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional, Any
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, and_

from .models import (
    Decision, DecisionEvent, DecisionAuditLog, DecisionLineage,
    ConsistencyMetric, ContextSnapshot
)
from .config import settings


class DecisionEncoder(json.JSONEncoder):
    """Custom JSON encoder for decision data"""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, UUID):
            return str(obj)
        return super().default(obj)


class DecisionLogger:
    """Service for logging and retrieving AI Agent trading decisions"""

    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    async def log_decision(self, decision_data: Dict[str, Any]) -> UUID:
        """
        Log a new trading decision

        Args:
            decision_data: Dictionary containing decision details

        Returns:
            UUID of the created decision
        """
        decision_id = uuid4()
        timestamp = datetime.utcnow()

        # Calculate hashes for integrity verification
        input_hash = self._calculate_hash({
            "symbol": decision_data.get("symbol"),
            "timestamp": timestamp.isoformat(),
            "context": decision_data.get("context", {})
        })
        output_hash = self._calculate_hash({
            "action": decision_data.get("action"),
            "confidence": decision_data.get("confidence"),
            "reasoning": decision_data.get("reasoning")
        })
        checksum = self._calculate_hash({
            "decision_id": str(decision_id),
            "input_hash": input_hash,
            "output_hash": output_hash,
            "model_version": decision_data.get("model_version", settings.llm_model),
            "prompt_version": decision_data.get("prompt_version", "v1.0")
        })

        # Create decision record
        decision = Decision(
            id=decision_id,
            strategy_id=UUID(decision_data["strategy_id"]),
            strategy_name=decision_data["strategy_name"],
            symbol=decision_data["symbol"],
            exchange=decision_data.get("exchange", "SSE"),
            timestamp=timestamp,
            action=decision_data["action"],
            quantity=decision_data.get("quantity"),
            price_limit=Decimal(str(decision_data["price_limit"])) if decision_data.get("price_limit") else None,
            confidence=float(decision_data["confidence"]),
            stop_loss=Decimal(str(decision_data["stop_loss"])) if decision_data.get("stop_loss") else None,
            take_profit=Decimal(str(decision_data["take_profit"])) if decision_data.get("take_profit") else None,
            reasoning=decision_data["reasoning"],
            market_regime=decision_data.get("market_regime"),
            regime_confidence=float(decision_data.get("regime_confidence", 0)),
            adjustments=decision_data.get("adjustments", {}),
            contributing_strategies=decision_data.get("contributing_strategies"),
            checksum=checksum,
            input_hash=input_hash,
            output_hash=output_hash,
            model_version=decision_data.get("model_version", settings.llm_model),
            prompt_version=decision_data.get("prompt_version", "v1.0"),
            temperature=float(decision_data.get("temperature", settings.default_temperature)),
            seed=int(decision_data.get("seed", settings.default_seed)),
            inference_time_ms=int(decision_data.get("inference_time_ms", 0))
        )

        self.db.add(decision)
        await self.db.flush()

        # Create decision lineage record
        lineage = DecisionLineage(
            decision_id=decision_id,
            input_features=decision_data.get("context", {}),
            feature_hash=input_hash,
            model_id=decision_data.get("model_id", "claude"),
            model_version=decision_data.get("model_version", settings.llm_model),
            inference_timestamp=timestamp,
            inference_duration_ms=int(decision_data.get("inference_time_ms", 0)),
            output_hash=output_hash
        )
        self.db.add(lineage)

        # Create initial audit log entry
        audit_entry = DecisionAuditLog(
            decision_id=decision_id,
            action="created",
            new_state={
                "action": decision.action,
                "confidence": decision.confidence,
                "reasoning": decision.reasoning[:200]  # Truncated for audit log
            }
        )
        self.db.add(audit_entry)

        # Create consistency metric record
        consistency = ConsistencyMetric(
            decision_id=decision_id,
            consensus_score=float(decision_data.get("consensus_score", 1.0)),
            validation_stages_passed=decision_data.get("validation_stages_passed", [1, 2, 3, 4])
        )
        self.db.add(consistency)

        await self.db.flush()

        return decision_id

    async def get_decision(self, decision_id: UUID) -> Optional[Decision]:
        """Retrieve a decision by ID"""
        stmt = select(Decision).where(Decision.id == decision_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_decisions(
        self,
        symbol: Optional[str] = None,
        action: Optional[str] = None,
        strategy_id: Optional[UUID] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        min_confidence: Optional[float] = None,
        market_regime: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Decision]:
        """Query decisions with filters"""
        stmt = select(Decision)

        # Apply filters
        conditions = []
        if symbol:
            conditions.append(Decision.symbol == symbol)
        if action:
            conditions.append(Decision.action == action)
        if strategy_id:
            conditions.append(Decision.strategy_id == strategy_id)
        if start_time:
            conditions.append(Decision.timestamp >= start_time)
        if end_time:
            conditions.append(Decision.timestamp <= end_time)
        if min_confidence:
            conditions.append(Decision.confidence >= min_confidence)
        if market_regime:
            conditions.append(Decision.market_regime == market_regime)

        if conditions:
            stmt = stmt.where(and_(*conditions))

        # Order and paginate
        stmt = stmt.order_by(desc(Decision.timestamp)).offset(offset).limit(limit)

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def log_event(self, decision_id: UUID, event_type: str,
                       payload: Dict[str, Any],
                       event_phase: Optional[str] = None) -> UUID:
        """Log a decision event"""
        event = DecisionEvent(
            decision_id=decision_id,
            event_type=event_type,
            event_phase=event_phase,
            payload=payload
        )
        self.db.add(event)
        await self.db.flush()
        return event.id

    async def get_decision_events(self, decision_id: UUID) -> List[DecisionEvent]:
        """Get all events for a decision"""
        stmt = (
            select(DecisionEvent)
            .where(DecisionEvent.decision_id == decision_id)
            .order_by(DecisionEvent.timestamp)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def update_execution_status(self, decision_id: UUID,
                                     status: str,
                                     execution_price: Optional[Decimal] = None,
                                     execution_result: Optional[Dict] = None) -> bool:
        """Update decision execution status"""
        stmt = select(Decision).where(Decision.id == decision_id)
        result = await self.db.execute(stmt)
        decision = result.scalar_one_or_none()

        if not decision:
            return False

        previous_state = {
            "execution_status": decision.execution_status,
            "execution_price": str(decision.execution_price) if decision.execution_price else None
        }

        decision.execution_status = status
        if execution_price:
            decision.execution_price = execution_price
            decision.execution_timestamp = datetime.utcnow()
        if execution_result:
            decision.execution_result = execution_result

        # Log audit entry
        audit_entry = DecisionAuditLog(
            decision_id=decision_id,
            action=f"execution_{status}",
            previous_state=previous_state,
            new_state={
                "execution_status": status,
                "execution_price": str(execution_price) if execution_price else None,
                "execution_result": execution_result
            }
        )
        self.db.add(audit_entry)

        return True

    async def get_decision_stats(
        self,
        strategy_id: Optional[UUID] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get decision statistics"""
        stmt = select(
            Decision.action,
            func.count(Decision.id),
            func.avg(Decision.confidence),
            func.min(Decision.timestamp),
            func.max(Decision.timestamp)
        )

        if strategy_id:
            stmt = stmt.where(Decision.strategy_id == strategy_id)
        if start_time:
            stmt = stmt.where(Decision.timestamp >= start_time)
        if end_time:
            stmt = stmt.where(Decision.timestamp <= end_time)

        stmt = stmt.group_by(Decision.action)
        result = await self.db.execute(stmt)
        rows = result.all()

        stats = {
            "total_decisions": sum(row[1] for row in rows),
            "by_action": {},
            "avg_confidence": 0.0,
            "time_range": {
                "start": rows[0][3].isoformat() if rows else None,
                "end": rows[0][4].isoformat() if rows else None
            }
        }

        total_confidence = 0
        for row in rows:
            action, count, avg_conf, _, _ = row
            stats["by_action"][action] = {
                "count": count,
                "avg_confidence": float(avg_conf) if avg_conf else 0
            }
            total_confidence += (avg_conf or 0) * count

        if stats["total_decisions"] > 0:
            stats["avg_confidence"] = total_confidence / stats["total_decisions"]

        return stats

    async def verify_decision_integrity(self, decision_id: UUID,
                                       input_features: Dict,
                                       output_data: Dict) -> bool:
        """Verify decision integrity using stored hashes"""
        stmt = select(DecisionLineage).where(DecisionLineage.decision_id == decision_id)
        result = await self.db.execute(stmt)
        lineage = result.scalar_one_or_none()

        if not lineage:
            return False

        # Calculate current hashes
        current_input_hash = self._calculate_hash(input_features)
        current_output_hash = self._calculate_hash(output_data)

        # Compare with stored hashes
        return (
            current_input_hash == lineage.feature_hash and
            current_output_hash == lineage.output_hash
        )

    async def mark_decision_reproduced(self, decision_id: UUID,
                                       reproduction_hash_match: bool) -> bool:
        """Mark a decision as successfully reproduced"""
        stmt = select(DecisionLineage).where(DecisionLineage.decision_id == decision_id)
        result = await self.db.execute(stmt)
        lineage = result.scalar_one_or_none()

        if not lineage:
            return False

        lineage.reproduction_verified = True
        lineage.reproduction_timestamp = datetime.utcnow()
        lineage.reproduction_hash_match = reproduction_hash_match

        # Update consistency metric
        stmt = select(ConsistencyMetric).where(ConsistencyMetric.decision_id == decision_id)
        result = await self.db.execute(stmt)
        consistency = result.scalar_one_or_none()

        if consistency:
            consistency.is_reproducible = reproduction_hash_match
            consistency.reproduction_attempts += 1
            consistency.last_verification_at = datetime.utcnow()

        return True

    def _calculate_hash(self, data: Dict) -> str:
        """Calculate SHA256 hash of data"""
        json_str = json.dumps(data, sort_keys=True, cls=DecisionEncoder)
        return hashlib.sha256(json_str.encode()).hexdigest()

    async def stream_recent_decisions(
        self,
        symbol: Optional[str] = None,
        strategy_id: Optional[UUID] = None,
        limit: int = 50
    ):
        """Stream recent decisions (for WebSocket push)"""
        decisions = await self.get_decisions(
            symbol=symbol,
            strategy_id=strategy_id,
            limit=limit
        )
        return [self._decision_to_dict(d) for d in decisions]

    def _decision_to_dict(self, decision: Decision) -> Dict:
        """Convert decision to dictionary for JSON serialization"""
        return {
            "id": str(decision.id),
            "strategy_id": str(decision.strategy_id),
            "strategy_name": decision.strategy_name,
            "symbol": decision.symbol,
            "exchange": decision.exchange,
            "timestamp": decision.timestamp.isoformat(),
            "action": decision.action,
            "quantity": decision.quantity,
            "price_limit": str(decision.price_limit) if decision.price_limit else None,
            "confidence": decision.confidence,
            "reasoning": decision.reasoning,
            "market_regime": decision.market_regime,
            "execution_status": decision.execution_status,
            "created_at": decision.created_at.isoformat()
        }
