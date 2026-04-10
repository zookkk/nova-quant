from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
import uuid

router = APIRouter(prefix="/api/risk", tags=["risk-management"])


class RiskRuleRequest(BaseModel):
    strategy_id: str
    rule_type: str  # position_limit, stop_loss, take_profit, daily_loss_limit
    enabled: bool = True
    max_position_pct: Optional[float] = None
    max_total_position_pct: Optional[float] = None
    stop_loss_pct: Optional[float] = None
    take_profit_pct: Optional[float] = None
    max_daily_loss_pct: Optional[float] = None


class RiskRuleResponse(BaseModel):
    id: str
    strategy_id: str
    rule_type: str
    enabled: bool
    max_position_pct: Optional[float]
    max_total_position_pct: Optional[float]
    stop_loss_pct: Optional[float]
    take_profit_pct: Optional[float]
    max_daily_loss_pct: Optional[float]


class RiskEventResponse(BaseModel):
    id: str
    strategy_id: str
    rule_type: str
    level: str
    symbol: Optional[str]
    message: str
    action_taken: Optional[str]
    created_at: str


@router.post("/rules", response_model=RiskRuleResponse)
async def create_risk_rule(request: RiskRuleRequest):
    """Create a new risk rule"""
    return RiskRuleResponse(
        id=str(uuid.uuid4()),
        strategy_id=request.strategy_id,
        rule_type=request.rule_type,
        enabled=request.enabled,
        max_position_pct=request.max_position_pct,
        max_total_position_pct=request.max_total_position_pct,
        stop_loss_pct=request.stop_loss_pct,
        take_profit_pct=request.take_profit_pct,
        max_daily_loss_pct=request.max_daily_loss_pct,
    )


@router.get("/rules", response_model=List[RiskRuleResponse])
async def list_risk_rules(strategy_id: str = Query(...)):
    """List risk rules for a strategy"""
    return []


@router.delete("/rules/{rule_id}")
async def delete_risk_rule(rule_id: str):
    """Delete a risk rule"""
    return {"status": "deleted", "rule_id": rule_id}


@router.get("/events", response_model=List[RiskEventResponse])
async def list_risk_events(
    strategy_id: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
):
    """List risk events"""
    return []


@router.post("/check/order")
async def check_order(
    strategy_id: str = Query(...),
    symbol: str = Query(...),
    side: str = Query(...),
    quantity: float = Query(...),
    price: float = Query(...),
):
    """Check if an order passes risk controls"""
    # Simulated check - always passes in this skeleton
    return {"approved": True, "reason": None}
