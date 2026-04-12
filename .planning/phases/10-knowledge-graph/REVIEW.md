---
phase: 10-knowledge-graph
reviewed: 2026-04-12T00:00:00Z
depth: standard
files_reviewed: 11
files_reviewed_list:
  - services/knowledge-graph/src/services/graph_query_service.py
  - services/knowledge-graph/src/services/sync_service.py
  - services/knowledge-graph/src/services/event_collector.py
  - services/knowledge-graph/src/services/macro_collector.py
  - services/knowledge-graph/src/routes/graph_routes.py
  - services/knowledge-graph/src/repositories/neo4j_repository.py
  - services/knowledge-graph/src/config.py
  - services/worker/src/celery_app.py
  - services/worker/src/config.py
  - services/worker/src/tasks.py
  - services/worker/src/__init__.py
findings:
  critical: 3
  high: 4
  medium: 5
  low: 3
  total: 15
status: partially_fixed
---

# Phase 10: Code Review Report — Knowledge Graph & Worker Services

**Reviewed:** 2026-04-12
**Depth:** standard
**Status:** Partially fixed — Decision/MarketRegime nodes removed from knowledge graph

## Fixed Issues

### RESOLVED: Decision and MarketRegime nodes removed from knowledge graph

**Rationale:** Decision logging is handled by the separate `decision-logger` service. The knowledge graph should only maintain stock-related knowledge (Stock, Industry, Concept, Index, Event, Macro), not Agent decision records.

**Changes made:**
- Removed `Decision` and `MarketRegime` node definitions from `graph_nodes.py`
- Removed `TRIGGERED` and `OCCURRED_IN` relationship types from the knowledge graph
- Removed `DECISION` and `MARKET_REGIME` from `ALLOWED_LABELS` and `ALLOWED_REL_TYPES` in `graph_query_service.py`
- Removed `triggered_decision` relationship from `Event` and `Macro` nodes
- Removed `DecisionInfo` type and decision display from frontend `NodeDetailPanel.tsx`
- Removed `DECISION` and `MARKET_REGIME` from frontend `NODE_TYPE_CONFIG` and `NODE_TYPE_LABELS`
- Removed `TRIGGERED` and `OCCURRED_IN` from frontend `REL_TYPE_CONFIG`

**Files modified:**
- `services/knowledge-graph/src/models/graph_nodes.py`
- `services/knowledge-graph/src/services/graph_query_service.py`
- `frontend/web/src/components/knowledge-graph/types.ts`
- `frontend/web/src/components/knowledge-graph/NodeDetailPanel.tsx`

## Remaining Issues (from original review)

The following issues from the original review remain unresolved and should be addressed in a future phase:

### Critical Issues
- **CR-01**: Cypher Injection via Unsanitized Label
- **CR-02**: Hardcoded Database Credentials
- **CR-03**: Cypher Injection in Event List Query

### High Issues
- **HI-01**: Missing Connection Lifecycle Management
- **HI-02**: No Error Handling for Failed Neo4j Connection
- **HI-03**: Unhandled Celery Task Retry Exhaustion
- **HI-04**: Missing Input Validation on Query Parameters

### Medium Issues
- **MD-01**: Bare `except Exception` Blocks
- **MD-02**: SQL Alchemy Engine Not Disposed
- **MD-03**: Missing Type Annotations
- **MD-04**: Race Condition in Singleton Pattern
- **MD-05**: CORS Allows All Origins

### Low Issues
- **LO-01**: Unused Import in `tasks.py`
- **LO-02**: Inconsistent Date Format Usage
- **LO-03**: Magic Numbers in Task Configuration
**Files Reviewed:** 11
**Status:** issues_found

## Summary

Reviewed the knowledge-graph service (Cypher queries, Neo4j integration, data sync) and worker service (Celery tasks, configuration). Found critical Cypher injection vulnerabilities in graph query construction, hardcoded credentials in configuration files, missing connection lifecycle management, and several error handling gaps.

---

## Critical Issues

### CR-01: Cypher Injection via Unsanitized Label in `graph_query_service.py`

**File:** `services/knowledge-graph/src/services/graph_query_service.py:24-27`
**Issue:** The `get_node_by_id` method directly interpolates the `label` parameter into the Cypher query string using an f-string:

```python
query = f"""
MATCH (n:{label} {{{id_prop}: $id_value}})
RETURN n
"""
```

The `label` comes from user input (via `graph_routes.py:41`) with no validation. An attacker can inject arbitrary Cypher by passing a malicious label like `STOCK) DELETE MATCH (n` to destructive queries.

The same pattern appears in:
- `list_nodes` (line 65): `MATCH (n:{label})`
- `get_neighbors` (line 93): `MATCH (start:{label} ...`
- `get_relationships` (line 229): `MATCH (from:{label} ...`
- `find_shortest_path` (line 267): `MATCH (from:{label} ...`
- `find_all_paths` (line 309): `MATCH (from:{label} ...`
- `get_graph_stats` start node query (line 183)

**Fix:** Validate labels against an allowlist before interpolation:

```python
ALLOWED_LABELS = {"STOCK", "INDUSTRY", "CONCEPT", "INDEX", "EVENT", "MACRO", "DECISION", "MARKET_REGIME"}

def _validate_label(self, label: str) -> str:
    if label.upper() not in ALLOWED_LABELS:
        raise ValueError(f"Invalid label: {label}")
    return label.upper()
```

Then use `self._validate_label(label)` before inserting into queries.

### CR-02: Hardcoded Database Credentials in Configuration Files

**File:** `services/knowledge-graph/src/config.py:18,22-23`
**Issue:** Default credentials are hardcoded:

```python
DATABASE_URL: str = "mysql+aiomysql://quant:quant_password@mysql:3306/quant_platform"
NEO4J_USER: str = "neo4j"
NEO4J_PASSWORD: str = "neo4j_password"
```

**File:** `services/worker/src/config.py:5-7`
**Issue:** Same hardcoded credentials:

```python
CELERY_BROKER_URL: str = "redis://redis:6379/0"
CELERY_RESULT_BACKEND: str = "redis://redis:6379/0"
DATABASE_URL: str = "mysql+aiomysql://quant:quant_password@mysql:3306/quant_platform"
```

These defaults may be used in production if environment variables are not set, exposing the system to unauthorized access.

**Fix:** Remove hardcoded credentials and require them from environment variables. Use `SettingsConfigDict` with `env_file` loading but no default values for sensitive fields:

```python
class Settings(BaseSettings):
    NEO4J_PASSWORD: str  # No default — must be provided
    DATABASE_URL: str    # No default — must be provided

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")
```

### CR-03: Cypher Injection in Event List Query via String Formatting

**File:** `services/knowledge-graph/src/routes/graph_routes.py:231-254`
**Issue:** The `list_events` endpoint builds a Cypher query using f-string interpolation for the WHERE clause structure:

```python
type_filter = f"WHERE e.type = $type"
date_filter = f"{prefix} e.publish_time >= $start_date"
cypher = f"""
MATCH (e:EVENT)
{type_filter}
{date_filter}
RETURN e
...
"""
```

While the parameter values are properly passed as parameters, the query structure itself is built from user-controlled conditions. More critically, the `event_type`, `start_date`, and `end_date` query parameters flow into the Cypher string construction. Although parameterized values are used, the dynamic query building pattern is fragile and could be exploited if additional filters are added without proper parameterization.

**File:** `services/knowledge-graph/src/routes/graph_routes.py:273-296`
**Issue:** Same pattern in `list_macro` endpoint.

**Fix:** While the current implementation uses parameterized queries for values, refactor to use a query builder pattern or pre-defined query templates to eliminate dynamic Cypher construction:

```python
def build_event_query(event_type, start_date, end_date, limit):
    base_query = "MATCH (e:EVENT) WHERE 1=1"
    params = {"limit": limit}
    if event_type:
        base_query += " AND e.type = $type"
        params["type"] = event_type
    # ... etc
```

---

## High Issues

### HI-01: Missing Connection Lifecycle Management in Neo4j Repository

**File:** `services/knowledge-graph/src/repositories/neo4j_repository.py:14-24`
**Issue:** The `Neo4jConnection` class uses a singleton pattern but has no explicit connection initialization. The `connect()` method must be called manually before any query, but there is no enforcement. If `connect()` is never called, all `execute_query` and `execute_write` calls will raise `RuntimeError("Neo4j 未连接")`.

The singleton also means the connection is shared across all requests without proper lifecycle hooks (no `__enter__`/`__exit__`, no context manager support).

**Fix:** Implement lazy connection on first use, or require explicit initialization in the application startup:

```python
def execute_query(self, query, parameters=None, database=None):
    if not self.connect():  # Auto-connect if not connected
        raise RuntimeError("Failed to connect to Neo4j")
    # ... rest of method
```

### HI-02: No Error Handling for Failed Neo4j Connection

**File:** `services/knowledge-graph/src/repositories/neo4j_repository.py:25-45`
**Issue:** The `connect()` method returns `False` on failure but callers (`execute_query`, `execute_write`) do not check the return value — they only check `if not self._driver`. If `connect()` fails, `_driver` remains `None` and a generic `RuntimeError` is raised with no information about why the connection failed (network issue? auth failure?).

**Fix:** Store the last connection error and include it in the RuntimeError:

```python
def __init__(self):
    self._last_error: Optional[Exception] = None

def connect(self) -> bool:
    try:
        # ...
    except ServiceUnavailable as e:
        self._last_error = e
        logger.error(f"无法连接到 Neo4j: {e}")
        return False

def execute_query(self, ...):
    if not self._driver:
        raise RuntimeError(f"Neo4j 未连接: {self._last_error}")
```

### HI-03: Unhandled Celery Task Retry Exhaustion

**File:** `services/worker/src/tasks.py:10,25,70,126,174`
**Issue:** Tasks use `@app.task(bind=True, max_retries=3)` and call `self.retry(exc=exc, countdown=120)` on failure. However, when retries are exhausted after 3 attempts, Celery will mark the task as failed but no dead-letter handling or alerting occurs. The failed data (events, macro data) is silently lost.

**Fix:** Add a `max_retries=None` with exponential backoff, or implement a dead-letter queue pattern:

```python
@app.task(bind=True, max_retries=3)
def collect_events(self, ...):
    try:
        # ...
    except Exception as exc:
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=120)
        else:
            logger.critical(f"事件采集最终失败 after {self.request.retries} retries: {exc}")
            # Store failed payload for manual review
            store_failed_task(self.name, symbols, str(exc))
            raise
```

### HI-04: Missing Input Validation on Query Parameters in Routes

**File:** `services/knowledge-graph/src/routes/graph_routes.py:40-46`
**Issue:** The `get_node` endpoint accepts `label` and `id_value` directly from the URL path with no validation:

```python
@router.get("/nodes/{label}/{id_value}")
async def get_node(label: str, id_value: str):
```

Combined with CR-01 (Cypher injection), there is also no validation on `id_value` format. While it is parameterized, extremely long values could cause performance issues.

**File:** `services/knowledge-graph/src/routes/graph_routes.py:69-85`
**Issue:** The `get_neighbors` endpoint accepts `hops` (validated 1-5), but `rel_types` and `node_types` are passed as comma-separated strings that get split and passed directly into Cypher queries in `graph_query_service.py:89-90`:

```python
rel_types_str = "|".join(rel_types)
rel_filter = f":{rel_types_str}"
```

This allows injection of arbitrary relationship type patterns.

**Fix:** Validate and sanitize all query parameters. For `rel_types` and `node_types`, validate against known relationship/node type allowlists.

---

## Medium Issues

### MD-01: Bare `except Exception` Blocks Swallow Errors

**File:** `services/knowledge-graph/src/services/event_collector.py:48-49,77-78,111-112,138-139`
**Issue:** All data collection methods catch `Exception` broadly and only log a warning, then return an empty list:

```python
except Exception as e:
    logger.warning(f"采集财报数据失败: {e}")
return events  # Returns []
```

This silently swallows all errors including programming bugs, making debugging difficult.

**File:** `services/knowledge-graph/src/services/macro_collector.py:61-62,91-92,135-136,165-166,195-196`
**Issue:** Same pattern throughout.

**Fix:** Catch specific exceptions (network errors, parsing errors) and re-raise unexpected ones:

```python
except (httpx.RequestError, pd.errors.EmptyDataError) as e:
    logger.warning(f"采集数据失败 (expected): {e}")
except Exception as e:
    logger.error(f"采集数据失败 (unexpected): {type(e).__name__} {e}")
    raise
```

### MD-02: SQL Alchemy Engine Not Disposed

**File:** `services/knowledge-graph/src/services/sync_service.py:23-25`
**Issue:** The `MySQLSyncService` creates a SQLAlchemy engine in `__init__` but never disposes it:

```python
self.mysql_engine = create_engine(...)
self.SessionLocal = sessionmaker(bind=self.mysql_engine)
```

If the service is instantiated multiple times (e.g., during testing or hot reload), connection pools will leak.

**Fix:** Implement a `close()` method and call it on shutdown:

```python
def close(self):
    if self.mysql_engine:
        self.mysql_engine.dispose()
```

### MD-03: Missing Type Annotations in Critical Functions

**File:** `services/knowledge-graph/src/services/graph_query_service.py:381-393`
**Issue:** The `_get_id_property` method returns a string but the mapping dictionary values are not type-checked. More importantly, the method is used to build Cypher queries and an unknown label returns `"id"` as default, which may not match the actual property name for custom node types.

**File:** `services/knowledge-graph/src/repositories/neo4j_repository.py:100-108`
**Issue:** The `_run_transaction` static method has no type annotations for `tx: Transaction` return type (it returns `Any`).

**Fix:** Add proper type annotations and consider using an Enum for label types.

### MD-04: Race Condition in Singleton Pattern

**File:** `services/knowledge-graph/src/repositories/neo4j_repository.py:20-23`
**Issue:** The `__new__` method implements a singleton without thread safety:

```python
def __new__(cls):
    if cls._instance is None:
        cls._instance = super().__new__(cls)
    return cls._instance
```

In a multi-threaded environment (e.g., async FastAPI with thread pool), multiple threads could create multiple instances simultaneously.

**Fix:** Use a thread-safe singleton pattern:

```python
import threading

class Neo4jConnection:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
```

### MD-05: CORS Allows All Origins

**File:** `services/knowledge-graph/src/config.py:42`
**Issue:** `CORS_ORIGINS: list = ["*"]` allows any origin to make requests to the API. For a service handling financial data, this is a security risk.

**Fix:** Restrict to known frontend origins:

```python
CORS_ORIGINS: list = ["http://localhost:3000", "https://quant-platform.example.com"]
```

---

## Low Issues

### LO-01: Unused Import in `tasks.py`

**File:** `services/worker/src/tasks.py:1`
**Issue:** `from datetime import datetime, timedelta, date` imports `date` but it is never used in the file.

**Fix:** Remove unused import.

### LO-02: Inconsistent Date Format Usage

**File:** `services/knowledge-graph/src/services/sync_service.py:54,57,107`
**Issue:** Uses `datetime.utcnow().isoformat()` which is deprecated in Python 3.12+. Should use `datetime.now(timezone.utc).isoformat()` instead.

**File:** `services/worker/src/tasks.py:92,148`
**Issue:** Same deprecation pattern.

**Fix:** Replace all `datetime.utcnow()` with `datetime.now(timezone.utc)`.

### LO-03: Magic Numbers in Task Configuration

**File:** `services/worker/src/celery_app.py:18,26,30,36,41,46`
**Issue:** Hard-coded values like `task_time_limit=600`, `countdown=120`, `countdown=300`, crontab schedules are scattered without explanation.

**Fix:** Extract to named constants:

```python
TASK_TIME_LIMIT_SECONDS = 600  # 10 minutes
EVENT_COLLECTION_RETRY_DELAY = 120  # 2 minutes
FULL_SYNC_RETRY_DELAY = 300  # 5 minutes
```

---

_Reviewed: 2026-04-12_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
