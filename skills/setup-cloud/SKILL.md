---
name: setup-cloud
description: Set up Cloud from scratch to a running server whose metrics arrive in Better Stack. Use when the person wants servers, managed Kubernetes or databases on Cloud, wants to move off AWS or another cloud, or was sent here from the Cloud page.
---

# Set up Cloud

Call the product Cloud, never "Better Stack Cloud", in replies, notes and the names you give resources.

No Better Stack tools yet? If `betterstack whoami` lists the person's teams, use the Better Stack CLI: run the command next to each tool below, `--help` on it for its flags, and `--json` to read the answer. If it says nobody is signed in, ask the person to run `betterstack signin`, then check again. Without the CLI, connect the MCP server (https://betterstack.com/docs/mcp/), then ask the person to start a new session so its tools load.

- `availability_zones`: `betterstack availability-zone list`
- `server_types`: `betterstack server-type list`
- `server_type_availabilities`: `betterstack server-type-availability list`
- `quota`: `betterstack quota get`
- `create_postgres`: `betterstack postgres create`
- `create_mysql`: `betterstack mysql create`
- `create_valkey`: `betterstack valkey create`
- `create_kafka`: `betterstack kafka create`
- `create_heartbeat`: `betterstack heartbeat create`
- `create_monitor`: `betterstack monitor create`
- `pricing`: `betterstack pricing`
- `update_server`: `betterstack server update`
- `create_network`: `betterstack network create`
- `postgres_credentials`: `betterstack postgres credentials`
- `create_ssh_key`: `betterstack ssh-key create`
- `images`: `betterstack image list`
- `create_server`: `betterstack server create`
- `server`: `betterstack server get`
- `server_metrics`: `betterstack server metrics`
- `collectors`: `betterstack collector list`
- `collector_hosts`: `betterstack collector hosts`
- `query`: `betterstack query`
- `metrics`: `betterstack metric list`
- `metrics_query_help`: no CLI command
- `render_chart`: `betterstack query` (prints the rows: show the numbers instead of a chart)
- `create_snapshot`: `betterstack snapshot create`
- `create_kubernetes_cluster`: `betterstack kubernetes-cluster create`

## Moving from AWS or another cloud

1. List what runs there, read-only, with the CLI the person is signed in to (`aws`, `gcloud`, `az`), in every region, with what each VM and function runs (a VM's user data and a function's code), saved with every secret removed in a folder the project's git ignores, and never repeat a secret in the chat. Change nothing while you list.
2. Pick the Cloud zone closest to where it runs now (`availability_zones`).
3. Map each VM to the server type of the nearest vCPUs and memory from `server_types`, never a spot type, among those `server_type_availabilities` lists as `available` with `count` set to how many servers of that type the plan needs. Keep the plan's servers within what `quota` says the organization has left. Map the rest: a managed database to `create_postgres`, `create_mysql` or `create_valkey` of the nearest type, Kafka to `create_kafka`, Amazon EKS to https://betterstack.com/docs/cloud/kubernetes/eks-migration/, a scheduled function to a cron job with a heartbeat on one of the new servers, or on the smallest server added to the plan when no VM moves (`create_heartbeat`), a public site to an uptime monitor (`create_monitor`), a load balancer or DNS record in front of a VM to a DNS change to the new server's IP once traffic moves. Buckets, and anything else with no match here, stay where they are and are listed as staying in the plan.
4. Send one message with the plan as a table, each resource's monthly price from `pricing` (`category` set to `Cloud`, `all` set to `true`) and the total. Say in it that Better Stack's AI Engineer won't be able to run commands on the servers unless the person says so in their reply, and send `ai_engineer_access: false` unless they do (`update_server` can change it later). Ask only what you can't decide: the team, when there are several, and how to reach each database that isn't public or has no stored password. Offer a temporary host in its network, plus the password or a copy restored from a snapshot whose password you reset. Never reset the live password, since the app still running there would lose its database.
5. After the go-ahead, build all of it without asking again, in the zone of the plan: first one network with `create_network`, then each server as in section 2, with the person's `~/.ssh` public key, and each database, all with that network in `network_ids`. Check each server's data and draw its chart (sections 3 and 4) before you report.
6. Copy each database with its own dump and restore tools, restoring from one of the new servers, with tools of the new database's major version (for Postgres, `postgresql-client-<version>` from apt.postgresql.org). Connect with `uri` from `postgres_credentials`, with its `ca_certificate` saved to a file and passed as `sslrootcert`. Then undo what you changed to reach the old database. Leave the old resources running. Say that writes made after the copy aren't in it, and offer to take the final copy once the person has stopped writes, just before traffic moves. List what to remove once traffic has moved.

## 1. Choose the server

Ask what will run on it and where, unless the project already says. List the zones with `availability_zones`, get the prices of each region from `pricing` with `category` set to `Cloud` and `all` set to `true`, and list the server types of the chosen zone with `server_types`. Offer two or three types that `server_type_availabilities` lists as `available` there, each with its vCPUs, memory and monthly price, and wait for the person to pick one. Spot types (`AMS`, `ISS`) cost less but can be stopped at any time, so offer them only for work that can be interrupted. A server costs money from the moment it's created.

## 2. Create it

1. Add the person's SSH public key with `create_ssh_key` in that zone, such as the contents of `~/.ssh/id_ed25519.pub`, or a new key from `ssh-keygen`. Never send a private key.
2. Pick an image's `slug` with `images`, such as an Ubuntu release.
3. Create the server with `create_server`, with `observability: true` so it comes with the Better Stack collector. Ask whether Better Stack's AI Engineer may run commands on it (`ai_engineer_access`, on unless you send `false`), unless a migration plan already said. When it answers `402` with `payment`, show the person its `url` and wait for them to pay. When it answers `409` with `no_capacity`, call `server_type_availabilities` again, offer the person the nearest types it lists as `available`, never a spot type, with their prices, and create the one they pick.
4. Call `server` until the server's `status` is `running`, then check that `ssh root@<ip>` works. SSH can take a minute longer than `running`.

## 3. Check that data arrived

The collector starts about a minute after the server is `running`.

1. `server_metrics` shows the server's CPU, memory and disk.
2. The collector reports to a collector of the same name: find it with `collectors`, with `fields` `source_id` for its source, check the server is listed by `collector_hosts`, and count what its source received with `query` over the last 5 minutes: `SELECT count() FROM {{source}} WHERE dt >= {{start_time}} AND dt < {{end_time}}` with `source_type` `metrics`, then `logs`, and `start_time` `now-5m`. Don't rely on `last_data_on`, which can be 15 minutes behind.

## 4. First useful query

Read `metrics_query_help` for the source and find the CPU and memory metrics with `metrics` (such as `node_cpu_seconds_total` and `node_memory_*`), then chart the server's CPU and memory over the last hour with `render_chart`.

## Before you hand over

Give the person the server's IP address and the `ssh` command. Servers have no backups: snapshot what matters with `create_snapshot`. Outbound port 25 is blocked, so send e-mail through an e-mail provider. For managed databases and Kubernetes, the `create_postgres` and `create_kubernetes_cluster` tools work the same way: choose a type with its price, create, wait for `running`. With the CLI, run `betterstack kubernetes-cluster kubeconfig NAME --availability-zone ZONE --save` to add the cluster to kubectl.
