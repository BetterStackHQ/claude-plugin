# Datadog → ClickHouse translation

The query translation rules of the datadog-import skill: read them before you write a query.

## Metric Name Translation

Datadog metric names are **preserved with dots** in Better Stack. Each base metric has variants with aggregation suffixes:

| Datadog metric                | Better Stack base name        | Variants                                                         |
| ----------------------------- | ----------------------------- | ---------------------------------------------------------------- |
| `aws.s3.bucket_size_bytes`    | `aws.s3.bucket_size_bytes`    | `_sum`, `_max`, `_min`, `_count`                                 |
| `aws.lambda.invocations`      | `aws.lambda.invocations`      | `aws.lambda.invocations_sum`, `aws.lambda.invocations_max`, etc. |
| `aws.amazon_mq.enqueue_count` | `aws.amazon_mq.enqueue_count` | `aws.amazon_mq.enqueue_count_sum`, etc.                          |

**Dots are preserved in the namespace** (`aws.<service>.<metric>`). Only the metric's own internal words use underscores (e.g., `bucket_size_bytes`, `enqueue_count`).

Common suffixes: `_sum`, `_count`, `_max`, `_min` (the base name without suffix stores the average)

**Always call `metrics` to discover the actual name:**

```
metrics(source_id, name_filter: "aws.s3*")
```

## Aggregation Prefix Mapping

| Datadog prefix | ClickHouse merge function | Notes                                                                         |
| -------------- | ------------------------- | ----------------------------------------------------------------------------- |
| `avg:`         | `avgMerge(value_avg)`     | Default. Do NOT sum across tags                                               |
| `sum:`         | See the `sum:` section below  | MUST sum across tag dimensions. Inner merge function depends on metric origin |
| `max:`         | `maxMerge(value_max)`     | Same hidden-tag caveat on toplists/numbers                                    |
| `min:`         | `minMerge(value_min)`     | Same hidden-tag caveat                                                        |
| (no prefix)    | `avgMerge(value_avg)`     | Datadog defaults to avg                                                       |

## CRITICAL: `sum:` Prefix — Inner Merge Function

The `sum:` prefix tells Datadog to **sum across tag dimensions**. The inner merge function depends on the metric's origin:

**CloudWatch metrics** (tags contain `dimension_*`, metric names start with `aws_`):

- Metrics ending in `_sum` → use `maxMerge(value_max)`. These store pre-aggregated counts per CloudWatch interval. The scraper collects them at sub-minute intervals as gauge-like values, so `avgMerge` averages across sub-scrape samples and smooths out the actual count.
- Metrics ending in `_average` → use `avgMerge(value_avg)`

**Native Prometheus / StatsD metrics** (no `dimension_*` tags):

- Use `avgMerge(value_avg)` as default
- Metrics ending in `_total` → use `avgMerge(rate_avg)` (counters)

## CRITICAL: Space Aggregation and Hidden Tag Dimensions

Datadog **implicitly aggregates across ALL tag dimensions** using the prefix's function. In ClickHouse, each tag combination is a separate row, so a plain merge function only aggregates within each tag combo, not across them.

**This applies to `sum:`, `max:`, and `min:` — NOT `avg:` (which already averages correctly).**

**When the query uses `sum:`/`max:`/`min:` with NO `by {tag}` clause**, you MUST:

1. Check `metric` for ALL tags on the metric
2. GROUP BY ALL tag dimensions
3. Wrap with matching aggregate (SUM/MAX/MIN) in outer query

```sql
-- Datadog: sum:aws.s3.bucket_size_bytes{*}
-- WRONG → gives 1.6TB instead of 5.38TB (averages instead of summing across tags)
SELECT maxMerge(value_max) AS "Bucket Size"
FROM {{source}} WHERE name = 'aws.s3.bucket_size_bytes'

-- CORRECT → GROUP BY all tags, SUM in outer query
SELECT SUM(size) AS "Bucket Size"
FROM (
  SELECT label('bucket_name') AS bucket,
    label('storage_type') AS storage_type,
    maxMerge(value_max) AS size
  FROM {{source}}
  WHERE {{time}} BETWEEN {{start_time}} AND {{end_time}}
    AND name = 'aws.s3.bucket_size_bytes'
  GROUP BY bucket, storage_type
)
```

**With `by {tag}` on TOPLIST charts** — aggregate across OTHER hidden tags per group:

```sql
-- sum: prefix → SUM across hidden StorageType per bucket
SELECT bucket AS series, SUM(size) AS "Size"
FROM (
  SELECT label('bucket_name') AS bucket,
    label('storage_type') AS storage_type,
    avgMerge(value_avg) AS size
  FROM {{source}}
  WHERE {{time}} BETWEEN {{start_time}} AND {{end_time}}
    AND name = 'aws.s3.bucket_size_bytes'
  GROUP BY bucket, storage_type
)
GROUP BY bucket ORDER BY "Size" DESC

-- max: prefix → MAX across hidden tags per bucket
SELECT bucket AS series, MAX(latency) AS "Latency"
FROM (
  SELECT label('bucket_name') AS bucket,
    label('filter_id') AS filter_id,
    maxMerge(value_max) AS latency
  FROM {{source}}
  WHERE {{time}} BETWEEN {{start_time}} AND {{end_time}}
    AND name = 'aws.s3.total_request_latency'
  GROUP BY bucket, filter_id
)
GROUP BY bucket ORDER BY "Latency" DESC
```

**When to apply:**

- ✅ `sum:`/`max:`/`min:` without `by` — number charts especially
- ✅ `sum:`/`max:`/`min:` with `by {tag}` on TOPLIST charts — aggregate across OTHER tags
- ❌ `avg:` — plain `avgMerge()` is correct, NO wrapper
- ❌ Any prefix with `by {tag}` on TIME-SERIES charts — each series is already one tag combo

**Detection:** If value is off by 2-3x vs Datadog, check for hidden tags. Common: `StorageType`, `FilterId`, `Region`, `AccountId`, `device`, `db`, `shard`

## CRITICAL: Aggregation Prefix Must Match Merge Function

The Datadog aggregation prefix (`avg:`, `sum:`, `max:`, `min:`) determines which ClickHouse merge function to use. **Always match the prefix to the function — do NOT default to `avgMerge(value_avg)` for everything.**

```sql
-- Datadog: max:aws.lambda.duration.maximum{*} by {functionname}
-- WRONG — uses avgMerge, returns average of maximums (0.25 instead of 0.39)
SELECT label('function_name') AS fn,
  avgMergeIf(value_avg, name = 'aws.lambda.duration_max') AS duration
...

-- CORRECT — uses maxMerge to get the true peak value
SELECT label('function_name') AS fn,
  maxMergeIf(value_max, name = 'aws.lambda.duration_max') AS duration
...
```

| Prefix | Function                  | Column                                                                  |
| ------ | ------------------------- | ----------------------------------------------------------------------- |
| `avg:` | `avgMerge` / `avgMergeIf` | `value_avg`                                                             |
| `sum:` | Depends on origin         | CloudWatch `_sum`: `maxMerge(value_max)`. Others: `avgMerge(value_avg)` |
| `max:` | `maxMerge` / `maxMergeIf` | `value_max`                                                             |
| `min:` | `minMerge` / `minMergeIf` | `value_min`                                                             |

## Tag Access — `label()` with snake_case keys

Use `label('tag_name')` to access metric tags. **Tag names are snake_case** — this is the #1 source of null labels.

```sql
-- Access a tag value
label('db_instance_identifier') AS instance

-- Filter by tag
WHERE label('engine') = 'postgres'

-- Group by tag
GROUP BY label('db_instance_identifier')

-- Filter out aggregate rows (no instance tag)
WHERE label('db_instance_identifier') != ''
```

**Tag naming — CRITICAL:** AWS CloudWatch tags are stored in **snake_case**, NOT CamelCase or dimension-prefixed. Always convert:

| Datadog tag                      | ClickHouse label key     |
| -------------------------------- | ------------------------ |
| `DBInstanceIdentifier`           | `db_instance_identifier` |
| `DBClusterIdentifier`            | `db_cluster_identifier`  |
| `dimension_DBInstanceIdentifier` | `db_instance_identifier` |
| `EngineName`                     | `engine_name`            |
| `FunctionName`                   | `function_name`          |
| `BucketName`                     | `bucket_name`            |
| `StorageType`                    | `storage_type`           |

**Engine-specific dashboards:** When importing a dashboard scoped to a specific engine or service variant, add a `WHERE label('engine_or_variant_tag')` filter to ALL queries — including aggregate/cluster-level queries that might otherwise mix data from different variants.

**Multiple aggregation levels:** AWS metrics often have multiple series at different granularities (account-level, cluster-level, instance-level). Some rows have absent instance tags. Always filter to the correct level.

**CRITICAL: `label()` returns NULL (not empty string) for absent tags.** Using `= ''` or `!= ''` does NOT work — both evaluate to NULL and exclude the row. Use `IS NULL` / `IS NOT NULL`:

```sql
-- Instance-level only (tag present)
WHERE label('db_instance_identifier') IS NOT NULL
-- Cluster-level only (cluster present, instance absent)
WHERE label('db_cluster_identifier') IS NOT NULL AND label('db_instance_identifier') IS NULL
```

**IMPORTANT:** Always discover the actual tag names first (workflow step 5's `SELECT DISTINCT tags` probe).

## Filter Translation

| Datadog filter        | ClickHouse equivalent                                                                    |
| --------------------- | ---------------------------------------------------------------------------------------- |
| `{*}`                 | (no extra filter)                                                                        |
| `{tag:value}`         | `AND label('snake_case_tag') = 'value'`                                                  |
| `{tag:val1,tag:val2}` | `AND label('snake_case_tag') IN ('val1', 'val2')`                                        |
| `{!tag:value}`        | `AND label('snake_case_tag') != 'value'`                                                 |
| `{$variable}`         | Create a dashboard variable + reference with `[[ ]]` (see Template Variable Translation) |

## Group-by Translation

| Datadog          | ClickHouse                                                    |
| ---------------- | ------------------------------------------------------------- |
| `by {tag}`       | `label('snake_case_tag') AS series` + `GROUP BY time, series` |
| `by {tag1,tag2}` | `concat(label('tag1'), ' - ', label('tag2')) AS series`       |

## Template Variable Translation

Datadog `template_variables` (the `$var` selectors at the top of the dashboard) must be recreated as **Better Stack dashboard variables** — do NOT silently drop them, or the imported dashboard loses its filters. A variable is only shown once a query references it, so you must do BOTH steps below.

For each entry in the export's `template_variables`:

1. **Create the variable** with `update_dashboard`, sending the dashboard's whole `variables` list: an update replaces all variables, so read them with `dashboard` first and send them back with the new ones (type reference: `dashboard-builder` skill → "Dashboard template variables"):
   - Tag-backed (has a `prefix`, e.g. `prefix: "service"`) → `select_with_sql` with `allow_multiple_values: true`, `sql_definition: "label('<prefix_snake_case>')"` — the user picks real values from the data.
   - Fixed enumerated list (`available_values`, no useful tag) → `select_value`, `default_values: [the values]`.
2. **Reference it in every query that used `$name`**, as an OPTIONAL `[[ ]]` clause so charts still render with nothing selected (matches Datadog's "all" default):
   - multi: `[[ AND match(label('<tag>'), {{name}}) ]]`
   - single: `[[ AND label('<tag>') = {{name}} ]]`

Name the variable after the Datadog variable's `name` (snake_case it). Skip variables that only scope the time range — Better Stack's `{{start_time}}`/`{{end_time}}`/`{{time}}` already cover those.

Example — `template_variables: [{ name: "service", prefix: "service" }]`, query `avg:trace.flask.request.hits{service:$service} by {resource_name}`:

1. `update_dashboard(id, variables: [<the existing variables>, { name: "service", variable_type: "select_with_sql", allow_multiple_values: true, sql_definition: "label('service')" }])`
2. `SELECT {{time}} AS time, label('resource_name') AS series, avgMerge(value_avg) AS "Hits" FROM {{source}} WHERE name = 'trace.flask.request.hits' [[ AND match(label('service'), {{service}}) ]] GROUP BY time, series`

## Scalar Aggregator Translation (number charts / toplists)

Scalar requests have an `aggregator` field controlling how values reduce over the time window:

| Datadog aggregator | ClickHouse equivalent    | Notes                         |
| ------------------ | ------------------------ | ----------------------------- |
| `avg`              | Plain query (no wrapper) | Default behavior              |
| `max`              | CTE + `MAX()` wrapper    | Peak value over window        |
| `min`              | CTE + `MIN()` wrapper    | Minimum over window           |
| `last`             | Plain query (no wrapper) | Recent data approximates this |
| `sum`              | CTE + `SUM()` wrapper    | Total over window             |

Example — `aggregator: max`:

```sql
WITH per_time AS (
  SELECT {{time}} AS time, avgMerge(rate_avg) AS rate
  FROM {{source}}
  WHERE {{time}} BETWEEN {{start_time}} AND {{end_time}}
    AND name = 'metric_name'
  GROUP BY time
)
SELECT MAX(rate) AS "Peak Rate" FROM per_time
```

## Modifier Translation

| Datadog modifier  | ClickHouse handling                                                                                                                                      |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `.as_count()`     | `sumMerge(value_sum)` if column exists; fallback `avgMerge(value_avg) * countMerge(events_count)` on Prometheus (reconstructs true sum from avg × count) |
| `.as_rate()`      | `avgMerge(rate_avg)`                                                                                                                                     |
| `.fill(zero)`     | Use `treat_missing_values: "zero"` chart setting                                                                                                         |
| `.rollup(avg, N)` | Ignore — `{{time}}` bucketing handles this                                                                                                               |

## Formula Translation

| Datadog formula       | ClickHouse equivalent                               |
| --------------------- | --------------------------------------------------- |
| `query1 + query2`     | CTE + `sumIf(val, name='a') + sumIf(val, name='b')` |
| `query1 / query2`     | CTE + `sumIf(val, name='a') / sumIf(val, name='b')` |
| `0 - query1`          | `-avgMerge(value_avg)` (negation)                   |
| `top(query1, N, ...)` | Just use grouped query — charts auto-limit series   |
| `default(query1, N)`  | `COALESCE(avgMerge(value_avg), N)`                  |

## Untranslatable Features (skip or add as note)

`forecast()`, `week_before()`, `month_before()`, `timeshift()`, `anomalies()`, `outliers()`, `change()`

---
