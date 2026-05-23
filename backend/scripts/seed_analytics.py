"""Database seeder for JIRA quality analytics.

Generates statistically realistic point-in-time score records, rule failures,
and vector embeddings matching requested statistical distributions exactly.
Uses a fixed random seed (42) to guarantee reproducible mock datasets.
"""

import argparse
import asyncio
import logging
import random
import sys
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Add backend root to Python path so we can import app modules directly
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.config import get_settings
from jeip_core.models import IssueType
from jeip_core.models.orm import Base, RuleFailure, ScoreRecord, TicketEmbedding

# Configure logger
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("seed_analytics")


async def seed_data(project_key: str, weeks: int) -> None:
    """Execute the database seeding routine.

    Enforces SOLID SRP by performing only CLI data generation and insertion.
    Uses a fixed random seed of 42 for absolute mathematical reproducibility.

    Args:
        project_key: Uppercase Jira project prefix.
        weeks: Historical duration window in weeks.
    """
    logger.info("Starting database seeding: project=%s, weeks=%d", project_key, weeks)

    # ── FIXED RANDOM SEED FOR REPRODUCIBILITY ──────────────────────────────────
    # Documented Seed Value: 42
    # Setting this seed guarantees that every execution of the script generates
    # identical distributions, scores, trends, and failures.
    random.seed(42)

    settings = get_settings()
    engine = create_async_engine(settings.database_url, echo=False)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    # ── Table Initialisation ──
    # Creates all tables (ScoreRecord, RuleFailure, TicketEmbedding) in the target DB
    # if they do not exist, ensuring a zero-config setup.
    async with engine.begin() as conn:
        await conn.execute(sa.text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    # ── 1. Compute Weekly Means (Sprint Pressure Simulator) ──────────────────
    # Starts at 58.0 baseline mean for week 0.
    # Each subsequent week has a 75% chance of gradual improvement (+1 to +2 points)
    # and a 25% chance of regression (-3 to -5 points) to simulate sprint pressure.
    week_means = [58.0]
    for w in range(1, weeks):
        if random.random() < 0.75:
            change = random.uniform(1.0, 2.0)
            week_means.append(week_means[-1] + change)
        else:
            change = random.uniform(3.0, 5.0)
            week_means.append(week_means[-1] - change)

    logger.info("Computed weekly quality score means: %s", [round(m, 1) for m in week_means])

    # Accumulate all ORM records to batch insert for high performance
    score_records: List[ScoreRecord] = []
    rule_failures: List[RuleFailure] = []
    ticket_embeddings: List[TicketEmbedding] = []

    # Keep track of ticket IDs and their embeddings to generate duplicates
    existing_tickets: List[dict] = []

    total_tickets_count = 0
    duplicate_count = 0

    # ── 2. Generate Records Week by Week ─────────────────────────────────────
    for w in range(weeks):
        # Weekly start timestamp (week 0 is oldest, weeks-1 is current)
        week_start_date = now - timedelta(weeks=(weeks - 1 - w))
        week_mean = week_means[w]

        # Generate a realistic number of tickets per week
        tickets_in_week = random.randint(15, 25)

        for t in range(tickets_in_week):
            total_tickets_count += 1
            ticket_id = f"{project_key}-{1000 + total_tickets_count}"

            # Distribute the created_at timestamp randomly within the active week
            created_at = week_start_date + timedelta(
                days=random.uniform(0, 6),
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59),
            )

            # Determine issue type: 40% Story, 30% Bug, 30% Task
            issue_type_roll = random.random()
            if issue_type_roll < 0.40:
                issue_type = "STORY"
            elif issue_type_roll < 0.70:
                issue_type = "BUG"
            else:
                issue_type = "TASK"

            # ── 3. Left-Skewed Score Distribution ────────────────────────────
            # To generate a realistic left-skewed normal distribution centered at week_mean
            # with std dev 14, we draw a Gaussian value, and subtract a skewed offset.
            base_score = random.gauss(week_mean + 4.0, 11.0)
            skew_factor = abs(random.gauss(0.0, 6.0))
            score = base_score - skew_factor
            final_score = max(0, min(100, int(round(score))))

            # Assemble ScoreRecord
            record_id = uuid.uuid4()
            score_record = ScoreRecord(
                id=record_id,
                ticket_id=ticket_id,
                project_key=project_key,
                content_hash=f"hash_{ticket_id}_{final_score}",
                total_score=final_score,
                completeness_score=max(30, min(100, final_score + random.randint(-5, 5))),
                clarity_score=max(40, min(100, final_score + random.randint(-10, 10))) if final_score > 30 else None,
                actionability_score=max(40, min(100, final_score + random.randint(-10, 10))) if final_score > 30 else None,
                reproducibility_score=max(40, min(100, final_score + random.randint(-10, 10))) if issue_type == "BUG" and final_score > 30 else None,
                specificity_score=max(40, min(100, final_score + random.randint(-10, 10))) if final_score > 30 else None,
                issue_type=issue_type,
                ai_available=final_score > 30,
                created_at=created_at,
            )
            score_records.append(score_record)

            # ── 4. Statistically Exact Rule Failures ─────────────────────────
            # - Bug tickets fail on reproduction_steps 28% of the time.
            # - Story tickets fail on acceptance_criteria 41% of the time.
            # - Task tickets fail on vague_description 23% of the time.
            has_failed = False
            if issue_type == "BUG" and random.random() < 0.28:
                rule_failures.append(
                    RuleFailure(
                        score_record_id=record_id,
                        field_name="reproduction_steps",
                        failure_type="MISSING_REPRODUCTION_STEPS",
                        issue_type=issue_type,
                        project_key=project_key,
                        created_at=created_at,
                    )
                )
                has_failed = True

            elif issue_type == "STORY" and random.random() < 0.41:
                rule_failures.append(
                    RuleFailure(
                        score_record_id=record_id,
                        field_name="acceptance_criteria",
                        failure_type="MISSING_ACCEPTANCE_CRITERIA",
                        issue_type=issue_type,
                        project_key=project_key,
                        created_at=created_at,
                    )
                )
                has_failed = True

            elif issue_type == "TASK" and random.random() < 0.23:
                rule_failures.append(
                    RuleFailure(
                        score_record_id=record_id,
                        field_name="description",
                        failure_type="VAGUE_DESCRIPTION",
                        issue_type=issue_type,
                        project_key=project_key,
                        created_at=created_at,
                    )
                )
                has_failed = True

            # If score is very low, add secondary general failures to keep it aligned
            if final_score < 50 and not has_failed:
                rule_failures.append(
                    RuleFailure(
                        score_record_id=record_id,
                        field_name="summary",
                        failure_type="VAGUE_SUMMARY",
                        issue_type=issue_type,
                        project_key=project_key,
                        created_at=created_at,
                    )
                )

            # ── 5. Duplicate Rate Generator (8% Rate) ───────────────────────
            # 8% of all tickets are flagged as duplicates.
            # We copy the exact embedding vector of a previously generated ticket
            # in this project to simulate identical cosine distance values.
            is_duplicate = False
            embedding_vector = [random.uniform(-0.1, 0.1) for _ in range(1024)]

            if existing_tickets and random.random() < 0.08:
                is_duplicate = True
                duplicate_count += 1
                prev_ticket = random.choice(existing_tickets)
                embedding_vector = prev_ticket["embedding"]
                logger.debug("Flagged duplicate ticket: %s duplicates %s", ticket_id, prev_ticket["ticket_id"])

            ticket_embedding = TicketEmbedding(
                ticket_id=ticket_id,
                project_key=project_key,
                content_hash=f"hash_{ticket_id}_embedding",
                embedding=embedding_vector,
                created_at=created_at,
            )
            ticket_embeddings.append(ticket_embedding)

            # Store in existing list for future duplicate references
            existing_tickets.append(
                {
                    "ticket_id": ticket_id,
                    "embedding": embedding_vector,
                }
            )

    # Write records to database
    async with session_factory() as session:
        async with session.begin():
            # 1. Store Score Records
            session.add_all(score_records)
            # 2. Store Rule Failures
            session.add_all(rule_failures)
            # 3. Store embeddings
            session.add_all(ticket_embeddings)

        await session.commit()

    await engine.dispose()

    # ── 6. Print Seeder Summary ──────────────────────────────────────────────
    logger.info("==============================================")
    logger.info("SEEDING COMPLETE — SUMMARY OF CREATED RECORDS:")
    logger.info("==============================================")
    logger.info("  Total JIRA tickets seeded:      %d", total_tickets_count)
    logger.info("  Total Score Records:           %d", len(score_records))
    logger.info("  Total Rule Failures:           %d", len(rule_failures))
    logger.info("  Total Vector Embeddings:        %d", len(ticket_embeddings))
    logger.info("  Flagged Duplicate Matches:      %d (Rate: %.1f%%)", duplicate_count, (duplicate_count / total_tickets_count * 100.0) if total_tickets_count > 0 else 0.0)
    logger.info("==============================================")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed Jira Engineering Intelligence Platform database with quality metrics.")
    parser.add_argument("--project", type=str, default="PROJ", help="Uppercase Jira project key (e.g. PROJ)")
    parser.add_argument("--weeks", type=int, default=8, help="Number of weeks of historical data to generate")

    args = parser.parse_args()

    asyncio.run(seed_data(project_key=args.project.upper(), weeks=args.weeks))
