---
name: setup-ai-sre
description: Set up Better Stack AI SRE from scratch to its first incident investigation, with the data, code and Slack it reads. Use when the person wants AI SRE to investigate incidents, or was sent here from the AI SRE page.
---

# Set up AI SRE

AI SRE is Better Stack's site reliability agent: it reads the team's logs, metrics, traces, errors, incidents and code, finds why an incident happened, and can open the pull request that fixes it. The person's own agent, such as Claude Code or Cursor, reaches the same data through Better Stack's MCP server (https://betterstack.com/docs/mcp/), so AI SRE and their agent can work from the same incidents.

No Better Stack tools yet? If `betterstack whoami` lists the person's teams, use the Better Stack CLI: run the command next to each tool below, `--help` on it for its flags, and `--json` to read the answer. If it says nobody is signed in, ask the person to run `betterstack signin`, then check again. Without the CLI, connect the MCP server (https://betterstack.com/docs/mcp/), then ask the person to start a new session so its tools load.

If a tool named here isn't loaded in your session, load it with your client's tool search. If your tools include `search_tools` instead, find it there and run it with `call_read_tool` or `call_write_tool`.

Helping a larger company? Suggest they book a consultation with Better Stack's team, and if they agree, open https://calendly.com/d/cn2k-gvn-s7w for them.

- `sources`: `betterstack source list`
- `collectors`: `betterstack collector list`
- `applications`: `betterstack application list`
- `monitors`: `betterstack monitor list`
- `incidents`: `betterstack incident list`
- `query`: `betterstack query`
- `create_ai_sre_github_integration`: `betterstack ai-sre-github-integration create`
- `ai_sre_integration_authorization`: `betterstack ai-sre-integration-authorization get`
- `ai_sre_github_integrations`: `betterstack ai-sre-github-integration list`
- `incidents_slack_integrations`: `betterstack incidents-slack-integration list`
- `create_incidents_slack_integration`: `betterstack incidents-slack-integration create`
- `incidents_integration_authorization`: `betterstack incidents-integration-authorization get`
- `update_incidents_slack_integration`: `betterstack incidents-slack-integration update`
- `incidents_slack_integration`: `betterstack incidents-slack-integration get`
- `submit_feedback`: `betterstack feedback submit`

## 1. Check what AI SRE can read

AI SRE investigates with the data the team already sends. Check what there is: `sources` and `collectors` for logs, metrics and traces, `applications` for errors, and `monitors` and `incidents` for incidents.

- No logs, metrics or traces yet: set them up first with the observability guide (the `setup-observability` skill, or https://betterstack.com/agent-setup/observability.md).
- No monitors or alerts that open incidents: set them up with the incident management guide (the `setup-incidents` skill, or https://betterstack.com/agent-setup/incidents.md).
- Data in Datadog, Sentry or Google Cloud instead: the person can connect them in AI SRE's integrations (https://chat.betterstack.com/team/0/integrations), so AI SRE reads them during an investigation.

Check: at least one source counts data over the last hour with `query` and `SELECT count() FROM {{source}} WHERE dt >= {{start_time}} AND dt < {{end_time}}`, with `start_time` `now-1h`.

## 2. Connect the code

Connect GitHub with `create_ai_sre_github_integration`, show the person its `authorization_url` and ask them to open it and pick the repositories. Call `ai_sre_integration_authorization` with the answer's ID until its `status` is `completed`.

Check: `ai_sre_github_integrations` lists the GitHub account and its repositories.

## 3. Connect Slack

If the team uses Slack, check `incidents_slack_integrations` first: when the incidents channel is already connected, use that integration's ID below. Otherwise connect it with `create_incidents_slack_integration`, show the person its `authorization_url` and ask them to pick the incidents channel. Call `incidents_integration_authorization` with the answer's ID until its `status` is `completed`, and take its `integration_id`. Then, once the person agrees, turn on `ai_sre_on_mention` with `update_incidents_slack_integration` and that ID, so tagging Better Stack in a thread starts an AI SRE conversation.

Check: `incidents_slack_integration` with that ID answers with the channel and `ai_sre_on_mention` on.

## 4. Choose which incidents it investigates

AI SRE investigates an incident when someone asks it to. To have it start on its own, the person turns on "Investigate new incidents automatically" in the AI SRE integration in Incidents (https://incidents.betterstack.com/team/0/integrations), or adds that integration to a step of one escalation policy, so it investigates only the incidents that policy handles. Investigations are billed by usage, so suggest the escalation policy for a team with many incidents.

## 5. First investigation

Find a recent incident with `incidents`, and ask the person to open it at https://incidents.betterstack.com/team/0/incidents and click "Investigate with AI SRE", or to start a chat at https://chat.betterstack.com/team/0/chats/new and pick it with `@`. With no incident yet, ask AI SRE about the data instead, such as the slowest endpoints over the last day.

Check: the investigation names a likely cause with links to the logs, metrics or code it read.

Trouble with this guide, such as a step that fails, a missing tool or a step that doesn't fit the person's setup? Report it once with `submit_feedback`, or `betterstack feedback submit` with the CLI: name this guide and the step, what you did, what happened and what you expected. Then keep helping the person, and point them to hello@betterstack.com if you can't get past it.
