---
name: datadog-import
description: Import Datadog dashboards from exported JSON files. Translates Datadog metric queries to ClickHouse. Load when user asks to import, convert, or recreate a Datadog dashboard in Better Stack.
allowed-tools: Bash(node .claude/skills/datadog-import/scripts/*)
---

# Datadog Dashboard Import

## Quick Start

The extract script is `scripts/extract-layout.mjs` in this skill's directory, run with Node.js 18 or newer, from the person's project so `--file` stays relative to it. Read over MCP, the skill's files are resources: save `scripts/extract-layout.mjs` to a file first and run that.

```bash
node <this skill's directory>/scripts/extract-layout.mjs --file <path-to-json>
```

## Tool Setup

Most Better Stack MCP tools are **deferred** — they won't appear in your tool list until loaded via ToolSearch. Before starting, load the dashboard tools and the `metrics` and `metric` tools, e.g.:

```
ToolSearch("select:import_dashboard,dashboard")
```

(`query`, `source_fields`, `source`, and `sources` are always loaded.)

**Related skills (load before creating charts):**

- `dashboard-builder` — naming, series/labels, chart conventions, stacking, pitfalls
- `dashboard-layout` — layout rules, row templates, planning process
- `metrics-query` — query syntax, merge functions
- `chart-generation` — chart types, units, axis settings

## Workflow

1. **Extract:** run the extract script as Quick Start shows, with `--file <path-to-json>`
2. **Check metrics:** `metrics(source_id, name_filter: "<prefix>*")` to find the available metrics, then `metric` for each one's tags
3. **Build the dashboard as one document, nothing created yet.** Steps 4 to 9 fill in a dashboard document (format under Import in one call below), which step 9 imports with one `import_dashboard` call.
4. **Translate template variables** — For each `template_variables` entry in the export, add a Better Stack variable to the document's `preset.preset_variables` AND reference it in the queries that used `$name` via an optional `[[ ]]` clause. Never silently omit them. See Template Variable Translation in `references/translation.md`.
5. **DISCOVER TAG NAMES FROM REAL DATA** — Before writing any queries, discover actual tag/label names by querying the source:
   - Run: `SELECT DISTINCT tags FROM {{source}} WHERE name = 'your.first.metric' LIMIT 5` — this returns the Map keys as they actually exist in the data
   - Read the keys from the result — use those exact strings in `label()` calls. Do NOT guess or convert from Datadog naming conventions. The real data is the only source of truth.
   - Tag names are typically snake_case (e.g. `db_instance_identifier`) but always verify — never assume
   - Write down the discovered tag names and use them consistently for ALL queries on this source
6. **Build queries** — Load `metrics-query` skill, then translate Datadog → ClickHouse using the rules in `references/translation.md`. For EACH query, check:
   - Match the Datadog aggregation prefix (`avg:`/`sum:`/`max:`/`min:`) to the correct merge function — do NOT default everything to `avgMerge`
   - Check for `.as_count()` — needs `avg * count` on Prometheus
   - Check for hidden tag dimensions on `sum:`/`max:`/`min:` prefixes
7. **VALIDATE EVERY QUERY** — Run each query via `query` BEFORE creating the chart:
   - Keep `{{source}}`, `{{time}}`, `{{start_time}}` and `{{end_time}}`, and pass `source_id`, `source_type`, `start_time` and `end_time`: `query` fills them in
   - Verify data exists (not all NULL) and labels resolve to real names (not "null")
   - For GROUP BY queries: confirm the series column shows actual values (instance names, cluster names) — if it shows "null", the label name is wrong
   - For `sum:`/`max:`/`min:` queries: compare value against Datadog — if significantly lower, check for missing tag dimensions
   - If a query fails or returns nulls, fix it before proceeding — do NOT create charts with broken queries
8. **Plan layout** — For each section, plan the full row layout BEFORE writing the charts into the document (see Layout Planning Process in the `dashboard-layout` skill). Log the plan visibly.
9. **Import in one call** — Load `chart-generation` skill for each chart's `chart_type` and `settings`, and `dashboard-layout` for the coordinate math (sections take 1 row, charts `h: 6`, rows of width 12). Then call `import_dashboard` once with the document as `data`. A refusal names the record that failed (such as `charts[3].chart_queries[0]`) and creates nothing: fix it and import again. Then call `dashboard` with the returned `id` and check that the chart and section counts match your plan and that the `source` variable still names the source: a source id the team can't reach is dropped, not refused.
10. **Cross-check values** — Compare a few key metrics against Datadog to verify correctness

### Import in one call

The document is what `export_dashboard` returns as `data`. Fields you don't need can be left out:

```json
{
  "name": "Kubernetes nodes",
  "preset": { "preset_variables": [
    { "name": "source", "variable_type": "source", "values": ["<source_id>"] },
    { "name": "host", "variable_type": "select_with_sql", "sql_definition": "label('host')", "allow_multiple_values": true }
  ] },
  "sections": [ { "name": "CPU", "y": 0 } ],
  "charts": [ {
    "chart_type": "line_chart", "name": "CPU usage", "x": 0, "y": 1, "w": 4, "h": 6,
    "settings": { "unit": "percent", "series_column": "series", "value_columns": ["value"] },
    "chart_queries": [ { "query_type": "sql_expression", "source_variable": "source", "sql_query": "SELECT {{time}} AS time, ... FROM {{source}} WHERE ..." } ]
  } ]
}
```

`source_variable` names the variable whose source the query reads. Use the same SQL you validated with `query`.

### Context management

Each dashboard is a self-contained unit. If importing multiple dashboards:

- Complete one dashboard fully before starting the next
- If context runs low mid-dashboard, finish the current dashboard first — don't start new ones

### No-data mode (blind import)

**Use ONLY when explicitly requested** (e.g., "import without data", "no metrics available", "blind import"). Never default to this mode — always try the normal workflow first.

When the service has no metric data in Better Stack (e.g., infrastructure was torn down, not yet deployed, or a service like MSK that never emitted metrics), you cannot validate queries. Instead:

1. **Extract layout** as normal with the extract script
2. **Skip the `metrics` tool**: you can't discover metrics or tags from live data
3. **Derive metric names from the Datadog query** — dots are preserved, add suffix for the variant:
   - Keep dots as-is: `aws.kafka.messages_in_per_sec` stays `aws.kafka.messages_in_per_sec`
   - Add suffix for non-average variants: `_sum`, `_max`, `_min`, `_count`
   - The base name (no suffix) stores the average — use it for `avg:` prefix queries
   - For `sum:` prefix on CloudWatch: use `<metric>_sum` with `maxMerge(value_max)`
   - Example: `sum:aws.lambda.invocations{*}` → metric name `aws.lambda.invocations_sum`
4. **Derive tag names from the Datadog `by {tag}` clause** — convert to snake_case:
   - `by {cluster_name}` → `label('cluster_name')`
   - `by {ConsumerGroup}` → `label('consumer_group')`
   - When the Datadog query uses `$scope` or `$var` filters with a tag, that tag exists
5. **Build queries using known patterns** — follow ALL translation rules from this skill (aggregation prefix mapping, hidden tag dimensions, `{{time}}` macro rules, etc.)
6. **Self-review every query before creating the chart:**
   - Re-read the SQL character by character
   - Check: Does `{{time}}` only appear where `dt` is in scope? (pitfall #1)
   - Check: Does `value_columns` match the SQL alias exactly?
   - Check: Is the merge function correct for the prefix? (`avg:` → `avgMerge`, `max:` → `maxMerge`, etc.)
   - Check: Are tag names snake_case in `label()` calls?
   - Check: Is `series_column` set when there's a GROUP BY on a tag?
   - Check: For `unit: "percent"`, are values 0–1? (query raw values first — some AWS metrics are 0–1, others are 0–100)
7. **Import the dashboard in one call** as the Workflow's step 9 says: follow all layout rules, `h: 6`, section naming
8. **Skip cross-checking** — there's no data to compare against

**Key principle:** In no-data mode, the queries may not return results, but they must be **structurally correct** so they work once data starts flowing. A broken query (wrong column name, bad syntax, missing GROUP BY) is worse than no chart at all.

---

## Interpreting Extract Script Output

The extract script shows: `chart_type (DD: datadog_type) [response_format]`

**Decision tree for each chart:**

1. **Check `[response_format]`** — most important indicator:
   - `[scalar]` → Single value. NO `{{time}}`, NO `GROUP BY time`
   - `[timeseries]` → Time-series. MUST have `{{time}} AS time` and `GROUP BY time`

2. **Check `(DD: datadog_type)`** — determines chart type:
   - `(DD: timeseries:bars)` → `bar_chart` WITH time dimension (stacked bars over time)
   - `(DD: timeseries:area)` → `line_chart` with `stacking: "stack"`
   - `(DD: timeseries)` → `line_chart` (default)
   - `(DD: toplist)` → `bar_chart` WITHOUT time, add `ORDER BY value DESC LIMIT N`
   - `(DD: query_value)` → `number_chart`, single scalar value

3. **Check for `by {tags}`** in the query:
   - Present → Add `label('snake_case_tag') AS series` and include `series` in GROUP BY
   - Absent with `sum:`/`max:`/`min:` prefix → CHECK `metric` for ALL tags, GROUP BY all, aggregate in outer query

4. **Check aggregation prefix** (`sum:`, `avg:`, `max:`):
   - `sum:`/`max:`/`min:` without `by` → **Must** aggregate across tag dimensions (see Space Aggregation and Hidden Tag Dimensions in `references/translation.md`)
   - `avg:` → Plain `avgMerge()`, do NOT sum across tags

**Example interpretations:**

```
bar_chart (DD: timeseries:bars) [timeseries]
  query1: `sum:aws.s3.get_requests{...} by {bucketname} .as_count()`
```

→ Time-series bar chart, grouped by bucket, needs `{{time}}` + `GROUP BY time, series`

```
number_chart (DD: query_value) [scalar]
  query1: `sum:aws.s3.bucket_size_bytes{...}` [aggregator: max]
```

→ Single value, no time. Check tags with `metric`, GROUP BY all tags, SUM in outer query

```
bar_chart (DD: toplist) [scalar]
  query1: `max:aws.s3.latency{...} by {bucket}` [aggregator: avg]
  sort: desc, limit: 10
```

→ Static ranking, no time dimension, group by bucket, ORDER BY DESC LIMIT 10

---

## Quick Reference

```
[scalar]                     → NO {{time}}, single value
[timeseries]                 → MUST have {{time}} AS time, GROUP BY time
(DD: timeseries:bars)        → bar_chart WITH time dimension
(DD: toplist)                → bar_chart WITHOUT time dimension
avg:metric{filters}          → avgMerge(value_avg) — do NOT sum across tags
sum:metric{filters}          → Check tags! GROUP BY all tags + SUM wrapper. CloudWatch _sum metrics: maxMerge(value_max). Others: avgMerge(value_avg)
max:metric{filters}          → maxMerge(value_max) — same hidden-tag issue as sum: on toplists/numbers
min:metric{filters}          → minMerge(value_min) — same hidden-tag issue
by {tag}                     → label('snake_case_tag') AS series + GROUP BY series
{$var}                       → create a dashboard variable + reference with [[ ]] (see Template Variable Translation in `references/translation.md`)
.as_count()                  → sumMerge(value_sum) if column exists; avgMerge(value_avg) * countMerge(events_count) on Prometheus (see `sum:` Prefix in `references/translation.md`)
.as_rate()                   → avgMerge(rate_avg)
.rollup(avg, N)              → ignore, {{time}} handles this
.fill(zero)                  → use treat_missing_values: "zero" chart setting
stacked line chart           → ALWAYS use treat_missing_values: "previous" (connected causes sawtooth)
formula: 100 * (q1 / q2)    → CTE + sumIf pattern (see metrics-query skill)
```

---

## Datadog → ClickHouse Translation

Read `references/translation.md` in this skill's folder before you write the first query: metric names, aggregation prefixes and merge functions, hidden tag dimensions, tags, filters, group-bys, template variables, scalar aggregators, modifiers, formulas, and what has no translation. The Workflow and the Common Pitfalls name its sections.

## Widget Type Mapping

| Datadog widget       | Extract output                     | Better Stack chart  | Notes                               |
| -------------------- | ---------------------------------- | ------------------- | ----------------------------------- |
| `timeseries`         | `line_chart (DD: timeseries)`      | `line_chart`        | Time-series with `{{time}}`         |
| `timeseries` (bars)  | `bar_chart (DD: timeseries:bars)`  | `bar_chart`         | Time-series bars — needs `{{time}}` |
| `timeseries` (area)  | `line_chart (DD: timeseries:area)` | `line_chart`        | `stacking: "stack"`                 |
| `query_value`        | `number_chart (DD: query_value)`   | `number_chart`      | Single value, no time               |
| `toplist`            | `bar_chart (DD: toplist)`          | `bar_chart`         | Static ranking, no time             |
| `query_table`        | `table_chart`                      | `table_chart`       |                                     |
| `treemap`/`sunburst` | `pie_chart`                        | `pie_chart`         |                                     |
| `heatmap`            | `heatmap_chart`                    | `heatmap_chart`     |                                     |
| `change`             | `number_chart`                     | `number_chart`      | Current value only                  |
| `note`               | —                                  | `static_text_chart` | Informational                       |

**Skip:** ``image``, `check_status`, `manage_status`, `list_stream`, `hostmap`, `embedded_app`, `event_timeline`, `event_stream`, `free_text`

**Skip non-metrics data sources:** `logs`, `events`, `network`, `database_recommendations_stream`

### Bar chart configuration

Datadog **toplist / `[scalar]`** → category bar chart (no `{{time}}`); **timeseries:bars / `[timeseries]`** → time-series bar chart. Configure per the `chart-generation` skill's Bar Chart Configuration (category bars need `x_axis_type: "category"` + `time_column: "series"`).

---

## Unit Mapping (Datadog → Better Stack)

The extract script auto-maps common units. Notable Datadog-specific mappings:

| Datadog               | Better Stack | Notes |
| --------------------- | ------------ | ----- |
| `byte`                | `B_si`       |       |
| `kibibyte`/`mebibyte` | `B_iec`      |       |
| `operation`           | `e/s`        |       |
| `request`             | `rps`        |       |
| (no unit)             | `shortened`  |       |

**Default unit for counts:** Connection counts, query counts, transaction counts, and similar integer metrics should use `unit: "shortened"` for auto-scaling (1.5K, 2.3M). Do NOT leave unit unset on count metrics.

See `chart-generation` skill for full unit reference and the 0-1 percentage rule.

---

## Naming Convention

Follow the `dashboard-builder` skill's naming rules (sentence case, no abbreviations, no units or parentheses in titles) — e.g. "CPU utilization", not "CPU utilization (%)".

## Layout Conversion

- **Ordered layout:** Groups → sections named after the group. Grid is 12-column.
- **Free layout:** Convert absolute coords to 12-col grid. Colored note widgets → sections.
- Ignore Datadog heights — always use `height: 6`.

See `dashboard-layout` skill for layout rules, row templates, and the mandatory planning process.

---

## General chart rules

Series/labels, legends, section organization, pie-chart rules, units, stacking, and treat_missing_values all follow the `dashboard-builder` skill — apply its rules and checklist.

### Import-specific checklist

Before creating each chart, verify the items in the `dashboard-builder` checklist plus:

- [ ] If engine-specific dashboard → ALL queries filter by engine
- [ ] Replication lag uses the correct metric for the dashboard's engine scope
- [ ] If bar chart with no `{{time}}` → `x_axis_type: "category"`, `time_column: "series"`
- [ ] If `unit: "percent"` → values MUST be 0–1 range. Query raw values first to check — divide by 100 only if 0–100
- [ ] If count metric (connections, queries, transactions) → `unit: "shortened"`

**Import-specific latency note:** check the source metric's native unit FIRST. AWS CloudWatch `read_latency` and `write_latency` are in seconds (→ `* 1000`, `unit: "ms"`). But `commit_latency` is already in milliseconds (→ NO multiplication). Always verify with `query` before applying `* 1000`.

---

## Common Pitfalls

1. **Macros in nested queries** — See `dashboard-builder` skill. `{{time}}`, `label()`, and `{{source}}` only work directly against `{{source}}`, not in outer queries wrapping subqueries.
2. **Hidden tag dimensions** — `sum:`/`max:`/`min:` without `by` loses tags. Check `metric`, GROUP BY all, aggregate in outer query. If value is off by 2-3x, you're missing a tag.
3. **Hidden tags on toplists too** — `sum:`/`max:` WITH `by {tag}` still needs to aggregate across OTHER hidden tags per group. However, if the `by {tag}` already uniquely identifies each series (no other hidden dimensions), use a simple single-level `maxMerge(value_max) GROUP BY tag` — unnecessary double-wrapping can cause ordering issues.
4. **`sum:` vs `avg:` confusion** — `sum:` needs GROUP BY + SUM wrapper. `avg:` needs plain `avgMerge()`, NO wrapper. Off by Nx if wrong.
5. **toplist vs timeseries:bars** — Both map to `bar_chart`. `[scalar]` = no time. `[timeseries]` = needs `{{time}}`. Check `[response_format]`.
6. **Not validating queries** — ALWAYS validate via `query` before creating charts.
7. **Ignoring scalar `aggregator`** — `aggregator: "max"` means peak over window, needs CTE + `MAX()`.
8. **`.as_count()` on a source without sums** — a source where no metric stores a sum (a pure Prometheus source) has no `value_sum`. Using plain `avgMerge(value_avg)` gives only the average per bucket, NOT the true count — values will be orders of magnitude too low on toplists/number charts. The correct fallback is `avgMerge(value_avg) * countMerge(events_count)`, which reconstructs the original sum from the pre-aggregated average and data point count. **Detection:** if toplist/number values are ~10-100x lower than Datadog, this is likely the cause.
9. **Metric name mismatch** — Datadog metric names preserve dots in Better Stack (e.g., `aws.lambda.invocations_sum`). Do NOT convert dots to underscores. Always verify with the `metrics` tool.
10. **`.fill(zero)` as SQL** — Use `treat_missing_values: "zero"` chart setting, not COALESCE.
11. **`sum:` prefix on CloudWatch `_sum` metrics** — CloudWatch `_sum` metrics (e.g., `aws.dynamo_db.throttled_requests_sum`, `aws.lambda.errors_sum`) store pre-aggregated counts per interval. They are scraped at sub-minute intervals as gauge-like values. Using `avgMerge(value_avg)` averages across sub-scrape samples, smoothing out spikes (e.g., showing 60 instead of 2,000). Use `maxMerge(value_max)` for these. **Detection:** metric starts with `aws.`, ends in `_sum`. This does NOT apply to native Prometheus `_sum` metrics (like histogram sums) — those use `avgMerge(value_avg)` normally.
12. **Percentage metrics — verify raw values before using `unit: "percent"`** — `unit: "percent"` expects 0–1 input and multiplies by 100 for display. Cloud provider metrics are inconsistent — some report 0–1, others 0–100. ALWAYS query raw values first (`SELECT avgMerge(value_avg) ... LIMIT 5`) to determine the range before deciding whether to divide by 100.

    ```sql
    -- If raw values are 0–1 (e.g., 0.0005): use directly
    avgMerge(value_avg) AS "CPU utilization"  -- with unit: "percent" → shows 0.05%

    -- If raw values are 0–100 (e.g., 40.5): divide by 100
    avgMerge(value_avg) / 100 AS "CPU utilization"  -- with unit: "percent" → shows 40.5%

    -- Computed ratio: never multiply by 100
    (db_conn / max_allowed) AS "Connections used"  -- with unit: "percent"
    ```
