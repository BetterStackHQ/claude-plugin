---
name: setup-observability
description: Set up Better Stack observability from scratch to logs, metrics and traces arriving and queryable. Use when the person wants to send logs, metrics or traces from their apps, hosts or clusters to Better Stack, or was sent here from the observability page.
---

# Set up observability

No Better Stack tools yet? If `betterstack whoami` lists the person's teams, use the Better Stack CLI: run the command next to each tool below, `--help` on it for its flags, and `--json` to read the answer. If it says nobody is signed in, ask the person to run `betterstack signin`, then check again. Without the CLI, connect the MCP server (https://betterstack.com/docs/mcp/), then ask the person to start a new session so its tools load.

- `create_collector`: `betterstack collector create`
- `create_source`: `betterstack source create`
- `documentation`: `betterstack documentation`
- `update_collector`: `betterstack collector update`
- `query`: `betterstack query`
- `metrics`: `betterstack metric list`
- `collector_hosts`: `betterstack collector hosts`
- `query_help`: `betterstack query --help`
- `dashboard_templates`: `betterstack dashboard-template list`
- `create_alert`: `betterstack alert create`
- `submit_feedback`: `betterstack feedback submit`

Leaving Datadog? The steps for the whole move: https://betterstack.com/agent-setup/from-datadog.md. For any other tool: https://betterstack.com/agent-setup/from-observability-tools.md

## 1. Create where the data goes

- **Kubernetes, Docker or Docker Swarm:** create a collector with `create_collector`. One install sends logs, metrics and traces of every service with no code changes. The collector needs root on the host, so on rootless Docker use a source instead.
- **Anything else** (an app, a cloud provider, OpenTelemetry, a log shipper): create a source with `create_source`. Use `open_telemetry` for an app with OpenTelemetry, `prometheus_scrape` for metrics an endpoint exposes, otherwise the platform or language it runs on, such as `docker`, `aws_ecs` or `python`.

Create it before you install anything.

## 2. Install

Read the guide at the answer's `installation_guide_url` with `documentation` and its `url`, and follow it with the collector's `secret` or the source's `token`. Run the commands yourself, or hand the person the ones only they can run. For a platform the guide doesn't cover, search with `documentation`.

The collector sends traces it records with eBPF, which needs root. To send traces from OpenTelemetry SDKs to the collector too, turn on `traces_opentelemetry` in its `configuration` with `update_collector`.

## 3. Check that data arrived

Count what the source received over the last 5 minutes with `query`:

```sql
SELECT count() FROM {{source}} WHERE dt >= {{start_time}} AND dt < {{end_time}}
```

with `start_time` `now-5m` and `source_type` `logs`, then `spans` and `metrics` if you sent them. A collector's source is its `source_id`, and `collector_hosts` lists the hosts that report to it. A source that has received nothing yet answers with no rows. Don't rely on `last_data_on`, which can be 15 minutes behind. Fix whatever stays empty before you hand over, or tell the person what's missing and why.

## 4. First useful query

Read `query_help` for the source, then show the person their newest error logs, or their slowest spans, from the last hour. Then offer a dashboard from `dashboard_templates` when one fits, such as Hosts for a collector, and an alert with `create_alert`.

Trouble with this guide, such as a step that fails, a missing tool or a step that doesn't fit the person's setup? Report it once with `submit_feedback`, or `betterstack feedback submit` with the CLI: name this guide and the step, what you did, what happened and what you expected. Then keep helping the person, and point them to hello@betterstack.com if you can't get past it.
