import json, sqlite3, time, os
from temporalio import activity

DB_PATH = os.getenv("RUNS_DB", "orchestrator/runs.db")

def _ensure():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.execute("""
    CREATE TABLE IF NOT EXISTS node_logs(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        workflow_id TEXT,
        node_id TEXT,
        event TEXT,             -- start|end|error
        ts REAL,                -- unix seconds
        data TEXT               -- JSON blob
    )""")
    con.commit()
    return con

@activity.defn(name="log_node_event")
def log_node_event(entry: dict) -> None:
    """
    entry = {"workflow_id": str, "node_id": str, "event": "start|end|error", "data": {...}?}
    """
    con = _ensure()
    con.execute(
        "INSERT INTO node_logs(workflow_id,node_id,event,ts,data) VALUES(?,?,?,?,?)",
        (entry.get("workflow_id"), entry.get("node_id"), entry.get("event"),
         time.time(), json.dumps(entry.get("data", {})))
    )
    con.commit()
    con.close()