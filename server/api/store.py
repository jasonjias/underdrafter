"""SQLite store — the ONLY server-side state: accounts, maps, tiers, usage.

One file (env UD_DB_PATH, default server/data/underdrafter.db). Maps carry
field geometry + names + the source content hash — never filled values. No
document and no fill data ever touches this database; fill_counts holds
bare integers per month.
"""
import json
import os
import pathlib
import sqlite3
import time
import uuid

DEFAULT_PATH = str(
    pathlib.Path(__file__).resolve().parent.parent / "data" / "underdrafter.db"
)

SCHEMA = """
create table if not exists users(
  id text primary key,
  email text not null,
  name text,
  created_at integer not null
);
create table if not exists subscriptions(
  user_id text primary key references users(id) on delete cascade,
  stripe_customer_id text unique,
  tier text not null default 'free',
  status text not null default 'inactive',
  period_end integer,
  updated_at integer not null
);
create table if not exists maps(
  id text primary key,
  user_id text not null references users(id) on delete cascade,
  name text not null,
  version integer not null default 1,
  source_hash text not null,
  spec text not null,
  created_at integer not null,
  updated_at integer not null
);
create index if not exists maps_by_user on maps(user_id);
create table if not exists fill_counts(
  user_id text not null,
  month text not null,
  fills integer not null default 0,
  primary key(user_id, month)
);
"""


def _connect() -> sqlite3.Connection:
    path = os.environ.get("UD_DB_PATH", DEFAULT_PATH)
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("pragma journal_mode=wal")
    conn.execute("pragma foreign_keys=on")
    conn.executescript(SCHEMA)
    return conn


def _now() -> int:
    return int(time.time())


def current_month() -> str:
    return time.strftime("%Y-%m", time.gmtime())


def ensure_user(claims: dict) -> dict:
    """Upsert from verified token claims; returns the user row as a dict."""
    with _connect() as c:
        c.execute(
            "insert into users(id, email, name, created_at) values(?,?,?,?) "
            "on conflict(id) do update set email=excluded.email, name=excluded.name",
            (claims["sub"], claims.get("email", ""), claims.get("name"), _now()),
        )
        c.execute(
            "insert or ignore into subscriptions(user_id, updated_at) values(?,?)",
            (claims["sub"], _now()),
        )
        row = c.execute("select * from users where id=?", (claims["sub"],)).fetchone()
    return dict(row)


def get_tier(user_id: str) -> str:
    with _connect() as c:
        row = c.execute(
            "select tier from subscriptions where user_id=?", (user_id,)
        ).fetchone()
    return row["tier"] if row else "free"


def get_subscription(user_id: str) -> dict | None:
    with _connect() as c:
        row = c.execute(
            "select * from subscriptions where user_id=?", (user_id,)
        ).fetchone()
    return dict(row) if row else None


def set_customer(user_id: str, stripe_customer_id: str) -> None:
    with _connect() as c:
        c.execute(
            "insert into subscriptions(user_id, stripe_customer_id, updated_at) values(?,?,?) "
            "on conflict(user_id) do update set stripe_customer_id=excluded.stripe_customer_id, "
            "updated_at=excluded.updated_at",
            (user_id, stripe_customer_id, _now()),
        )


def user_by_customer(stripe_customer_id: str) -> str | None:
    with _connect() as c:
        row = c.execute(
            "select user_id from subscriptions where stripe_customer_id=?",
            (stripe_customer_id,),
        ).fetchone()
    return row["user_id"] if row else None


def set_subscription(user_id: str, *, tier: str, status: str,
                     stripe_customer_id: str | None = None,
                     period_end: int | None = None) -> None:
    with _connect() as c:
        c.execute(
            "insert into subscriptions(user_id, stripe_customer_id, tier, status, period_end, updated_at) "
            "values(?,?,?,?,?,?) on conflict(user_id) do update set "
            "stripe_customer_id=coalesce(excluded.stripe_customer_id, stripe_customer_id), "
            "tier=excluded.tier, status=excluded.status, "
            "period_end=excluded.period_end, updated_at=excluded.updated_at",
            (user_id, stripe_customer_id, tier, status, period_end, _now()),
        )


def _map_row(row: sqlite3.Row, with_spec: bool = False) -> dict:
    d = {
        "id": row["id"], "name": row["name"], "version": row["version"],
        "source_hash": row["source_hash"],
        "created_at": row["created_at"], "updated_at": row["updated_at"],
    }
    if with_spec:
        d["spec"] = json.loads(row["spec"])
    return d


def list_maps(user_id: str) -> list[dict]:
    with _connect() as c:
        rows = c.execute(
            "select * from maps where user_id=? order by updated_at desc", (user_id,)
        ).fetchall()
    return [_map_row(r) for r in rows]


def count_maps(user_id: str) -> int:
    with _connect() as c:
        return c.execute(
            "select count(*) as n from maps where user_id=?", (user_id,)
        ).fetchone()["n"]


def create_map(user_id: str, name: str, spec: dict) -> dict:
    mid = str(uuid.uuid4())
    now = _now()
    with _connect() as c:
        c.execute(
            "insert into maps(id, user_id, name, version, source_hash, spec, created_at, updated_at) "
            "values(?,?,?,?,?,?,?,?)",
            (mid, user_id, name, 1, spec.get("source_hash", ""),
             json.dumps(spec), now, now),
        )
        row = c.execute("select * from maps where id=?", (mid,)).fetchone()
    return _map_row(row, with_spec=True)


def get_map(user_id: str, map_id: str, with_spec: bool = True) -> dict | None:
    with _connect() as c:
        row = c.execute(
            "select * from maps where id=? and user_id=?", (map_id, user_id)
        ).fetchone()
    return _map_row(row, with_spec=with_spec) if row else None


def update_map(user_id: str, map_id: str, *, name: str | None = None,
               spec: dict | None = None) -> dict | None:
    with _connect() as c:
        row = c.execute(
            "select * from maps where id=? and user_id=?", (map_id, user_id)
        ).fetchone()
        if not row:
            return None
        new_name = name if name is not None else row["name"]
        if spec is not None:
            new_spec = json.dumps(spec)
            new_hash = spec.get("source_hash", row["source_hash"])
            new_version = row["version"] + 1
        else:
            new_spec, new_hash, new_version = row["spec"], row["source_hash"], row["version"]
        c.execute(
            "update maps set name=?, version=?, source_hash=?, spec=?, updated_at=? where id=?",
            (new_name, new_version, new_hash, new_spec, _now(), map_id),
        )
        row = c.execute("select * from maps where id=?", (map_id,)).fetchone()
    return _map_row(row, with_spec=True)


def delete_map(user_id: str, map_id: str) -> bool:
    with _connect() as c:
        cur = c.execute(
            "delete from maps where id=? and user_id=?", (map_id, user_id)
        )
    return cur.rowcount > 0


def fill_count(user_id: str, month: str) -> int:
    with _connect() as c:
        row = c.execute(
            "select fills from fill_counts where user_id=? and month=?",
            (user_id, month),
        ).fetchone()
    return row["fills"] if row else 0


def bump_fills(user_id: str, month: str) -> None:
    with _connect() as c:
        c.execute(
            "insert into fill_counts(user_id, month, fills) values(?,?,1) "
            "on conflict(user_id, month) do update set fills=fills+1",
            (user_id, month),
        )
