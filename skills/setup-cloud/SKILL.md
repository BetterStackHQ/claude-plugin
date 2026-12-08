---
name: setup-cloud
description: Set up Cloud from nothing to a running server whose metrics arrive in Better Stack. Use when the person wants servers, managed Kubernetes or databases on Cloud, or was sent here from the Cloud page.
---

# Set up Cloud

No Better Stack tools yet? Connect the MCP server (https://betterstack.com/docs/getting-started/integrations/mcp/), then ask the person to start a new session so its tools load.

## 1. Choose the server

Ask what will run on it and where, unless the project already says. List the zones with `availability_zones`, get the prices of each region from `pricing` with category `Cloud`, and list the server types of the chosen zone with `server_types`. Offer two or three types, each with its vCPUs, memory and monthly price, and wait for the person to pick one. Spot types (`AMS`, `ISS`) cost less but can be stopped at any time, so offer them only for work that can be interrupted. A server costs money from the moment it's created.

## 2. Create it

1. Add the person's SSH public key with `create_ssh_key` in that zone, such as the contents of `~/.ssh/id_ed25519.pub`, or a new key from `ssh-keygen`. Never send a private key.
2. Pick an image's `slug` with `images`, such as an Ubuntu release.
3. Create the server with `create_server`, with `observability: true` so it comes with the Better Stack collector. Ask whether Better Stack's AI Engineer may sign in to it (`ai_engineer_access`), since that can't be changed later. When it answers `402` with `payment`, show the person its `url` and wait for them to pay.
4. Get the server with `server` until its `status` is `running`, then check that `ssh root@<ip>` works. SSH can take a minute longer than `running`.

## 3. Check that data arrived

The collector starts about a minute after the server is `running`.

1. `server_metrics` shows the server's CPU, memory and disk.
2. The collector reports to a collector of the same name: find it with `collectors`, with `fields` `source_id` for its source, check the server is listed by `collector_hosts`, and count what its source received with `query` over the last 5 minutes: `SELECT count() FROM {{source}} WHERE dt >= {{start_time}} AND dt < {{end_time}}` with `source_type` `metrics`, then `logs`, and `start_time` `now-5m`. Don't rely on `last_data_on`, which can be 15 minutes behind.

## 4. First useful query

Read `metrics_query_help` for the source and find the CPU and memory metrics with `metrics` (such as `node_cpu_seconds_total` and `node_memory_*`), then chart the server's CPU and memory over the last hour with `render_chart`.

## Before you hand over

Give the person the server's IP address and the `ssh` command. Servers have no backups: snapshot what matters with `create_snapshot`. Outbound port 25 is blocked, so send e-mail through an e-mail provider. For managed databases and Kubernetes, the `create_postgres` and `create_kubernetes_cluster` tools work the same way: choose a type with its price, create, wait for `running`.
