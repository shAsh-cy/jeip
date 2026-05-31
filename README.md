# Jira Engineering Intelligence Platform (JEIP)

The Jira Engineering Intelligence Platform (JEIP) is a production-grade Atlassian Forge Custom UI application designed to solve user-story drift, ticket quality degradation, and duplicate work within agile engineering teams. By combining a deterministic, low-latency local rule engine with advanced large language model (LLM) critique, JEIP identifies incomplete, vague, or gameable Jira tickets in real time as engineers edit them. The platform empowers engineering leads, product managers, and software engineers to maintain high standards of ticket hygiene, prevent duplicate stories through semantic vector search, and monitor sprint-level ticket quality trends via an interactive, secure project analytics dashboard.

---

## Architecture

JEIP is built upon a highly modular, decoupled architecture consisting of a React + TypeScript Custom UI, a FastAPI asynchronous backend, and PostgreSQL + Redis persistence services. Below are the three key technical lifecycles illustrating request propagation, quality scoring, and near-duplicate vector queries:

### 1. Unified Client-Server Request Flow
The sequence below illustrates the end-to-end request lifecycle from the moment a user pauses typing in the Jira issue editor, through client-side debouncing and cryptographically secure hashing, to the parallel liveness-protected backend ingestion gateways, cache checks in Redis, and final Custom UI rendering.

```mermaid
sequenceDiagram
    autonumber
    actor User as Engineer (Jira Panel)
    participant Client as Custom UI (React)
    participant Middleware as Auth & Limit Middleware
    participant Scorer as FastAPI (TicketScorer)
    participant Rules as Deterministic Rules
    participant Redis as Redis Cache (Redis 7)
    participant Claude as Claude Client (Haiku)
    participant DupeService as Duplicate Detection
    participant Voyage as Voyage AI (voyage-3-lite)
    participant DB as PostgreSQL (pgvector)

    %% UI Edit and Debounced Trigger Phase
    User->>Client: Edits Jira Ticket Fields (summary, description, etc.)
    Note over Client: useDebounce waits for 2s idle time
    Client->>Client: Compute client-side content_hash

    %% API Ingestion and Protection Phase
    par Pipeline 1: Scoring and Evaluation
        Client->>Middleware: POST /api/v1/score-ticket (JWT + payload)
        activate Middleware
        Note over Middleware: Validate JWT Atlassian Token
        Note over Middleware: Rate Limiter checks sliding-window requests
        Middleware->>Scorer: Forward validated payload
        deactivate Middleware
        activate Scorer

        %% Scoring Semantic Caching Check
        Scorer->>Redis: Query cached score by content_hash
        activate Redis
        alt Cache Hit
            Redis-->>Scorer: Return cached ScoreResult (cache_hit=True)
            Scorer-->>Client: Return cached evaluation immediately
        else Cache Miss
            Redis-->>Scorer: Return None (cache_hit=False)
            deactivate Redis

            %% Rule Engine Execution
            Scorer->>Rules: Select checker & check() completeness
            Rules-->>Scorer: Return List[RuleResult] & completeness score

            %% Claude Asynchronous Quality Analysis
            Scorer->>Claude: POST analyze() (completeness score + field text)
            activate Claude
            alt Claude Success
                Claude-->>Scorer: Return structured JSON (critique + sub-scores)
            else Claude Malformed Response / API Timeout
                Note over Claude: Graceful degradation logic triggered
                Claude-->>Scorer: Return fallback (ai_error details)
            end
            deactivate Claude

            %% Aggregation & Cache Writing
            Note over Scorer: Compile rules and AI sub-scores
            Note over Scorer: aggregate() and compute_total() composite score
            Scorer->>Redis: Cache compiled ScoreResult under content_hash
            Scorer-->>Client: Return final assembled ScoreResult
            deactivate Scorer
        end

        %% React Client-Side Consolidation
        Note over Client: Consolidated State Update:<br/>Phase 1 (Completeness Rules) & Phase 2 (AI Critique)
        Client->>User: Render highlights, rule flags, and rewrites
    
    %% Parallel Near-Duplicate Semantic Scan Pipeline
    and Pipeline 2: Near-Duplicate Scan
        Client->>DupeService: POST /api/v1/find-duplicates
        activate DupeService
        
        %% Idempotency Embedding Fetch Check
        DupeService->>DB: Query exists check by content_hash
        activate DB
        alt Embedding Exists
            DB-->>DupeService: Return existing vector embedding
        else Embedding Not Exists
            DB-->>DupeService: Return None
            deactivate DB
            DupeService->>Voyage: generate() embedding vector
            activate Voyage
            Voyage-->>DupeService: Return float vector list [1024]
            deactivate Voyage
            DupeService->>DB: store() vector idempotently
        end

        %% Semantic search via pgvector
        DupeService->>DB: find_similar() (cosine distance query, project filter, threshold=0.82)
        activate DB
        DB-->>DupeService: Return ranked DuplicateMatch list
        deactivate DB
        DupeService-->>Client: Return DuplicateResult
        deactivate DupeService
        Note over Client: Update DuplicateCard state
        Client->>User: Display potential duplicate warnings in panel
    end
```

### 2. Isolated Quality Scoring Engine
The flowchart below traces the synchronous-to-asynchronous progression of ticket evaluation inside `TicketScorer`. It details the isolated rule checker lookup, completeness sub-scoring, confidence derivation, structured Anthropic Claude API querying, and the robust fallback pathway that re-normalizes weights to handle external API failures.

```mermaid
flowchart TD
    A[TicketInput enters TicketScorer] --> B[RuleCheckerRegistry selects correct checker by IssueType]
    B --> C["RuleChecker.check() produces List[RuleResult]"]
    C --> D["ScoreAggregator.aggregate() computes completeness sub-score"]
    D --> E["confidence.py derives confidence level per weak field"]
    E --> F["ClaudePayloadBuilder.build() assembles payload with completeness as context"]
    F --> G["ClaudeClient.call() sends payload to Anthropic API"]
    
    G --> H{ClaudeResponseParser.parse() validates response}
    
    %% Branch: Parse Success
    H -->|Parse Success| I["Extract AISubScores (clarity, actionability, reproducibility, specificity)"]
    I --> J["ScoreAggregator adds AI sub-scores to SubScores model"]
    
    %% Branch: Parse Failure / API degraded
    H -->|Parse Failure / Timeout| K["FallbackResponseBuilder: creates rule-only fallback result"]
    K --> L["SubScores model retains None for AI quality metrics"]
    
    J --> M["ScoreAggregator.compute_total() applies platform weights (re-normalization if AI degraded)"]
    L --> M
    
    M --> N["ScoreResult assembled (re-normalized score, rule flags, and suggestions) and returned"]

    style A fill:#e1f5fe,stroke:#0288d1,stroke-width:2px
    style G fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    style H fill:#ede7f6,stroke:#5e35b1,stroke-width:2px
    style K fill:#ffebee,stroke:#c62828,stroke-width:2px
    style N fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
```

### 3. Near-Duplicate Vector Similarity Pipeline
The flowchart below maps the semantic duplication checking pathway. It demonstrates the preparation of canonical ticket text, the check-before-generate idempotency boundary for vector generation via Voyage AI, and the pgvector similarity lookup filter implemented directly in PostgreSQL.

```mermaid
flowchart TD
    A[TicketInput enters DuplicateDetectionService] --> B["VoyageEmbeddingClient.prepare_text() creates canonical text"]
    B --> C{SimilaritySearcher checks: does embedding exist for content_hash?}
    
    %% Branch: exists
    C -->|Exists| D[Skip embedding generation and retrieve cached float vector]
    
    %% Branch: not exists
    C -->|Not Exists| E{Voyage AI generate embedding}
    
    %% Voyage Success / Failure
    E -->|Voyage API Success| F["store() vector idempotently in PostgreSQL with content_hash"]
    E -->|Voyage API Failure| G["Log telemetry error and degrade gracefully"]
    
    D --> H["pgvector cosine similarity query (<=>) with project_key filter & exclude self ticket_id"]
    F --> H
    
    H --> I{"Apply threshold filter (>= 0.82 similarity / <= 0.18 distance)"}
    I --> J["Slice and return Top 3 ranked results as DuplicateResult"]
    G --> K["Return empty DuplicateResult (duplicates=[]) to avoid blocking ingestion pipeline"]

    style A fill:#e1f5fe,stroke:#0288d1,stroke-width:2px
    style C fill:#ede7f6,stroke:#5e35b1,stroke-width:2px
    style E fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    style G fill:#ffebee,stroke:#c62828,stroke-width:2px
    style J fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    style K fill:#eceff1,stroke:#37474f,stroke-width:2px
```

---

## Tech Stack

The technology stack has been selected to ensure high concurrency, transactional integrity, low operational complexity, and strict type safety across the entire monorepo:

| Layer | Technology | Why |
| :--- | :--- | :--- |
| **Frontend** | React, TypeScript, Atlassian Forge Custom UI | Delivers a native, high-performance Atlassian Design System dashboard directly inside Jira sidebars and project pages, fully typed end-to-end. |
| **Backend** | Python 3.12, FastAPI | Provides an ultra-low latency, asynchronous, and modular scoring gateway with native support for Dependency Injection and exception mapping. |
| **Database** | PostgreSQL 16 (with pgvector) | Offers transactional metadata persistence alongside native, indexed vector similarity search (using HNSW/cosine distance) without the overhead of a separate DB cluster. |
| **Cache** | Redis 7 | Serves as a high-performance, short-lived semantic cache to bypass costly LLM calls for identical ticket states and accelerate page refreshes. |
| **Embeddings** | Voyage AI (`voyage-3-lite`) | Generates dense, 1024-dimensional semantic text vectors optimized specifically for engineering and technical documentation at a lower latency profile. |
| **AI** | Claude Haiku (via Anthropic API) | Yields highly structured, deep quality critiques and actionable suggested rewrites in JSON format under strict SLA limits. |
| **Migrations** | Alembic | Version-controls the SQL database schema and pgvector index configurations under an incremental, test-validated workflow. |
| **Testing** | pytest & pytest-asyncio | Executes comprehensive unit test suites and offline-resilient benchmark runs via stateful database and API mock injection layers. |
| **Deployment** | Docker & Docker Compose | Containerizes microservices, PostgreSQL, and Redis networks into a repeatable, single-command development bootstrap. |

---

## Performance Targets

JEIP is optimized for real-time interaction in the Jira sidebar, demanding strict latency controls to match developer typing speeds:

| Operation / Metric | Target SLA | Strategy |
| :--- | :--- | :--- |
| **Local Rule Checking** | < 150ms | Synchronous, fully compiled deterministic Python verification |
| **Cache Retrieval** | < 20ms | Redis in-memory lookup via namespaced content hash keys |
| **Asynchronous AI Ingestion** | < 3.0s | Non-blocking, isolated network tasks utilizing Claude Haiku |
| **Duplicate Detection Query** | < 500ms | Voyage AI generation combined with pgvector indexed search |
| **End-to-End Sidebar Render** | < 4.0s | Debounced client-side Web Crypto hashing, parallel backend routing |

---

## Data Retention Policy

To comply with Atlassian security standards and minimize storage footprints, JEIP enforces a zero-trust, ephemeral ticket content storage scheme:

| Data Class | Retention Policy | Purpose / Design Decisiveness |
| :--- | :--- | :--- |
| **High-Dimensional Embeddings** | 90 Days | Retained for near-duplicate search; garbage collected to limit pgvector index overhead. |
| **Quality Score Aggregates** | Indefinite | Preserved in PostgreSQL for historical trend reporting and sprint dashboard analytics. |
| **Raw Ticket Content** | Never Persisted | Kept strictly in memory during execution; only the cryptographic content hash is saved. |

---

## Demo

The complete 60-second interactive demo walks through the core capabilities of the platform inside a Jira issue:

1. **Step 1: The Incomplete Ticket**: Create a new Bug ticket with summary `Login broken` and description `It doesn't work`. Pause typing for 2s. Observe the rule engine instantly return a score of **7/100** with 5 failed completeness flags.
2. **Step 2: Score Jump on Update**: Replace the fields with a highly descriptive bug report (e.g., including reproduction steps, high severity, and targeted components). Pause typing. Observe the score dynamically jump to **74/100**, the Score Ring transition to green, and Claude return high-confidence rewrite suggestions.
3. **Step 3: Duplicate Warning**: Create another ticket `DEMO-DUPE-B` with semantically identical details to another existing ticket. Pause typing. Observe the platform trigger a near-duplicate card displaying a **85% match** warning, preventing duplicate tasks.
4. **Step 4: Quality Control Center**: Open the project analytics page from the navigation sidebar. Observe real-time sprint average quality trends, 5-tier distributions, and ranked team failure statistics compiled from historical pgvector logs.

---

## Prerequisites

- **Docker and Docker Compose** (v2.0+)
- **Atlassian Forge CLI** (Node 18 LTS+)
- **Anthropic API key** (with access to Claude Haiku)
- **Voyage AI API key** (with access to `voyage-3-lite`)
- **A Jira Cloud site** (free developer tier is fully sufficient)

---

## Running Locally

Follow these steps to bootstrap your local environment, seed analytics, and deploy the Forge app:

1. **Clone the repository**:
   ```bash
   git clone <repository_url>
   cd jira-engineering-intelligence-platform
   ```

2. **Configure environment settings**:
   Copy `.env.example` to `.env` and fill in the required API keys and connection parameters:
   ```bash
   cp .env.example .env
   ```

3. **Spin up Docker services**:
   Start the database, caching, and backend servers:
   ```bash
   docker-compose up -d
   ```

4. **Run database migrations**:
   Apply SQL schema structures using Alembic:
   ```bash
   docker-compose exec backend alembic upgrade head
   ```

5. **Seed analytics telemetry data**:
   Seed realistic, statistically structured historical data over a 12-week range:
   ```bash
   docker-compose exec backend python scripts/seed_analytics.py --project DEMO --weeks 12
   ```

6. **Deploy the Forge app**:
   Register, build, and deploy the React Custom UI app:
   ```bash
   cd forge-app
   forge register
   forge deploy
   forge install
   ```

7. **Open a Jira Ticket**:
   Navigate to your Jira Cloud development site and open any issue; the JEIP Sidebar Panel will instantly render inside the issue options sidebar.

---

## Running Tests

The platform includes a robust testing boundary separating fast unit tests from the golden benchmark evaluation suite:

*   **Unit and Integration Tests**: Runs the fully isolated fast-feedback unit and middleware tests:
    ```bash
    cd backend
    pytest -m "not benchmark"
    ```
*   **Evaluation Suite (Golden Benchmarks)**: Runs the complete anti-gaming regression dataset (65 tickets) offline-isolated via conftest mock injections:
    ```bash
    pytest -m benchmark
    ```

**Expected Result**: All 65 golden tickets successfully score within their category-appropriate SLA thresholds, 27 tests (including the 8 evaluation scenarios) are verified green, and zero warnings are generated.

---

## Design Decisions

Every architectural decision in JEIP has been designed to be highly defensible in senior software engineering interviews:

1. **Hybrid Deterministic Rules + LLM Evaluation**: Traditional pure-AI scoring is susceptible to model drift, high latency, and high token costs. By wrapping evaluations in a deterministic local rule engine first, we catch simple field omissions (completeness score) in under 150ms before even invoking Claude. This bounds AI costs, guides model context via pre-computed parameters, and guarantees consistent baseline quality assertions.
2. **PostgreSQL `pgvector` over Dedicated Vector Databases**: In keeping with the principle of reducing system operational complexity, `pgvector` is utilized directly inside PostgreSQL 16. This removes the overhead of deploying, syncing, and learning a separate vector database cluster (like Pinecone or Milvus). It lets us run high-performance cosine distance calculations (`<=>`) alongside relational joins (`ScoreRecord`) in a single ACID-compliant transactional query.
3. **Decoupled Confidence Derivation**: AI model confidence ratings can fluctuate due to prompt phrasing variations. Rather than relying on Claude to self-assess its confidence level, confidence is computed algorithmically on the server side using the deterministic completeness score. Sparse tickets automatically map suggestions to `LOW` or `MEDIUM` confidence to alert engineers of high-entropy LLM critiques, maintaining platform trust.
4. **Project-Level Analytics vs. Team-Level**: Team assignments in Jira are frequently volatile, mapping differently across organizations via custom fields, group assignments, or sprint filters. Mappings based on project boundaries (`project_key`) align directly with Jira's permission scopes and database foreign keys, ensuring highly robust data integrity, low query joins overhead, and clean multitenant tenant isolation.
5. **In-Memory Rate Limiting for Phase 1**: To prevent malicious API abuse or denial of service attempts on external endpoints, rate limits are enforced via middleware using sliding-window deques inside backend memory. While this resets on container restart, it avoids unnecessary network latency during early-stage scale and provides a clean, well-documented architecture that is easily migratable to Redis-backed limit counters as demand climbs.
