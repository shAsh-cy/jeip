# JEIP 60-Second Interactive Demo Guide

This document outlines the exact execution script, presenter talking points, graceful degradation talking guides, and senior architectural defense answers for demonstrating the Jira Engineering Intelligence Platform (JEIP) in Atlassian technical interviews.

---

## 1. Prerequisites

Ensure the following are prepared before commencing the live demonstration:
1. **Jira Cloud Site**: Free developer instance active, with a demo project initialized (e.g. key `DEMO`).
2. **Platform Services Started**: Docker services active (`docker-compose up -d`).
3. **Database Migrated**: Alembic structures applied (`docker-compose exec backend alembic upgrade head`).
4. **Seeder Executed**: Historical analytics populated (`docker-compose exec backend python scripts/seed_analytics.py --project DEMO --weeks 12`).
5. **Demo Dataset Loaded**: Seeding demo ticket records (`docker-compose exec backend python scripts/load_demo.py`).
6. **Forge App Active**: React issue panel Custom UI and dashboard Custom UI deployed and installed (`forge deploy` & `forge install`).

---

## 2. The 60-Second Live Demo Script

| Time | Action | Visual Presentation | Presenter Talking Points |
| :--- | :--- | :--- | :--- |
| **00:00 - 00:15** | **The Weak Ticket** | Create/Edit a bug inside Jira. Set Summary: `Login broken` and Description: `It doesn't work`. Pause typing. | *"Here we have a typical incomplete bug ticket. The local rule engine processes the issue in under 150ms. As we see in the JEIP sidebar, the Score Ring has evaluated to a failing **7/100**. This low score is due to deterministic rule violations: no reproduction steps, no component, and no severity rating. Down below, we are presented with 5 distinct completeness flags outlining exactly what needs to be fixed before we assign this ticket."* |
| **00:15 - 00:30** | **The Improved Ticket** | Replace fields. Summary: `Critical memory leak in cache ingestion worker during heavy load`, Description: `Under high traffic volume, the cache ingestion worker experiences a gradual memory leak. Expected outcome: stable memory. Actual outcome: memory leak leads to crash.`, Reproduction Steps: `1. Spin up worker. 2. Generate 1000 req/sec load. 3. Monitor memory RSS.`, Severity: `HIGH`, Component: `Cache-Worker`. Pause typing. | *"Now let's replace this description with a complete, well-formed bug report containing explicit outcomes, component targets, and reproduction steps. On pause, the score dynamically jumps to **74/100**. Because we passed the completeness threshold of 70, the Score Ring transitions from orange to green and derives **HIGH confidence** recommendations. Claude Haiku has parsed the new description and populated clean suggested rewrites, which engineers can copy with a single click."* |
| **00:30 - 00:45** | **Near-Duplicate Check** | Create a new ticket `DEMO-DUPE-B` with Summary: `Peak load checkouts trigger database connection pool exhaustion` and Description: `When checkout load spikes during high concurrent peaks, the connection pool gets completely exhausted and timed out.` Pause typing. | *"In parallel with scoring, a background pgvector similarity check runs automatically. Here we've entered a new ticket `DEMO-DUPE-B`. The database runs a cosine distance scan over existing ticket embeddings. Instantly, the panel displays a **Duplicate Warning Card** indicating a **85% match** with ticket `DEMO-DUPE-A` (`Database pool exhaustion on peak checkout load`). This immediate warning prevents engineering teams from wasting time on duplicate tickets."* |
| **00:45 - 00:60** | **Sprint Analytics** | Open the Project Analytics dashboard page from the project sidebar navigation. | *"Finally, we navigate to the JEIP Project Dashboard. This acts as the project-level control center. It leverages Postgres window aggregates to compile overall average scores, 12-week quality trends, score distributions, and the top 5 recurring rule violations. Instead of reviewing code post-sprint, engineering leads can monitor quality telemetry in real time."* |

---

## 3. How to Defend Slow or Failing Claude API Call

> **The Pitch: Degraded state is a FEATURE, not a failure.**
>
> If the Anthropic API is slow or times out during a live demo, stay completely calm. Address it as an architectural feature:
> 
> *"Notice that even though the external AI critique API has timed out or is returning high latency, the JEIP platform continues to function perfectly. This is due to our **Graceful Degradation Architecture**. Rather than raising a 500 error or stalling the UI, the backend intercepted the network exception. It dynamically fell back to a completeness-only scoring model, re-normalizing the weights, and instantly returned the rule flags with an 'AI Critique Temporarily Degraded' alert. The system remains fully usable and protects Atlassian SLA targets even when external services are entirely offline."*

---

## 4. Key Architectural Interview Questions & Answers

### Q1: Why did you build a hybrid Local Rules + LLM model instead of sending everything to Claude?
* **Answer**: *"A pure-AI evaluation engine is too expensive, slow, and non-deterministic for a core Jira sidebar. Sending sparse tickets directly to Claude wastes API tokens and forces the model to perform low-value syntax checks (like verifying if a description field is empty). By running a local, synchronous rule engine first in Python under 150ms, we catch simple compliance failures instantly. We only trigger the LLM to perform high-value semantic reviews (like clarity and specificity checks) on tickets that are structurally complete, saving up to 60% on API costs while keeping response times fast."*

### Q2: Why did you choose `pgvector` inside PostgreSQL instead of a dedicated vector database like Pinecone?
* **Answer**: *"Using a dedicated vector database introduces a massive source of operational complexity and structural risk: we would have to keep two systems (relational metadata and vector indexes) in sync, handle double writes, write complex reconciliation scripts, and pay for another cluster. PostgreSQL 16 with `pgvector` lets us store dense Voyage AI embeddings directly in the `ticket_embeddings` table. This allows us to run extremely fast cosine distance searches (`<=>`) and join directly with ticket relational data (`ScoreRecord`) in a single ACID-compliant transactional query, minimizing architecture footprint."*

### Q3: Why is rate-limiting handled in-memory rather than in Redis for Phase 1?
* **Answer**: *"For early scaling, in-memory rate limiting using sliding-window deques avoids extra network round-trips to Redis during simple health checks or public metric calls, maximizing core throughput. While in-memory state resets on container restart, it serves as a robust protection layer during initial rollouts. The rate-limiting middleware is designed using clean OOP principles and dependency interfaces, leaving a clear migration path to swap in a Redis-backed token bucket client as multi-instance scaling demands it without modifying any business routes."*
