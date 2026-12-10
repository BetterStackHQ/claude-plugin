---
name: setup-incidents
description: Set up Better Stack incident management from nothing to monitors checking the person's sites, with alerts reaching the right people. Use when the person wants uptime monitoring, heartbeats for cron jobs, on-call, incident alerts or a status page, or was sent here from the incident management page.
---

# Set up incident management

No Better Stack tools yet? Connect the MCP server (https://betterstack.com/docs/mcp/), then ask the person to start a new session so its tools load.

The free plan includes 10 monitors with 3-minute checks, 10 heartbeats and a status page, and needs no credit card. Escalation policies can be created only on a paid plan.

## 1. Create monitors

- **A website or API:** create a monitor with `create_monitor` for each URL the person cares about.
- **A cron job or background worker:** create a heartbeat with `create_heartbeat`, with the job's interval as `period` and a margin for slow runs as `grace`. Make the job request the heartbeat's `url` each time it finishes, such as with `curl` at the end of the job, and request it once now.

Ask who gets alerted. By default the on-call person gets an e-mail. Set `sms`, `call` or `push`, or an `escalation_policy_id` from `escalation_policies`, as the person wants. Check with `on_call_schedules` that someone is on call, or alerts reach no one. If nobody is, ask the person who should be, or set `team_wait` so the whole team is alerted.

## 2. Check that it works

Get each monitor with `monitor`: its `status` is `up` once the first checks passed, and `monitor_response_times` shows them. A heartbeat's `status` is `up` once it got its first request. Fix anything `down` or still `pending` before you hand over.

## 3. First useful query

Show the person the incidents of their new monitors and heartbeats from the last 30 days with `incidents`, and their uptime with `monitor_availability` and `heartbeat_availability`.

## Next steps to offer

- A status page with `create_status_page`, showing each monitor with `create_status_page_resource`.
- On-call: `on_call_schedules` shows who is on call. A rotation is created with `create_on_call_rotation`.
- Alerts from other tools (Datadog, Grafana, Prometheus, e-mail) with the `create_incidents_*_integration` tools.
