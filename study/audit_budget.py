"""Persist reservations before each inference step, including retries and branches."""
from contextlib import closing
import json
import sqlite3

from audit_models import DOLLAR
from evidence import require


class Exhausted(Exception):
    pass


class Ledger:
    def __init__(self, path, total=500*DOLLAR):
        self.path = path
        require(type(total) is int and 0 < total <= 500*DOLLAR, "Invalid ceiling")
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS limits (scope TEXT PRIMARY KEY, cap INTEGER NOT NULL)")
            db.execute("""CREATE TABLE IF NOT EXISTS costs (id INTEGER PRIMARY KEY, bucket TEXT,
                       trajectory TEXT, reserved INTEGER, actual INTEGER)""")
            db.execute("""CREATE TABLE IF NOT EXISTS simulated_calls (
                       trajectory TEXT, step INTEGER, ticket INTEGER UNIQUE,
                       request_hash TEXT NOT NULL, response TEXT,
                       PRIMARY KEY (trajectory, step))""")
            self.limit(db, "all", total)

    @staticmethod
    def limit(db, scope, cap):
        require(type(cap) is int and cap > 0, "Invalid limit")
        db.execute("INSERT OR IGNORE INTO limits VALUES (?, ?)", (scope, cap))
        require(db.execute("SELECT cap FROM limits WHERE scope=?", (scope,)).fetchone()[0] == cap,
                "Cannot change existing limit")

    def pending_extra(self, db, trajectory):
        require(not db.execute("SELECT 1 FROM costs WHERE actual IS NULL LIMIT 1").fetchone(),
                "Unsettled paid request. Reconcile before further calls.")
        return 0

    def reserve(self, bucket, bucket_cap, trajectory, run_cap, amount, *, simulated=None, recorded=False,
                authorized=None, final_buffer=0, exposure=None):
        require(type(amount) is int and amount > 0, "Invalid reservation")
        require(type(final_buffer) is int and final_buffer >= 0, "Invalid decision buffer")
        if authorized is not None:
            require(simulated is None and type(authorized) is int and 0 < authorized <= 500*DOLLAR,
                    "Invalid cumulative authorization")
            require(type(exposure) is int and exposure >= amount, "Invalid worst-case cost")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            extra = self.pending_extra(db, trajectory) if authorized is not None else 0
            self.limit(db, "bucket/"+bucket, bucket_cap)
            self.limit(db, "run/"+trajectory, run_cap)
            if simulated is not None:
                step, request_hash = simulated
                row = db.execute("""SELECT ticket, request_hash, bucket, reserved, response, actual
                                    FROM simulated_calls JOIN costs ON costs.id=ticket
                                    WHERE simulated_calls.trajectory=? AND step=?""",
                                 (trajectory, step)).fetchone()
                if row:
                    ticket, previous, category, reserved, response, actual = row
                    require((previous, category, reserved) == (request_hash, bucket, amount),
                            "Cannot reuse a reservation for a different request")
                    require((actual is None) == (response is None), "Incomplete simulated receipt")
                    require(not recorded or response is not None, "Turn has no settled receipt")
                    return ticket, json.loads(response) if response else None, actual
                require(not recorded, "Missing reservation for a saved turn")
            for scope, where, params in (("all","1",()), ("bucket/"+bucket,"bucket=?",(bucket,)),
                                         ("run/"+trajectory,"trajectory=?",(trajectory,))):
                cap, = db.execute("SELECT cap FROM limits WHERE scope=?", (scope,)).fetchone()
                used, = db.execute("SELECT COALESCE(SUM(COALESCE(actual,reserved)),0) FROM costs WHERE "
                                   + where, params).fetchone()
                if scope == "all" and authorized is not None and used + extra + exposure > min(cap, authorized):
                    raise Exhausted("authorization")
                if used + amount + final_buffer > cap:
                    raise Exhausted(scope)
            ticket = db.execute("INSERT INTO costs(bucket,trajectory,reserved) VALUES(?,?,?)",
                                (bucket, trajectory, amount)).lastrowid
            if simulated is None:
                return ticket
            db.execute("INSERT INTO simulated_calls VALUES(?,?,?,?,NULL)",
                       (trajectory, step, ticket, request_hash))
            return ticket, None, None

    def settle(self, ticket, actual, *, simulated_response=None):
        require(type(actual) is int and actual >= 0, "Invalid charge")
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("UPDATE costs SET actual=? WHERE id=? AND actual IS NULL AND reserved>=?",
                                (actual, ticket, actual))
            require(cursor.rowcount == 1, "Missing, duplicate or over-limit charge")
            if simulated_response is not None:
                cursor = db.execute("UPDATE simulated_calls SET response=? WHERE ticket=?",
                                    (json.dumps(simulated_response, allow_nan=False), ticket))
                require(cursor.rowcount == 1, "Missing simulated request")

    def totals(self):
        with closing(sqlite3.connect(self.path)) as db:
            return dict(db.execute("SELECT bucket, SUM(COALESCE(actual,reserved)) FROM costs GROUP BY bucket"))
