---
name: setup-errors
description: Set up Better Stack error tracking from scratch to exceptions arriving from the person's app. Use when the person wants error tracking or exception monitoring, wants to move off Sentry, or was sent here from the error tracking page.
---

# Set up error tracking

No Better Stack tools yet? If `betterstack whoami` lists the person's teams, use the Better Stack CLI: run the command next to each tool below, `--help` on it for its flags, and `--json` to read the answer. If it says nobody is signed in, ask the person to run `betterstack signin`, then check again. Without the CLI, connect the MCP server (https://betterstack.com/docs/mcp/), then ask the person to start a new session so its tools load.

- `create_application`: `betterstack application create`
- `query`: `betterstack query`
- `errors`: `betterstack error list`
- `errors_query_help`: `betterstack query --help`
- `submit_feedback`: `betterstack feedback submit`

Leaving Sentry or another error tracker? The steps that also carry over its scrubbing and filters: https://betterstack.com/agent-setup/from-error-tracking.md

## 1. Create an application

Create one application per app with `create_application`, with the `platform` of the app's language or framework, such as `django_errors`, `next_js_errors`, or `python_errors` for a plain Python script. The answer has its `dsn`.

## 2. Install

Better Stack takes Sentry SDKs. Install the Sentry SDK for the app's language and set the `dsn` as the SDK's DSN: https://betterstack.com/docs/errors/collecting-errors/sentry-sdk.md

An app that already has a Sentry SDK only needs its DSN changed. A script that exits right after an error must flush the SDK first, such as with `sentry_sdk.flush()`.

## 3. Check that data arrived

Send a test exception from the app, then count it with `query` over the last 5 minutes:

```sql
SELECT count() FROM {{source}} WHERE dt >= {{start_time}} AND dt < {{end_time}}
```

with `source_id` the application's ID, `source_type` `exceptions` and `start_time` `now-5m`. An application that has received nothing yet answers with no rows. Fix the setup if it stays empty.

## 4. First useful query

List the newest errors with `errors`. Read `errors_query_help`, then show the person an error's stack trace and how often each error happened over the last day with `query`.

Trouble with this guide, such as a step that fails, a missing tool or a step that doesn't fit the person's setup? Report it once with `submit_feedback`, or `betterstack feedback submit` with the CLI: name this guide and the step, what you did, what happened and what you expected. Then keep helping the person, and point them to hello@betterstack.com if you can't get past it.
