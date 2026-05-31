# Jira Engineering Intelligence Platform (JEIP)

The Jira Engineering Intelligence Platform (JEIP) is a Forge Custom UI application that identifies incomplete, vague, or duplicate Jira tickets in real time. It solves the problem of ticket quality degradation and duplicate work in agile teams by running local rule checks and language model analyses on ticket descriptions as engineers write them.

---

## Architecture

JEIP consists of a React Custom UI, a FastAPI backend, and PostgreSQL and Redis persistence layers. Below are the three technical lifecycles illustrating the request flow, the scoring engine, and the vector search pipeline.

### 1. Unified Client-Server Request Flow
This sequence shows the request lifecycle from the moment a user pauses typing, through client-side debouncing and hashing, to the backend ingestion, Redis cache checks, and Custom UI rendering.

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

### 2. Quality Scoring Engine
This flowchart traces the progression of ticket evaluation inside `TicketScorer`. It illustrates how the rule checker evaluates completeness, derives confidence levels, queries the Anthropic API, and handles external API failures by re-normalizing weights.

```mermaid
flowchart TD
    A[TicketInput enters TicketScorer] --> B[RuleCheckerRegistry selects correct checker by IssueType]
    B --> C["RuleChecker.check() produces List[RuleResult]"]
    C --> D["ScoreAggregator.aggregate() computes completeness sub-score"]
    D --> E["confidence.py derives confidence level per weak field"]
    E --> F["ClaudePayloadBuilder.build() assembles payload with completeness as context"]
    F --> G["ClaudeClient.call() sends payload to Anthropic API"]
    
    G --> H{Does ClaudeResponseParser return valid JSON?}
    
    H -->|Parse Success| I["Extract AISubScores (clarity, actionability, reproducibility, specificity)"]
    I --> J["ScoreAggregator adds AI sub-scores to SubScores model"]
    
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

### 3. Duplicate Vector Similarity Pipeline
This flowchart shows the duplicate checking pathway. It traces the canonical text preparation, the embedding lookup check, and the pgvector similarity query in PostgreSQL.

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

This stack supports low latency, transactional integrity, and static type safety across the monorepo:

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
| **Local Rule Checking** | < 150ms | Deterministic Python checks run synchronously on the server. |
| **Cache Retrieval** | < 20ms | Redis checks the cached score by content hash. |
| **Asynchronous AI Ingestion** | < 3.0s | FastAPI processes Claude queries as non-blocking tasks. |
| **Duplicate Detection Query** | < 500ms | We generate Voyage embeddings and run a pgvector query. |
| **End-to-End Sidebar Render** | < 4.0s | The client hashes content to coordinate parallel requests. |

---

## Data Retention Policy

To comply with Atlassian security standards and minimize storage footprints, JEIP enforces a zero-trust, ephemeral ticket content storage scheme:

| Data Class | Retention Policy | Purpose / Design Decisiveness |
| :--- | :--- | :--- |
| **High-Dimensional Embeddings** | 90 Days | We store embeddings for duplicate search and prune them to limit database index size. |
| **Quality Score Aggregates** | Indefinite | We keep historical scores for trend reporting and analytics. |
| **Raw Ticket Content** | Never Persisted | We keep ticket content in memory and store only the cryptographic content hash. |

---

## Demo

This walkthrough shows the platform capabilities inside a Jira issue.

1. **Step 1: The Incomplete Ticket**: Create a new Bug ticket with the summary `Login broken` and the description `It doesn't work`. Pause typing for 2 seconds. The rule engine returns a score of **7/100** with 5 failed completeness flags.
2. **Step 2: Score Jump on Update**: Replace the fields with a descriptive bug report containing reproduction steps, severity, and targeted components. Pause typing. The score jumps to **74/100**, the Score Ring transitions to green, and the AI panel shows suggested rewrites.
3. **Step 3: Duplicate Warning**: Create another ticket with identical details to an existing ticket. Pause typing. The interface displays a card warning of an **85% match**.
4. **Step 4: Analytics Dashboard**: Open the project analytics page from the navigation sidebar. The dashboard displays average quality trends, score distributions, and ranked failure statistics compiled from the database.

---

## Prerequisites

- **Docker and Docker Compose** (v2.0+)
- **Atlassian Forge CLI** (Node 18 LTS+)
- **Anthropic API key** (with access to Claude Haiku)
- **Voyage AI API key** (with access to `voyage-3-lite`)
- **A Jira Cloud site** (free developer tier is fully sufficient)

---

## Running Locally

Set up the local environment, seed the database, and deploy the Forge app.

1. **Clone the repository**:
   ```bash
   git clone <repository_url>
   cd jira-engineering-intelligence-platform
   ```

2. **Configure environment settings**:
   Copy the template file and enter the API keys:
   ```bash
   cp .env.example .env
   ```

3. **Start services**:
   Start the backend, database, and cache:
   ```bash
   docker-compose up -d
   ```

4. **Run migrations**:
   Apply database migrations with Alembic:
   ```bash
   docker-compose exec backend alembic upgrade head
   ```

5. **Seed analytics**:
   Seed historical data over a 12-week range:
   ```bash
   docker-compose exec backend python scripts/seed_analytics.py --project DEMO --weeks 12
   ```

6. **Deploy the app**:
   Register and deploy the Forge app:
   ```bash
   cd forge-app
   forge register
   forge deploy
   forge install
   ```

7. **Open an issue**:
   Open an issue in your Jira Cloud instance to load the sidebar panel.

---

## Running Tests

The test suite separates unit and integration tests from the evaluation benchmarks.

*   **Unit and Integration Tests**: Run local unit and middleware tests:
    ```bash
    cd backend
    pytest -m "not benchmark"
    ```
*   **Evaluation Benchmarks**: Run the regression tests against the 65 golden tickets:
    ```bash
    cd backend
    pytest -m benchmark
    ```

**Expected Result**: All tests pass, and evaluations score within their specified thresholds.

---

## Design Decisions

This section explains the engineering tradeoffs made in the design of the platform.

1. **Hybrid Rules and LLM Evaluation**
   * **Problem**: Pure LLM evaluation is slow, expensive, and subject to model drift.
   * **Solution**: We run a deterministic local rule check first, then query the LLM only for advanced quality critiques.
   * **Tradeoff**: Running rule checks locally catches simple field omissions in under 150ms and saves LLM token costs. This approach also allows us to pass pre-computed parameters to the LLM to guide its analysis.

2. **PostgreSQL `pgvector` over a Dedicated Vector Database**
   * **Problem**: Storing and searching high-dimensional embeddings usually requires a dedicated vector database, which increases infrastructure and synchronization overhead.
   * **Solution**: We use the `pgvector` extension directly inside PostgreSQL 16.
   * **Tradeoff**: Using `pgvector` eliminates the operational overhead of managing a separate database cluster. It allows us to perform cosine distance queries alongside standard relational queries in a single transaction.

3. **Decoupled Confidence Derivation**
   * **Problem**: LLM confidence scores fluctuate based on prompt phrasing and model temperature, making direct self-assessment unreliable.
   * **Solution**: We compute confidence algorithmically on the server based on the local completeness score.
   * **Tradeoff**: Server-side confidence calculations guarantee that sparse or low-completeness tickets automatically map suggestions to low or medium confidence. This ensures that engineers receive warnings about high-entropy suggestions without relying on the LLM to rate itself.

4. **Project-Level Analytics**
   * **Problem**: Jira team assignments are volatile and map to custom fields or sprint filters that vary across organizations.
   * **Solution**: We aggregate analytics strictly by project boundaries (`project_key`).
   * **Tradeoff**: Project keys are stable, align with Jira permission scopes, and map to primary database foreign keys. This simplifies SQL joins and guarantees clean multitenant tenant isolation.

5. **In-Memory Rate Limiting**
   * **Problem**: We need to protect external API endpoints from abuse and denial of service attacks without introducing database network latency.
   * **Solution**: We enforce rate limits per user via sliding-window deques stored in backend memory.
   * **Tradeoff**: Storing sliding windows in memory keeps requests fast and avoids a Redis network hop. Although counters reset when the application container restarts, this is an acceptable tradeoff for early-stage deployments, and the middleware can be migrated to Redis-backed counters later if needed.
