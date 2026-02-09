# Engineering Specification: Automated Behavioral Synthesis and Psychometric Profiling Engine for Social Media Intelligence

The digital footprint of an individual in the contemporary era is most profoundly articulated through their interactions within pseudonymous community-driven platforms, where the absence of direct social pressure often reveals more authentic behavioral patterns, interests, and ideological leanings. Reddit, with its extensive network of subreddits and deep threaded discussions, offers a rich corpus for psychometric analysis and user profiling. The system described in this document is an expert-level architecture designed to ingest, process, and synthesize these interaction histories into high-fidelity behavioral profiles. This design document adheres to industry best practices for software engineering, emphasizing scalability, resilience, and strict compliance with the evolving data governance policies of the source platform.

## Technical Context and Landscape

The technical landscape for social media data extraction has undergone a fundamental shift following the 2023 restructuring of the Reddit Data API ecosystem. Previously, large-scale data harvesting was relatively unrestricted, but the current environment requires a more sophisticated, efficiency-first approach to mitigate the impacts of stringent rate limiting and commercial data access tiers. For any developer or engineer, the primary challenge lies in balancing the depth of data retrieval with the operational constraints imposed by the platform to ensure fair resource allocation and infrastructure stability.

The emergence of transformer-based large language models (LLMs) has revolutionized the capacity to perform nuanced profiling. Traditional natural language processing (NLP) techniques, which often relied on simple keyword matching or statistical topic modeling like Latent Dirichlet Allocation (LDA), were limited in their ability to capture the latent psychological traits of a user. Modern architectures now leverage the deep semantic understanding of models such as Llama-3 and Mistral-7B to perform zero-shot and few-shot psychometric extraction, enabling the generation of profiles that encompass not just interests, but also cognitive styles, personality traits (Big Five), and longitudinal behavioral shifts.

The design of this system is further influenced by the legal and ethical frameworks governing personal data. As an "independent controller" of Reddit Personal Data, the application assumes significant responsibilities under global regulations such as the General Data Protection Regulation (GDPR) and the California Consumer Privacy Act (CCPA). This necessitates a design that incorporates automated data retention policies, robust encryption, and transparency in how profiles are constructed and used.

### Reddit API Operational Constraints

Interacting with the Reddit API requires a nuanced understanding of its rate-limiting mechanisms and response behaviors. For authenticated OAuth2 clients, the platform provides a specific request budget that must be managed with high precision to avoid the 429 (Too Many Requests) status code, which can lead to temporary or permanent blocking.

| **Parameter**          | **Specification**                  | **Impact on System Design**                                  |
| ---------------------- | ---------------------------------- | ------------------------------------------------------------ |
| OAuth Baseline Limit   | 100 Queries Per Minute (QPM)       | Requires a token-bucket or leaky-bucket rate limiter to smooth out bursts. |
| Window Type            | 10-minute rolling window           | Necessitates stateful tracking of API usage across multiple worker threads. |
| Unauthenticated Limit  | 10 Queries Per Minute (QPM)        | Insufficient for production; mandates OAuth2 implementation for all core services. |
| Response Headers       | X-Ratelimit-Used, Remaining, Reset | Critical for dynamic throttling and defining backoff periods. |
| NSFW Restriction       | Restricted since 2023              | Data ingestion must include logic to filter or exclude mature content by default. |
| User-Agent Requirement | Descriptive, unique ID             | Must follow `<platform>:<app ID>:<version> (by /u/<username>)` to avoid automated banning. |



The 100 QPM limit translates to roughly 144,000 requests per day, assuming a perfectly steady rate. However, because user history retrieval is inherently bursty—often requiring dozens of calls in rapid succession to paginate through years of history—the system must implement a sophisticated queueing strategy that respects the 10-minute rolling average while allowing for short-term bursts within the minute.

## Architectural Rationale and Technology Selection

The architectural philosophy for this application is built on the principle of decoupled micro-services, ensuring that high-latency operations such as API pagination and LLM inference do not block the user interface or degrade system responsiveness. The stack is optimized for the Python ecosystem, which remains the industry standard for AI and data science applications due to its mature library support for libraries like PyTorch, LangChain, and FastAPI.

### Primary Tech Stack Justification

The selection of the following technologies is driven by the need for rapid development cycles, high-performance asynchronous I/O, and the ability to scale to millions of tasks without fundamental code changes.

| **Layer**        | **Selected Technology**   | **Engineering Justification**                                |
| ---------------- | ------------------------- | ------------------------------------------------------------ |
| Frontend         | Next.js 15 (React 19)     | Provides server-side rendering (SSR) for SEO and performance, with built-in support for streaming AI responses. |
| Backend API      | FastAPI (Python)          | High-performance asynchronous framework; native support for Pydantic for data validation and OpenAPI for documentation. |
| Task Processing  | Celery                    | Distributed task queue system that allows offloading of long-running API fetches and processing tasks. |
| Message Broker   | Redis                     | Low-latency in-memory store for task queuing and transient result storage. |
| Primary Database | PostgreSQL                | Relational database providing transactional integrity and flexible JSONB storage for dynamic user profiles. |
| Vector Storage   | pgvector (Postgres)       | Enables semantic similarity search within the relational database, simplifying the RAG pipeline. |
| Observability    | Arize Phoenix / LangSmith | Specialized tracing for LLM applications to monitor costs, latency, and hallucinations. |



The choice of FastAPI over Node.js or Django is particularly relevant for this domain. FastAPI’s native support for asynchronous programming allows a single server process to handle thousands of concurrent connections, which is essential when multiple background tasks are reporting their status to the web layer. Furthermore, the proximity of the backend to Python-based LLM frameworks like LangChain and LlamaIndex reduces the overhead associated with cross-language communication in the analysis pipeline.

## Ingestion Engine: Reddit API Integration and Pagination

The ingestion engine is the first critical component of the system, responsible for the deep retrieval of a user's textual history. This process is complex due to Reddit's anchor-based pagination and the hierarchical nature of comment threads.

### Hierarchical Data Retrieval

When profiling a user, the system must consider both their top-level submissions and their comments within threads. Reddit's API exposes these through the `/user/{username}/overview` endpoint, which returns a unified listing of both types. To retrieve a complete history, the engine must implement a recursive or iterative pagination strategy using the `after` and `before` parameters.

Each item in a Reddit listing has a unique "fullname" (a combination of the object type and its ID, such as `t1_` for comments and `t3_` for submissions). To fetch the next page, the `after` parameter must be set to the fullname of the last item on the current page. The engine continues this process until it reaches the pre-defined depth limit or the API returns an empty set.

| **Prefix** | **Object Type** | **Importance for Profiling**                                 |
| ---------- | --------------- | ------------------------------------------------------------ |
| `t1_`      | Comment         | Primary source for sentiment and psychometric markers.       |
| `t2_`      | Account         | Necessary for tracking account deletion and retention compliance. |
| `t3_`      | Submission      | Provides insight into user-initiated topics and interests.   |
| `t4_`      | Message         | Generally ignored for public profiling; excluded for privacy reasons. |
| `t5_`      | Subreddit       | Essential for categorizing user interests via community affiliation. |



The ingestion logic must also handle the "Comment Forest" structure, particularly if the analysis requires context beyond the user's own words. Using techniques inspired by PRAW (Python Reddit API Wrapper), the engine can use `replace_more(limit=0)` to flatten a comment tree and retrieve all relevant interactions while ignoring the "load more comments" links that would otherwise introduce excessive latency and API calls.

### Resilience and Error Handling

Given the frequency of 429 errors and temporary API instability, the ingestion engine implements an exponential backoff strategy. If a request fails due to rate limits, the system identifies the reset time from the `X-Ratelimit-Reset` header and pauses the specific task until the quota is replenished. This logic is encapsulated within the Celery task retry mechanism:

```
@app.task(bind=True, autoretry_for=(RateLimitException,), retry_backoff=True)
```

By using `retry_backoff=True`, Celery automatically increases the wait time between retries, reducing the pressure on the Reddit servers and ensuring that the application remains a "responsible builder".

## Distributed Task Orchestration and Background Workers

Profiling a user with thousands of posts is a time-intensive process that cannot be handled within the request-response cycle of a standard web call. Instead, the application utilizes a distributed task architecture where the API server acts as a producer and Celery workers act as consumers.

### The Producer-Consumer Workflow

When a profiling request is received, the FastAPI backend performs an initial validation of the username and checks the local cache in PostgreSQL for a recent profile. If no valid profile exists, the following sequence is initiated:

1. **Task Initiation:** The backend calls `profile_user_task.delay(username)`. This places a message containing the user ID into the Redis broker.
2. **Asynchronous Response:** The backend returns a 202 Accepted status to the frontend, along with a unique `task_id`.
3. **Worker Execution:** A Celery worker pulls the task from Redis and begins the ingestion process. This involves multiple sequential API calls to fetch history.
4. **Result Persistence:** Once ingestion and analysis are complete, the worker updates the PostgreSQL database with the finished profile and marks the task as successful in the Redis result backend.
5. **Status Polling:** The frontend uses the `task_id` to periodically check the status of the job or receives a notification via a WebSocket connection when the process is complete.

This architecture ensures that the web server remains free to handle new user requests even as hundreds of profiling jobs are running in the background. Furthermore, because Celery supports horizontal scaling, additional worker nodes can be added to the cluster during periods of high demand without requiring changes to the core application logic.

### Advanced Workflow Orchestration

For high-depth profiles, the system employs task "Chords" to parallelize the process. For instance, a profile might be broken into three concurrent tasks: fetching comments, fetching submissions, and fetching subreddit metadata. These tasks run in parallel, and their results are aggregated by a final "callback" task that performs the psychometric synthesis. This reduces the total wall-clock time required to generate a profile significantly.

## NLP Pipeline: Psychometric Synthesis and Behavioral Modeling

The core intelligence of the application resides in its ability to transform raw Markdown text into structured psychological and behavioral insights. This is achieved through a multi-stage NLP pipeline that combines traditional statistical methods with state-of-the-art generative models.

### User Profiling Methodology

The system defines a user profile as a structured representation of an individual's preferences, behaviors, and attributes. In this study, we focus on the construction of accurate profiles and the dynamic updating of these profiles as new data becomes available. Recent research suggests that models like Mistral-7B and Llama2-7B perform strongly in both constructing and updating these representations.

The primary framework for behavioral assessment in this application is the Big Five (OCEAN) model. This psychometrically validated framework provides a rigorous basis for probing and comparing personality-like behavior in text.

| **Big Five Trait** | **Description**                                  | **Manifest Linguistic Patterns**                             |
| ------------------ | ------------------------------------------------ | ------------------------------------------------------------ |
| Openness           | Inventive/curious vs. consistent/cautious.       | Use of intellectual, cultural, and abstract language; curiosity about diverse topics. |
| Conscientiousness  | Efficient/organized vs. easy-going/careless.     | Achievement-oriented vocabulary, minimal impulsivity, and structured communication. |
| Extraversion       | Outgoing/energetic vs. solitary/reserved.        | Frequent social terms, positive emotion words, and high interaction frequency. |
| Agreeableness      | Friendly/compassionate vs. challenging/detached. | Cooperative, warm, and empathetic language; high usage of inclusive "we" pronouns. |
| Neuroticism        | Sensitive/nervous vs. secure/confident.          | Emotional volatility markers, expression of anxiety or insecurity in text. |



To ensure accuracy and reduce hallucinations, the system implements the PostToPersonality (P2P) framework. P2P leverages Retrieval-Augmented Generation (RAG) with in-context learning to provide the LLM with the most relevant textual evidence from the user's history when predicting personality types. This approach has been shown to outperform traditional machine learning baselines by an average of 8.2% in accuracy and 20.17% in F1-score.

### Topic Modeling and Interest Clustering with QualIT

To identify a user's primary interests, the system employs an enhanced topic-modeling approach known as QualIT. This methodology leverages the deep understanding of LLMs to generate more nuanced and interpretable representations than traditional keyword-based methods.

1. **Key-phrase Extraction:** The LLM analyzes each post or comment to identify multiple key phrases that capture the salient themes. This avoids the limitation of characterizing a document by a single topic.
2. **Hallucination Check:** For each extracted phrase, the system calculates a coherence score to ensure alignment with the source text. Phrases that fall below a specific threshold are removed to maintain the integrity of the data.
3. **Hierarchical Clustering:** Extracted phrases are grouped into primary clusters representing overarching themes (e.g., "Gaming," "Software Development") and then secondary clusters for specific subtopics (e.g., "RPG mechanics," "PostgreSQL optimization").

This hierarchical view allows the application to present a thematic landscape to the user, navigating from broad interests down to detailed aspects of their online behavior.

### Abstractive and Extractive Summarization

The final stage of the profiling pipeline involves generating a human-readable summary of the user's persona. The system produces both abstractive and extractive profiles. The abstractive summary is a synthesized description of the user's worldview and communication style, while the extractive component selects the most representative "anchor posts" that illustrate these traits. This combination provides both the "what" (the synthesis) and the "why" (the evidence) to the end user.

## Data Persistence Strategy: Relational and Vector Semantics

Storing and retrieving user profiles requires a hybrid database strategy that supports both structured relational data and high-dimensional vector data for semantic similarity searches.

### PostgreSQL for Structured Metadata

PostgreSQL serves as the primary system of record, storing user accounts, interaction logs, and the synthesized profiles. The use of the `JSONB` data type allows the system to store dynamic attributes for each user without requiring frequent schema migrations as new profiling metrics are added.

| **Entity** | **Attribute**    | **Description**                                              |
| ---------- | ---------------- | ------------------------------------------------------------ |
| `User`     | `reddit_id`      | The t2_ fullname for account tracking.                       |
| `Profile`  | `ocean_scores`   | Normalized floating-point values for the Big Five traits.    |
| `Profile`  | `interest_cloud` | A weighted collection of key-phrases and topics from QualIT. |
| `Profile`  | `summary`        | The final abstractive description generated by the LLM.      |
| `Content`  | `body_vector`    | A 1536-dimension vector embedding of the post/comment.       |



### Semantic Search with pgvector

To facilitate Retrieval-Augmented Generation, the system utilizes the `pgvector` extension to store and search text embeddings. When the ingestion engine retrieves a user's history, each item is passed through an embedding model (such as OpenAI's `text-embedding-3-large`) to generate a vector representation.

During the profiling phase, the system can perform a similarity search to retrieve the most "representative" content for a specific trait or topic. For instance, to find evidence for "High Openness," the system can embed a conceptual query of openness and perform a top-k cosine similarity search across the user's content vectors in the database. This retrieval step is crucial for providing the LLM with high-quality context while staying within the model's token limits.

## Presentation Layer: Data Visualization and UX

The user interface, built with Next.js, focuses on transforming complex psychological data into intuitive, actionable visualizations. The design prioritizes simplicity and fidelity, moving beyond data tables to color-coded bars, charts, and maps that human brains can comprehend more easily.

### Visualization Components

The application implements several specialized components for behavioral visualization:

- **Psychometric Radar Chart:** A pentagonal graph representing the five factors of the Big Five model. This allows users to quickly assess their personality profile at a glance.
- **Interest Word Clouds:** Utilizing D3.js, the system generates word clouds where the size and color intensity of keywords represent their frequency and sentiment in the user's history.
- **Activity Heatmaps:** A calendar heatmap (inspired by GitHub's contribution graph) shows the frequency of the user's activity over time. Built using `react-calendar-heatmap` or `d3-calendar-heatmap`, this component represents numeric variables (post count) as colors in two dimensions.

In a heatmap, dark shades typically represent high popularity or frequency, while lighter shades indicate lesser traffic. The data for these heatmaps is structured as an array of objects, each containing a date and a count: `[{ date: '2025-01-01', count: 6 }]`.

### Async Streaming and Real-time Feedback

Given that LLM generation can take several seconds, the frontend utilizes Next.js's support for asynchronous streaming. Using Server-Sent Events (SSE) or WebSockets, the application can display the user's profile summary token-by-token as it is generated, significantly improving the perceived latency of the application. Additionally, the UI includes loading animations and progress indicators for the vector search and history ingestion phases to keep the user informed during long-running background tasks.

## Governance, Security, and Compliance

Operating a profiling application on social media data requires rigorous adherence to the source platform's terms of service and international data protection laws.

### Data Retention and the 48-Hour Rule

A critical requirement of the Reddit Data API Terms is the removal of user content that has been deleted from the platform. When a post or comment is deleted, the developer must delete all content related to that item (e.g., title, body, embedded URLs). If an account is deleted, all related user ID info (t2_*) and author-identifying information must be removed. To comply with this, the system is designed to routinely delete or refresh stored user data and content every 48 hours.

### Independent Controller Status and the DPA

Under the Developer Data Protection Addendum (DPA), the application owner and Reddit are designated as "independent controllers". This means the application is individually responsible for complying with applicable data protection laws, including providing notice to users and handling data subject access requests (DSARs). For transfers of Reddit GDPR Personal Data to countries outside the EEA, the system adheres to Standard Contractual Clauses (SCCs) as outlined in the DPA.

| **Policy Component** | **Requirement**                     | **Implementation Strategy**                                  |
| -------------------- | ----------------------------------- | ------------------------------------------------------------ |
| Attribution          | Username and link back to Reddit    | Mandatory citations for every extractive post shown in the UI. |
| AI Training Ban      | No model training on user content   | Use LLMs strictly for inference; ensure data is not used for fine-tuning without consent. |
| Data Security        | Protected Access Info (tokens/keys) | Secret management via environment variables and encrypted storage. |
| App Review           | Reddit may audit usage patterns     | Maintenance of detailed audit logs and usage metrics to evidence compliance. |



## Observability and Lifecycle Management

To ensure the reliability of the profiling engine, the system implements a comprehensive observability stack that covers both the application layer and the AI model layer.

### Tracing and Monitoring with Arize Phoenix

The application integrates with Arize Phoenix to provide OpenTelemetry-native observability for the LLM pipeline. This allows engineers to:

- **Find Failures Fast:** Tracing every interaction within the LLM application, including tool inputs and intermediate chain steps, to debug non-deterministic behavior.
- **Track Business Metrics:** Monitoring critical stats like cost per profile, latency of generation, and response quality via live dashboards.
- **Identify Patterns:** Using embedding clustering to automatically surface groups of similar user queries or common failure patterns in the profiling logic.

### Deployment and Scalability

The application is containerized using Docker and deployed using a platform-as-a-service (PaaS) approach to minimize infrastructure management overhead.

- **Frontend (Next.js):** Deployed on Vercel for zero-config deployments, global CDN integration, and optimized SSR.
- **Backend (FastAPI + Celery):** Deployed on Railway or Render, which provide managed PostgreSQL and support for Docker-based horizontal scaling.
- **Broker (Redis):** Deployed on Upstash or a similar serverless Redis provider to ensure low-latency task delivery and high availability.

Automatic horizontal scaling rules are implemented for the backend services, triggered by CPU utilization or the depth of the Celery task queue. This ensures the system can handle traffic spikes without manual intervention while maintaining the performance requirements of a data-intensive application.

## Alternatives Considered

During the design phase, several alternative architectural patterns were evaluated.

### Cloud-based vs. Local LLMs

While proprietary models like GPT-4 offer superior reasoning capabilities, they introduce significant per-token costs and potential privacy concerns when processing thousands of user posts. The system was designed to be framework-agnostic, supporting both cloud APIs and local open-source models like Llama-3-8B. The hybrid approach adopted uses local models for high-volume tasks like key-phrase extraction and sentiment analysis, while reserving cloud-based frontier models for final psychometric synthesis during the MVP phase.

### NoSQL vs. Relational Storage

The team considered using MongoDB for the flexible storage of user profiles. However, the maturity of PostgreSQL, combined with its advanced support for JSONB and the `pgvector` extension for semantic search, made it a superior choice for a system that requires both relational integrity (for account and billing data) and flexible document storage (for behavioral profiles).

## Execution Roadmap and Milestones

The development of the profiling engine is structured into measurable checkpoints to ensure steady progress and high-quality delivery.

| **Milestone**               | **Objective**                                                | **Estimated Completion** |
| --------------------------- | ------------------------------------------------------------ | ------------------------ |
| Phase 1: Ingestion MVP      | Basic OAuth integration and user history retrieval.          | Month 1                  |
| Phase 2: Analysis Pipeline  | Integration of Mistral-7B for Big Five and Topic extraction. | Month 2                  |
| Phase 3: RAG Implementation | Implementation of pgvector and semantic retrieval.           | Month 3                  |
| Phase 4: Data Viz Dashboard | Development of Heatmaps and Psychometric Radar charts.       | Month 4                  |
| Phase 5: Compliance Audit   | Implementation of 48-hour deletion and PII scrubbing.        | Month 5                  |
| Phase 6: Production Launch  | Scaling to 10k users/day and observability monitoring.       | Month 6                  |

By following this structured approach, the team can address the most significant technical risks—such as API rate limits and model accuracy—early in the project lifecycle, ensuring the successful delivery of a robust and ethically compliant social media intelligence platform.

## Implementation Plan (MVP-First, Hosted LLM)

### MVP Goal
Deliver a basic profile summary (text-only) first, powered by a hosted Gemini model for psychometric synthesis. Defer advanced visualizations and multi-trait dashboards until the core ingestion + summarization loop is stable.

### Step 1: Foundation and Core Services
- Stand up FastAPI service with an authenticated Reddit OAuth client.
- Implement token-bucket rate limiter using Reddit response headers.
- Implement user history pagination via `/user/{username}/overview` using `after`.
- Add Celery + Redis with retries/backoff for 429s.

### Step 2: Data Model and Storage
- Create PostgreSQL schema for `User`, `Content`, and `Profile`.
- Store raw post/comment content and minimal metadata for traceability.
- Add retention timestamps to support the 48-hour deletion rule.

### Step 3: Summarization Pipeline (Gemini Hosted LLM)
- Build embedding pipeline and minimal RAG retrieval (top-k representative posts).
- Call Gemini for a basic profile summary with evidence-backed context.
- Persist the summary to `Profile.summary` and reference source items for attribution.

### Step 4: API Surface and Status Tracking
- Implement `POST /profile/{username}` to enqueue profiling tasks.
- Implement `GET /profile/{task_id}` for task status and result retrieval.
- Return 202 Accepted for in-progress jobs.

### Step 5: Compliance and Observability (MVP)
- Implement a scheduled retention job to delete/refresh content within 48 hours.
- Log key audit events: request time, data sources, and summary generation.
- Add lightweight tracing around Gemini calls (latency and token usage).

### Deferred (Post-MVP)
- Radar chart, word cloud, and heatmap visualizations.
- Full Big Five scoring, topic clustering, and advanced RAG.
- Streaming UI and real-time progress dashboards.

### Dependencies and Configuration
- Gemini API key stored in environment variables.
- Reddit OAuth credentials stored in environment variables.
- Database migrations for schema setup and retention policies.