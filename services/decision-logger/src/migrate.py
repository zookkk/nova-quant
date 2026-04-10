"""Database migration script for decision-logger service"""
import asyncio

from src.database import engine, Base
from src.models import (
    PromptVersion, MarketRegime, ContextSnapshot, Decision,
    DecisionEvent, DecisionAuditLog, DecisionLineage, ConsistencyMetric
)  # noqa: F401, F403


async def run_migration():
    """Run database migrations"""
    print("Running database migration...")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    print("Migration completed successfully!")


if __name__ == "__main__":
    asyncio.run(run_migration())
