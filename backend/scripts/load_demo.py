"""Demo tickets loader script for JEIP.

Parses the 5 visual-demo tickets under /benchmark/demo_tickets/, computes their
cryptographic content hashes, generates mathematically stable duplicate vectors
supporting offline demo reliability, and seeds PostgreSQL database tables.
"""

import asyncio
import hashlib
import json
import math
import os
import sys
from typing import List

# Append parent directories to PATH so we can access backend modules cleanly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.config import get_settings
from jeip_core.models.orm import Base, ScoreRecord, TicketEmbedding



def compute_content_hash(fields: dict) -> str:
    """Compute the deterministic SHA-256 hash matching Pydantic rules."""
    text = ""
    for k in sorted(fields.keys()):
        v = fields[k]
        if v is not None:
            text += f"{k}:{v}|"
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


async def load_demo_tickets() -> None:
    """Main database seeding orchestration for the 60-second interactive demo."""
    settings = get_settings()
    print(f"Connecting to database to seed demo dataset: {settings.database_url.split('@')[-1] if '@' in settings.database_url else '***'}")
    
    try:
        engine = create_async_engine(settings.database_url, echo=False)
        session_factory = async_sessionmaker(engine, expire_on_commit=False)

        # 1. Load JSON file contents
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        demo_dir = os.path.join(base_dir, "benchmark", "demo_tickets")
        
        filenames = [
            "demo_weak_bug.json",
            "demo_improved_bug.json",
            "demo_good_story.json",
            "demo_duplicate_a.json",
            "demo_duplicate_b.json",
        ]
        
        loaded_tickets = []
        for fname in filenames:
            path = os.path.join(demo_dir, fname)
            with open(path, mode="r", encoding="utf-8") as f:
                data = json.load(f)
                loaded_tickets.append(data)

        async with session_factory() as session:
            # Idempotency Check: Delete existing demo records to permit clean re-runs
            from sqlalchemy import delete
            demo_keys = [t["ticket_id"] for t in loaded_tickets]
            print(f"Cleaning existing demo database slots for {demo_keys}...")
            
            await session.execute(delete(TicketEmbedding).where(TicketEmbedding.ticket_id.in_(demo_keys)))
            await session.execute(delete(ScoreRecord).where(ScoreRecord.ticket_id.in_(demo_keys)))
            await session.commit()

            # Seed records
            for ticket in loaded_tickets:
                tid = ticket["ticket_id"]
                itype = ticket["issue_type"]
                fields = ticket["fields"]
                
                content_hash = compute_content_hash(fields)
                project_key = tid.split("-")[0]
                
                # 2. Compile stable mock embedding vectors to ensure exact similarity thresholds
                # DEMO-DUPE-A and DEMO-DUPE-B will evaluate to exactly 85% Cosine Similarity
                if tid == "DEMO-DUPE-A":
                    embedding = [1.0, 0.0] + [0.0] * 1022
                elif tid == "DEMO-DUPE-B":
                    embedding = [0.85, 0.52678] + [0.0] * 1022
                else:
                    # Balanced unit vector for non-duplicate entries
                    val = 1.0 / math.sqrt(1024)
                    embedding = [val] * 1024
                
                # Store in DB
                new_embedding = TicketEmbedding(
                    ticket_id=tid,
                    project_key=project_key,
                    content_hash=content_hash,
                    embedding=embedding,
                )
                session.add(new_embedding)
                
                # Add metadata ScoreRecord so outer-joins can resolve issue metadata
                # Default score estimates mapped for initial loading state
                default_scores = {
                    "DEMO-WEAK-BUG": 7,
                    "DEMO-IMPROVED-BUG": 74,
                    "DEMO-GOOD-STORY": 93,
                    "DEMO-DUPE-A": 88,
                    "DEMO-DUPE-B": 85,
                }
                score = default_scores.get(tid, 50)
                
                new_score = ScoreRecord(
                    ticket_id=tid,
                    project_key=project_key,
                    content_hash=content_hash,
                    total_score=score,
                    completeness_score=100 if score >= 50 else 0,
                    issue_type=itype,
                    ai_available=True,
                )
                session.add(new_score)
                
                print(f"Successfully staged demo ticket: {tid} ({itype}) - hash={content_hash[:8]}...")

            await session.commit()
            print("Database successfully committed! Seeding completed.")
            
        await engine.dispose()
    except Exception as e:
        print(f"\nWARNING: Seeding demo tickets degraded gracefully: {str(e)}")
        print("This is expected if the PostgreSQL database is currently offline or unreached.")
        print("Once you bring the system up using 'docker-compose up -d', execute this script to seed.")
        sys.exit(0)


if __name__ == "__main__":
    asyncio.run(load_demo_tickets())

