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
- `create_load_balancer`: `betterstack load-balancer create`
- `create_load_balancer_target`: `betterstack load-balancer-target create`
- `pricing`: `betterstack pricing`
- `update_server`: `betterstack server update`
- `create_network`: `betterstack network create`
- `postgres_credentials`: `betterstack postgres credentials`
- `create_postgres_database`: `betterstack postgres-database create`
- `valkey_credentials`: `betterstack valkey credentials`
- `create_ssh_key`: `betterstack ssh-key create`
- `images`: `betterstack image list`
- `create_firewall`: `betterstack firewall create`
- `create_firewall_rule`: `betterstack firewall-rule create`
- `create_server`: `betterstack server create`
- `server`: `betterstack server get`
- `server_metrics`: `betterstack server metrics`
- `collectors`: `betterstack collector list`
- `collector_hosts`: `betterstack collector hosts`
- `query`: `betterstack query`
- `metrics`: `betterstack metric list`
- `metrics_query_help`: `betterstack query --help`
- `render_chart`: `betterstack query` (prints the rows: show the numbers instead of a chart)
- `create_scheduled_snapshot`: `betterstack scheduled-snapshot create`
- `create_scheduled_volume_snapshot`: `betterstack scheduled-volume-snapshot create`
- `create_postgres_scheduled_snapshot`: `betterstack postgres-scheduled-snapshot create`
- `create_kubernetes_cluster`: `betterstack kubernetes-cluster create`
- `submit_feedback`: `betterstack feedback submit`

## Moving from AWS or another cloud

1. List what runs there, read-only, with the CLI the person is signed in to (`aws`, `gcloud`, `az`), in every region, with what each VM and function runs (a VM's user data and a function's code), the role or service account it signs in with, and each load balancer's path and host rules, saved with every secret removed in a folder the project's git ignores, and never repeat a secret in the chat. Change nothing while you list.
2. Pick the Cloud zone closest to where it runs now (`availability_zones`).
3. Map each VM to the server type of the nearest vCPUs and memory from `server_types`, never a spot type, among those `server_type_availabilities` lists as `available` with `count` set to how many servers of that type the plan needs. The type's memory must fit what the VM uses at its busiest (from its monitoring, or `free -m`, total minus available), anything else the plan puts on it, and 700 MB for the Better Stack collector and Ubuntu's daily upgrades: otherwise take the next size up, and never less than 2 GB. Keep the plan's servers and snapshots within what `quota` says the organization has left. Map the rest: a managed database to `create_postgres`, `create_mysql` or `create_valkey` of the nearest type, Kafka to `create_kafka`, Amazon EKS to https://betterstack.com/docs/cloud/kubernetes/eks-migration/, a scheduled function to a cron job with a heartbeat on one of the new servers, or on the smallest server added to the plan when no VM moves (`create_heartbeat`), a public site to an uptime monitor (`create_monitor`), a load balancer to `create_load_balancer` on the servers' network, with each server added as a target (`create_load_balancer_target`, `use_private_ip: true`) and the load balancer's path and host rules in a web server on each new server, since Cloud's has none, and a DNS record in front of a VM to a DNS change to the new server's IP once traffic moves. Buckets, and anything else with no match here, stay where they are and are listed as staying in the plan. Code that reached them with a role or service account needs a key of its own there, which the person saves in a file, never in the chat.
4. Send one message with the plan as a table, each resource's monthly price from `pricing` (`category` set to `Cloud`, `all` set to `true`) and the total. Unless a migration guide sent you here, say in it that Better Stack's AI Engineer won't be able to run commands on the servers unless the person says so in their reply, and send `ai_engineer_access: false` unless they do (`update_server` can change it later). Ask only what you can't decide: the team, when there are several, and how to reach each database that isn't public or has no stored password. When one of the person's servers already reaches it, use the tunnel below. Otherwise offer a temporary host in its network. For one with no stored password, ask the person to save the password in a file, or offer a copy restored from a snapshot whose password you reset. Never reset the live password, since the app still running there would lose its database. Settle these in the same message, so you don't ask about them later:
   - **Snapshots:** daily ones of each server, volume and database, except a Valkey that holds only a cache or sessions, the newest 7 of each kept, with their monthly price on its own line, which doesn't change what the plan moves. A snapshot is billed at the full size of its disk: a server type's `storage_gb`, a volume's size, a database type's usable storage or disk divided by 0.8, and for a Valkey type, the disk of the PostgreSQL type with the same number. Say who removes older ones: the schedule, if its tool has a setting for that, or the person once a week, and then price 10 of each, the average.
   - **Sort order:** PostgreSQL on Cloud sorts text by character code (`C.UTF-8`), capitals before small letters. For a database that moves to `create_postgres`, say that the lists people see keep today's order, and that this changes their queries in the app's code and may add indexes. Once you can reach it, run `SELECT datcollate FROM pg_database WHERE datname = current_database()`. If that's another locale, change those queries before the switch, on the new servers and in the app's repository: `ORDER BY name COLLATE "en_US.utf8"`, with the locale's name from `pg_collation`, such as `cs-CZ-x-icu` for Czech. Add the same `COLLATE` to a condition that pages through the list (`WHERE name > …`), and on a large table to an index.
   - **The certificate's DNS record:** when a load balancer will serve HTTPS without Cloudflare's proxy and you don't have the site's certificate files, get the `TXT` record for each name first, as the provider's guide says, and ask the person to add them. Issue the certificate as soon as `dig` shows them, since they expire.
5. After the go-ahead, build all of it without asking again, in the zone of the plan: first one network with `create_network`, then each server as in section 2, with the person's `~/.ssh` public key, and each database, all with that network in `network_ids`. Check each server's data and draw its chart (sections 3 and 4) before you report.
6. Copy each database with its own dump and restore tools, restoring from one of the new servers, with tools of the new database's major version (for Postgres, `postgresql-client-<version>` from apt.postgresql.org). Connect with `uri` from `postgres_credentials`, with its `ca_certificate` saved to a file and passed as `sslrootcert`. Leave the old resources running. Say that writes made after the copy aren't in it, and offer to take the final copy just before traffic moves, which the app needs if it stores orders, users or anything else people write. Take that one into a second, empty database, because `admin` can't drop PostgreSQL's `public` schema to start over: create it with `create_postgres_database`, or with `CREATE DATABASE` on MySQL and ClickHouse. Copy Redis or Valkey as "Copy Redis or Valkey data" below says, and empty only the Valkey you created on Cloud, after checking the host you're connected to, never the old cache. Then point the app on Cloud at the final copy, and undo what you changed to reach the old database.
7. Keep every worker and cron job on the new servers off until the switch, and don't run one by hand to test it, whatever keys it has: it could charge or message people twice, or write to a bucket both sides use. Check instead that its code loads and its settings and database connection work, then watch its first run after the switch. Switch when the person is ready, as step 6 of their provider's guide says, such as https://betterstack.com/agent-setup/from-aws.md, `from-gcp.md` or `from-azure.md` (the rest are in https://betterstack.com/agent-setup/migrations.md). In order: put a certificate on the load balancer, stop only the old schedules, workers and app that move, take the final copy, turn on the new workers and jobs, then change DNS. List what to remove once traffic has moved.

## Reach an old database through a tunnel

For a database or Redis that accepts only the old server. Both commands run on your own machine, which already signs in to both servers, so neither server gets a key for the other and nothing changes on the old side. Each keeps running until you stop it, so start each in the background:

```bash
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:15432:<database host>:<port> <old server>
ssh -N -o ExitOnForwardFailure=yes -R 127.0.0.1:15432:127.0.0.1:15432 <new server>
```

On the new server, add the line `127.0.0.1 <database host>` to `/etc/hosts` and connect to `<database host>` on port 15432, also in a Redis URL. A connection to `127.0.0.1` fails when the client checks the name in the TLS certificate. After the final copy, remove that line and stop both commands.

Leave `/etc/hosts` alone and connect to `127.0.0.1` when the database has only an IP address, or when it listens only on the old server itself (`<database host>` is then `localhost`). If it uses TLS, check its certificate against the provider's CA file without the host name, such as `sslmode=verify-ca`. Give each further database, and each primary of a Redis cluster, a port of its own, such as 15433.

## Copy Redis or Valkey data

Many managed stores block `redis-cli --rdb`, and `DUMP` with `RESTORE` can fail between different stores or versions. The script in step 1 copies every key with its expiry, sends only read commands to the old store, then reads both stores again and compares every key.

1. Put `copy-redis.py` on a new server and check it there. If the check doesn't print `copy-redis.py: OK`, don't run the script, and don't write one of your own: tell the person.

   The script is `scripts/copy-redis.py` in this skill's directory.
   Copy it with `scp`, then on the new server:

   ```bash
   apt update && apt install -y python3-redis
   echo "e273d5cc0ab28b4a0610c14c8b42c862416ba69e5f83a188ddd2eb40ff3b5342  copy-redis.py" | sha256sum -c
   ```
2. Save the old store's URL in `src` and the `uri` from `valkey_credentials` in `dst`, both readable only by root and never shown in the chat. Use `rediss://` when the old store uses TLS. Write special characters in the password as URLs need them: `%` as `%25`, `/` as `%2F`, `#` as `%23`, `?` as `%3F` and `@` as `%40`. Only for a cluster, put several URLs in `src`, one for each primary.
3. Run `SRC="$(cat src)" DST="$(cat dst)" python3 copy-redis.py` and note how long it takes: the final copy takes about as long, with the app stopped.
4. For the final copy, after the apps and workers on both sides stop, empty Cloud's Valkey, never the old store, and run it again. This empties the store in `dst` only when it's on Cloud:

   ```bash
   python3 -c 'import redis; c = redis.Redis.from_url(open("dst").read().strip().replace("valkey", "redis", 1)); h = c.connection_pool.connection_kwargs["host"]; print(h, h.endswith(".betterstackdb.com") and c.flushall())'
   ```

Once the app runs on the final copy, delete `src` and `dst`, which hold both stores' passwords.

The copy script exits with an error, and says why, when something would be lost:

- **Keys it can't copy:** streams, module types and hashes whose single fields expire. Nothing is copied yet. Tell the person which ones, and what they're for. Only if they agree to leave them behind, run it again with `SKIP` set to those types, such as `SKIP="stream hash-field-expiry"`.
- **Cloud's Valkey already holds keys:** check that it's the new one before you empty it.
- **Cloud's Valkey is full or dropped keys:** it needs a larger type.
- **The stores differ:** something wrote to one of them during the copy. That's expected in a first copy while the old app runs. In the final copy it means an app, worker or job still runs on the old side or on Cloud: find it, stop it, empty Cloud's Valkey and copy again.

## 1. Choose the server

Ask what will run on it and where, unless the project already says. List the zones with `availability_zones`, get the prices of each region from `pricing` with `category` set to `Cloud` and `all` set to `true`, and list the server types of the chosen zone with `server_types`. Offer two or three types that `server_type_availabilities` lists as `available` there, each with its vCPUs, memory and monthly price, and wait for the person to pick one. Spot types (`AMS`, `ISS`) cost less but can be stopped at any time, so offer them only for work that can be interrupted. A server costs money from the moment it's created.

## 2. Create it

1. Add the person's SSH public key with `create_ssh_key` in that zone, such as the contents of `~/.ssh/id_ed25519.pub`, or a new key from `ssh-keygen`. Never send a private key.
2. Pick an image's `slug` with `images`, such as an Ubuntu release.
3. Give every server a firewall. Create one in that zone with `create_firewall`: it lets outbound traffic through, which the collector needs, and blocks everything coming from the internet. Traffic on a private network isn't blocked. Then add its rules with `create_firewall_rule`: TCP 22 for SSH, 80 and 443 for a public site, and any other port the person wants reachable from the internet, each from `0.0.0.0/0` and `::/0` unless the person asks for fewer addresses. For a server that moves from another cloud, match its old setup instead:
   - Copy its old firewall's inbound rules (on AWS, those of its security groups), with the same source addresses. If it had no firewall, open 22 and the ports it serves to the public, such as 80 and 443, never a database's, and tell the person which other ports you left closed.
   - Skip a rule whose source is a security group or a private address that moves to the same private network. If that source stays where it is, leave the rule out and ask the person which public address it will connect from.
   - When the new server takes over from a load balancer with no Cloud load balancer in front of it, open the ports the load balancer listens on to the addresses it accepts, make the server answer on those ports, and leave out the rules that only let the load balancer in. A Cloud load balancer on the server's network, with the server added as a target with `use_private_ip: true`, reaches it on the private network and needs no rule.
   - If none of these rules let you in over SSH, also open 22 to the address you connect from.
   - If the old firewall limits outbound traffic, tell the person that the new one doesn't.
4. Create the server with `create_server`, with the firewall's ID in `firewall_ids` and `observability: true` so it comes with the Better Stack collector. Ask whether Better Stack's AI Engineer may run commands on it (`ai_engineer_access`, on unless you send `false`), unless a migration guide sent you here or the plan already said. When it answers `402` with `payment`, show the person its `url` and wait for them to pay. When it answers `409` with `no_capacity`, call `server_type_availabilities` again, offer the person the nearest types it lists as `available`, never a spot type, with their prices, and create the one they pick.
5. Call `server` until the server's `status` is `running`, then check that `ssh root@<ip>` works. SSH can take a minute longer than `running`.

## 3. Check that data arrived

The collector starts about a minute after the server is `running`.

1. `server_metrics` shows the server's CPU, memory and disk.
2. The collector reports to a collector of the same name: find it with `collectors`, with `fields` `source_id` for its source, check the server is listed by `collector_hosts`, and count what its source received with `query` over the last 5 minutes: `SELECT count() FROM {{source}} WHERE dt >= {{start_time}} AND dt < {{end_time}}` with `source_type` `metrics`, then `logs`, and `start_time` `now-5m`. Don't rely on `last_data_on`, which can be 15 minutes behind.

## 4. First useful query

Read `metrics_query_help` for the source and find the CPU and memory metrics with `metrics` (such as `node_cpu_seconds_total` and `node_memory_*`), then chart the server's CPU and memory over the last hour with `render_chart`.

## Before you hand over

Give the person the server's IP address, the `ssh` command and the ports its firewall leaves open, with the addresses that can reach them. Servers and databases have no backups until you schedule them: offer daily snapshots of each server with `create_scheduled_snapshot`, each volume with `create_scheduled_volume_snapshot`, and each database with its own tool, such as `create_postgres_scheduled_snapshot`. Unless a plan says how many to keep, suggest the newest 7 of each, priced as in step 4 above, and agree who removes older ones. Snapshots stay, and are billed, after their server or database is removed. Outbound port 25 is blocked, so send e-mail through an e-mail provider. For managed databases and Kubernetes, the `create_postgres` and `create_kubernetes_cluster` tools work the same way: choose a type with its price, create, wait for `running`. With the CLI, run `betterstack kubernetes-cluster kubeconfig NAME --availability-zone ZONE --save` to add the cluster to kubectl.

Trouble with this guide, such as a step that fails, a missing tool or a step that doesn't fit the person's setup? Report it once with `submit_feedback`, or `betterstack feedback submit` with the CLI: name this guide and the step, what you did, what happened and what you expected. Then keep helping the person, and point them to hello@betterstack.com if you can't get past it.
