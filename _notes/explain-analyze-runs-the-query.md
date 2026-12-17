---
title: "EXPLAIN ANALYZE runs the query"
date: 2026-12-17 15:05:00 +0800
description: "Plain EXPLAIN only plans a query. EXPLAIN ANALYZE actually executes it, including deletes."
---

In PostgreSQL, `EXPLAIN` shows the plan. `EXPLAIN ANALYZE` shows the plan *and runs the statement* to measure it.

For a `SELECT`, that's just slow. For this, it's a real delete:

```sql
EXPLAIN ANALYZE DELETE FROM orders WHERE created_at < '2024-01-01';
```

The rows are gone, and you got a very nice timing report about it.

If you need to analyze a write, wrap it so it can't stick:

```sql
BEGIN;
EXPLAIN ANALYZE DELETE FROM orders WHERE created_at < '2024-01-01';
ROLLBACK;
```

Anything that's only meant to look, a person or an agent, should use plain `EXPLAIN`.
