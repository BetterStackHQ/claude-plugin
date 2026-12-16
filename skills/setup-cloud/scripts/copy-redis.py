import os, re, sys, redis
from collections import Counter

READ = {"string": lambda p, k: p.get(k), "hash": lambda p, k: p.hgetall(k),
        "list": lambda p, k: p.lrange(k, 0, -1), "set": lambda p, k: p.smembers(k),
        "zset": lambda p, k: p.zrange(k, 0, -1, withscores=True)}
WRITE = {"string": lambda p, k, v: p.set(k, v), "hash": lambda p, k, v: p.hset(k, mapping=v),
         "list": lambda p, k, v: p.rpush(k, *v), "set": lambda p, k, v: p.sadd(k, *v),
         "zset": lambda p, k, v: p.zadd(k, dict(v))}

def connect(url, db=0):
    client = redis.Redis.from_url(url.replace("valkey", "redis", 1) if url.startswith("valkey") else url)
    client.connection_pool.connection_kwargs["db"] = db
    return client

def ask(client, keys, command):
    pipe = client.pipeline(transaction=False)
    for key in keys: command(pipe, key)
    return pipe.execute()

def field_expiry(client):
    try: client.execute_command("HPTTL", "no-such-key", "FIELDS", 1, "f")
    except redis.ResponseError as e:
        if "unknown command" in str(e).lower(): return False
        if "MOVED" not in str(e): raise  # Another primary of the cluster holds this key
    return True

def kinds(client, keys, has_field_expiry):
    found = dict(zip(keys, (t.decode() for t in ask(client, keys, lambda p, k: p.type(k)))))
    hashes = [k for k in keys if found[k] == "hash"] if has_field_expiry else []
    fields = {k: f for k, f in zip(hashes, ask(client, hashes, lambda p, k: p.hkeys(k))) if f}
    for key, times in zip(fields, ask(client, fields, lambda p, k: p.execute_command("HPTTL", k, "FIELDS", len(fields[k]), *fields[k]))):
        if any(t >= 0 for t in times or []): found[key] = "hash-field-expiry"
    return found

def read(client, found):
    keys = [k for k in found if found[k] in READ]
    values = ask(client, keys, lambda p, k: READ[found[k]](p, k))
    return {k: (found[k], v, t) for k, v, t in zip(keys, values, ask(client, keys, lambda p, k: p.pttl(k))) if t != -2}

def batches(client):
    cursor = None
    while cursor != 0:
        cursor, keys = client.scan(cursor or 0, count=500)
        if keys: yield list(dict.fromkeys(keys))

def main():
    skip = set(os.environ.get("SKIP", "").split())
    target = os.environ["DST"].strip()
    if connect(target).info("keyspace"): sys.exit("Stopped: DST already holds keys. Check that it's the Valkey on Cloud.")
    sources = os.environ["SRC"].split()
    if connect(sources[0]).info("cluster").get("cluster_enabled"):
        primaries = int(re.search(r"cluster_size\W+(\d+)", str(connect(sources[0]).execute_command("CLUSTER INFO")))[1])
        if not len(sources) == primaries == len({connect(s).execute_command("CLUSTER MYID") for s in sources}): sys.exit(f"Stopped: this is a cluster with {primaries} primaries. Put the URL of each one in SRC.")
    elif len(sources) > 1: sys.exit("Stopped: only a cluster can have several URLs in SRC. Copy separate stores into a Valkey each.")
    evicted = connect(target).info("stats")["evicted_keys"]
    databases = lambda: [(url, db) for url in sources for db in sorted(int(name[2:]) for name in connect(url).info("keyspace")) or [0]]
    copied = databases()
    stores = [(connect(url, db), connect(target, db), db) for url, db in copied]
    stuck = Counter()
    for source, _, db in stores:
        has = field_expiry(source)
        for keys in batches(source):
            for key, kind in kinds(source, keys, has).items():
                if kind not in READ and kind != "none" and kind not in skip:
                    stuck[(db, kind, key.split(b":")[0].decode("utf8", "replace")[:20] if b":" in key else "(no prefix)")] += 1
    if stuck: sys.exit("Stopped before copying anything. Can't copy:\n" + "\n".join(f"  db{d}: {n} keys of type {t}, prefix {p}" for (d, t, p), n in stuck.items()))
    for source, dest, db in stores:
        has = field_expiry(source)
        for keys in batches(source):
            found = kinds(source, keys, has)
            if set(found.values()) - READ.keys() - skip - {"none"}: sys.exit("Stopped: a key it can't copy appeared. Is something still writing to the old store?")
            pipe = dest.pipeline(transaction=False)
            for key, (kind, value, ttl) in read(source, found).items():
                pipe.delete(key)
                WRITE[kind](pipe, key, value)
                if ttl >= 0: pipe.pexpire(key, ttl)
            pipe.execute()
    if connect(target).info("stats")["evicted_keys"] != evicted: sys.exit("Stopped: the Valkey on Cloud is full and dropped keys. It needs a larger type.")
    # Read both stores again, so anything written to the old one during the copy shows up.
    same, different, skipped, seen = 0, 0, 0, {}
    for source, dest, db in stores:
        has = field_expiry(source)
        for keys in batches(source):
            found = {k: t for k, t in kinds(source, keys, has).items() if k not in seen.setdefault(db, set()) and t != "none"}
            seen[db].update(found)
            skipped += sum(t in skip for t in found.values())
            different += sum(t not in READ and t not in skip for t in found.values())
            old, new = read(source, found), read(dest, kinds(dest, list(found), False))
            for key, (kind, value, ttl) in old.items():
                kind2, value2, ttl2 = new.get(key, (None, None, -2))
                if kind2 is None and 0 <= ttl < 60000: continue
                if (kind2, value2) != (kind, value) or (ttl2 < 0) != (ttl < 0) or abs(ttl2 - ttl) > 60000: different += 1
                else: same += 1
    for db, dest in {db: dest for _, dest, db in stores}.items():
        for keys in batches(dest):
            extra = [k for k in keys if k not in seen.get(db, ())]
            different += sum(t == -1 or t > 60000 for t in ask(dest, extra, lambda p, k: p.pttl(k)))
    different += len(set(databases()) - set(copied))
    print(f"{same} keys are the same in both stores, {different} differ, {skipped} skipped")
    if different: sys.exit("Stopped: the stores differ. Something wrote to one of them during the copy.")

try: main()
except redis.RedisError as e: sys.exit("Stopped: " + type(e).__name__ + " " + str(e).split("caused error: ")[-1])
except ValueError: sys.exit("Stopped: can't read a URL in SRC or DST. In the password, write % as %25, / as %2F, # as %23, ? as %3F and @ as %40.")
