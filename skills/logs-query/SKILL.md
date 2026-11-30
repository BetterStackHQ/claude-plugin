---
name: logs-query
description: MUST load BEFORE writing any Better Stack logs or web-events SQL query. Contains required syntax for raw-event queries - without this, queries will fail. Compatible with Explore. Also load when the user asks how raw-event queries look.
---

# Logs Query Building Guide

## Where the query runs

These queries read raw events, so they run ad hoc through `query` and `render_chart`; dashboard charts only read the metrics collection (see `dashboard-builder` for log and span volumes there). Write them as this skill shows, with `{{source}}`, `{{time}}`, `{{start_time}}` and `{{end_time}}`, and pass `source_id`, `source_type` (`logs`, `spans` or `web_events`), `start_time` and `end_time` (`now-3h`, `now-1d`, or an ISO 8601 datetime) and no `table`; the tool builds the source's collections for `{{source}}` and resolves `{{time}}` to a bucket that suits the range. One change from the examples: filter time with `dt >= {{start_time}} AND dt < {{end_time}}`, not `{{time}} BETWEEN {{start_time}} AND {{end_time}}`, the dashboards' form, which drops the rows of the range's first partial bucket and which `query` cannot split.
First call `query_help` with the source ID for the syntax.
Add a `LIMIT`. A template that lists the newest rows (`ORDER BY dt DESC LIMIT n`, no aggregate, `GROUP BY`, `DISTINCT` or subquery), or one that only aggregates (`count()`, `countIf()`, `sum()`, `sumIf()`, `min()` or `max()` beside its `GROUP BY` columns, no `HAVING`, `DISTINCT` or subquery) over at most 300,000,000 rows, then needs one `query` call however wide its range: `query` reads the range in time windows itself, merges the rows and says how far it read. A query of any other shape whose range is too wide for one call, in `query` or `render_chart`, is refused without running, with the time windows that each fit, newest first: run it once per window, each as `start_time` and `end_time`, and merge the results: rows concatenate, `count()` and `sum()` add up, `min()` and `max()` combine, and an average needs `sum()` and `count()` per window. `quantile()` and `uniq()` don't merge, so narrow the range or the filters until one call holds them.

## Quick Reference

| Need             | Pattern                                                                  |
| ---------------- | ------------------------------------------------------------------------ |
| Source           | `FROM {{source}}`                                                        |
| Time filter      | `WHERE {{time}} BETWEEN {{start_time}} AND {{end_time}}`                 |
| Time bucket      | `{{time}} AS time`                                                       |
| Service filter   | `<service expression> = 'service-name'`                                  |
| Group by service | `<service expression> AS series`                                         |
| Extract field    | `JSONExtractCaseInsensitive(raw, 'field', 'Nullable(String)')`           |
| Nested field     | `JSONExtractCaseInsensitive(raw, 'parent', 'child', 'Nullable(String)')` |
| Keyword search   | `positionCaseInsensitive(field, 'keyword') > 0`                          |

## Critical Rules

### 1. Log Data is in `raw` Column (JSON)

```sql
-- Always use JSONExtractCaseInsensitive with Nullable types
JSONExtractCaseInsensitive(raw, 'level', 'Nullable(String)') AS log_level
JSONExtractCaseInsensitive(raw, 'metadata', 'user_id', 'Nullable(Int32)') AS user_id

-- Fields with dots in name: use single string (NOT separate args)
JSONExtractCaseInsensitive(raw, 'field.with.dots', 'Nullable(String)')
```

List of fields coming from `source_fields` (`application_fields` for an Errors application) lists fields as which are nested in `raw` - always access using `JSONExtractCaseInsensitive(raw, 'nginx', 'agent', 'Nullable(String)')`, not `SELECT nginx.agent FROM {{source}}`

### 2. Use Template Variables

- `{{source}}` - table name (never hardcode)
- `{{time}}` - time bucket column (NOT `dt`)
- `{{start_time}}`, `{{end_time}}` - time range bounds

### Service filtering and grouping

`source` returns the source's `service_fields`: the fields that name a service, in order. Each `name_key` is a path whose dots separate keys, and `\.` is a dot inside a key. Build the **service name expression** from them and use it in SELECT / WHERE / GROUP BY: one `JSONExtractCaseInsensitive(raw, ...)` per `name_key`, each path key a separate argument, inside `COALESCE(...)` in that order, such as `COALESCE(JSONExtractCaseInsensitive(raw, 'resource', 'service.name', 'Nullable(String)'), JSONExtractCaseInsensitive(raw, 'resource', 'k8s.container.name', 'Nullable(String)'))` for `resource.service\.name` and `resource.k8s\.container\.name`. Never guess service field paths.

### 3. Standard Aggregations Only

Use `COUNT`, `AVG`, `SUM` - NOT `avgMerge`, `countMerge` (those are for pre-aggregated metrics).

### 4. Use Descriptive Column Aliases

Column aliases become chart legend labels. Use descriptive names instead of generic `value`.

```sql
-- BAD: Legend shows "value"
SELECT {{time}} AS time, COUNT(*) AS value FROM ...

-- GOOD: Legend shows "Error count"
SELECT {{time}} AS time, COUNT(*) AS "Error count" FROM ...
```

### 5. Point Lookups: Add a `raw LIKE` Prefilter

When filtering on one specific ID (session ID, trace_id, request ID, user ID), add a substring prefilter before the extraction:

```sql
AND raw LIKE '%YOUR_SESSION_ID%'
AND JSONExtractCaseInsensitive(raw, 'session_id', 'Nullable(String)') = 'YOUR_SESSION_ID'
```

The cheap `LIKE` scan skips JSON-parsing rows that can't match; keep the equality as the authoritative filter. `LIKE` is case-sensitive — use the ID verbatim.

## Examples

**Time-series (single):**

```sql
SELECT {{time}} AS time, COUNT(*) AS "Log count"
FROM {{source}}
WHERE {{time}} BETWEEN {{start_time}} AND {{end_time}}
GROUP BY time
ORDER BY time
```

**Time-series (multi-series by service)** - `series` uses the service name expression from the `source` tool:

```sql
SELECT {{time}} AS time, JSONExtractCaseInsensitive(raw, 'service', 'Nullable(String)') AS series, COUNT(*) AS "Log count"
FROM {{source}}
WHERE {{time}} BETWEEN {{start_time}} AND {{end_time}}
GROUP BY time, series
ORDER BY time
```

**Time-series (multi-series by level):**

```sql
SELECT
  {{time}} AS time,
  JSONExtractCaseInsensitive(raw, 'level', 'Nullable(String)') AS series,
  COUNT(*) AS "Log count"
FROM {{source}}
WHERE {{time}} BETWEEN {{start_time}} AND {{end_time}}
GROUP BY time, series
ORDER BY time
```

**Error rate:**

```sql
SELECT
  {{time}} AS time,
  countIf(JSONExtractCaseInsensitive(raw, 'level', 'Nullable(String)') = 'ERROR') / COUNT(*) AS "Error rate"
FROM {{source}}
WHERE {{time}} BETWEEN {{start_time}} AND {{end_time}}
GROUP BY time
ORDER BY time
```

**Keyword search:**

```sql
SELECT {{time}} AS time, JSONExtractCaseInsensitive(raw, 'message', 'Nullable(String)') AS message
FROM {{source}}
WHERE {{time}} BETWEEN {{start_time}} AND {{end_time}}
  AND positionCaseInsensitive(JSONExtractCaseInsensitive(raw, 'message', 'Nullable(String)'), 'timeout') > 0
ORDER BY time DESC
LIMIT 100
```

**Map (geographic by IP) — for `map_chart`:** wrap the source's IP field (or any city/country/airport string) in `location()`, group by it, no `time` column — load the `map-hierarchy-charts` skill for the query shape and settings.

## Common Mistakes

| Mistake                         | Fix                                                        |
| ------------------------------- | ---------------------------------------------------------- |
| `{{_service}}`                  | Removed - use the expression from the `source` tool               |
| Guessed service field path      | Copy the service name expression from the `source` tool           |
| `WHERE dt BETWEEN`              | `WHERE dt >= {{start_time}} AND dt < {{end_time}}`         |
| `raw.level` or just `level`     | `JSONExtractCaseInsensitive(raw, 'level', ...)`            |
| `'String'` type                 | `'Nullable(String)'`                                       |
| `'parent.child'` for nested     | `'parent', 'child'` as separate arguments                  |
| `avgMerge(...)` on logs         | `AVG(...)` - logs are not pre-aggregated                   |
| `AS value` for chart queries    | Use descriptive alias: `AS "Log count"`                    |
| ID equality without a prefilter | Add `raw LIKE '%<id>%'` before the extraction (see rule 5) |

## Web Events (browser/RUM)

Web events are browser events from the Better Stack JS tag on Errors sources (Applications): page views/navigation, web vitals, and user/session context. They are stored and queried exactly like logs — raw JSON rows in the `raw` column with the same template variables.

- Use `source_type: web_events` in `query` (and `source_fields` (`application_fields` for an Errors application) to discover fields — don't guess field paths).
- Event payload is nested JSON, e.g. the page URL sits at `payload.meta.url` (path at `payload.meta.path`): `JSONExtractCaseInsensitive(raw, 'payload', 'meta', 'path', 'Nullable(String)')`.

## Data volume check

To check the volume of rows by type (`log`, `span`, `web_event`, `exception`) without any `WHERE` filtering, always use a metrics query instead of scanning raw events — load the `metrics-query` skill and use its per-row-type counts (`sum(logs_count)`, `sum(spans_count)`, `sum(web_events_count)`, `sum(exceptions_count)`).
