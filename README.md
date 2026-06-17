# Enterprise EDA Data Platform: Physical Verification ETL

An end-to-end, containerized data pipeline engineered to ingest, parse, and analyze massive Physical Verification (DRC/LVS) extraction logs from IC layout simulations.

Designed specifically for on-premise, bare-metal deployment, this architecture prioritizes **strict memory safety**, **high-throughput micro-batching**, and **out-of-the-box system observability**.

---

## 🏗️ System Architecture & Topology

The platform is decoupled into four isolated, containerized microservices running on a unified, high-performance Docker bridge network:

1. **Extraction API (FastAPI/Python 3.11):** The stateless, background ETL worker.
2. **Document Store (MongoDB):** The polymorphic data persistence layer.
3. **Metrics Scraper (Prometheus):** Pull-based time-series telemetry.
4. **Observability UI (Grafana):** Programmatically provisioned visualization control room.

---

## 🧠 Core Engineering Decisions

### 1. $O(1)$ Memory Streaming (Python Generators)

* **The Problem:** Calibre DRC/LVS run logs routinely exceed $50\text{ GB}$. Standard `file.read()` or `readlines()` operations cause linear memory scaling ($O(N)$), triggering OS-level Out-Of-Memory (OOM) crashes on shared, high-utilization bare-metal servers.
* **The Solution:** Implemented a **Stateful Streaming Parser** using Python generators (`yield`). The pipeline streams logs line-by-line using non-exclusive Regex patterns. The system memory footprint remains mathematically constant ($<15\text{ MB}$) regardless of log file size, completely eliminating server starvation risks.

### 2. Polymorphic Data Modeling (MongoDB)

* **The Problem:** Physical verification violations are highly irregular. Some records contain routing layers and exact $X$/$Y$ coordinates; others only contain rule names and density percentages. Rigid SQL schemas require endless, blocking `ALTER TABLE` migrations to handle this layout variance.
* **The Solution:** Utilized MongoDB's document model to natively ingest unstructured, polymorphic layout records. Network and disk I/O are optimized via **Micro-Batching** (buffering $2,000$ records in memory before executing a single `insert_many()`), drastically reducing connection overhead.

### 3. Read Optimization via ESR Indexing

To support downstream layout designers querying the database via analytical dashboards, the MongoDB instance is pre-tuned using the **Equality, Sort, Range (ESR)** rule. Compound indexes are deployed to transform heavy `COLLSCAN` operations into microsecond `IXSCAN` lookups.

```javascript
// Example ESR Index deployed on the collection:
db.verification_logs.createIndex({ "rule": 1, "coords.x": 1, "layer": 1 })
