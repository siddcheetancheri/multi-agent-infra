import os, sys, json, yaml, httpx, typer, signal, subprocess, time, uuid
from typing import Optional, Dict, Tuple
from pathlib import Path

app = typer.Typer(help="Mini agent runner / registry / compose")

# ---------------- Base commands ----------------

@app.command()
def run(spec_path: str, port: Optional[int] = None, host: str = "0.0.0.0", reload: bool = True):
    """Start an agent process from AgentSpec.yaml using uvicorn."""
    with open(spec_path, "r") as f:
        spec = yaml.safe_load(f)
    entry = spec.get("entry")
    if not entry:
        typer.secho("Spec missing 'entry'", fg=typer.colors.RED); raise typer.Exit(2)
    port = port or int(spec.get("port", 8000))
    args = [sys.executable, "-m", "uvicorn", entry, "--host", host, "--port", str(port)]
    if reload: args.append("--reload")
    os.execvp(args[0], args)

@app.command()
def health(url: str):
    """GET /health for a running agent"""
    r = httpx.get(url.rstrip("/") + "/health", timeout=5)
    typer.echo(r.json())

@app.command()
def metadata(url: str):
    """GET /metadata for a running agent"""
    r = httpx.get(url.rstrip("/") + "/metadata", timeout=5)
    typer.echo(json.dumps(r.json(), indent=2))

@app.command()
def invoke(url: str, payload: str):
    """POST /run with {"input": ...}. payload can be raw JSON or @path/to/file.json"""
    data = json.load(open(payload[1:])) if payload.startswith("@") else json.loads(payload)
    r = httpx.post(url.rstrip("/") + "/run", json={"input": data}, timeout=30)
    r.raise_for_status()
    typer.echo(json.dumps(r.json(), indent=2))

# ---------------- Registry ----------------

REG = Path.home()/".mai"/"registry.json"
def _load_reg() -> Dict[str, dict]:
    return json.loads(REG.read_text()) if REG.exists() else {}

@app.command("registry-add")
def registry_add(name: str, version: str, url: str):
    """Add or update a registry entry in ~/.mai/registry.json"""
    REG.parent.mkdir(parents=True, exist_ok=True)
    reg = _load_reg(); reg[f"{name}:{version}"] = {"url": url}
    REG.write_text(json.dumps(reg, indent=2))
    typer.echo(f"Registered {name}:{version} -> {url}")

@app.command("registry-list")
def registry_list():
    """List registry entries"""
    typer.echo(REG.read_text() if REG.exists() else "{}")

@app.command("registry-rm")
def registry_rm(name: str, version: str):
    """Remove a registry entry"""
    if not REG.exists(): typer.echo("No registry found"); return
    reg = _load_reg(); reg.pop(f"{name}:{version}", None)
    REG.write_text(json.dumps(reg, indent=2))
    typer.echo(f"Removed {name}:{version}")

# ---------------- Compose (up/down) ----------------

SESS_DIR = Path.home()/".mai"/"sessions"

def _scan_specs(scan_root: Path) -> Dict[Tuple[str,str], Path]:
    """Find AgentSpec.yaml files and index by (name, version)."""
    specs = {}
    for p in scan_root.rglob("AgentSpec.yaml"):
        try:
            d = yaml.safe_load(p.read_text())
            key = (d["name"], str(d.get("version","0.1.0")))
            specs[key] = p
        except Exception:
            pass
    return specs

def _start_agent_from_spec(spec_path: Path, extra_env: Dict[str,str]|None=None) -> Tuple[subprocess.Popen, str]:
    spec = yaml.safe_load(spec_path.read_text())
    entry = spec["entry"]; port = int(spec.get("port", 0) or 0)
    if not port: raise RuntimeError(f"Port missing in {spec_path}")
    env = os.environ.copy()
    if extra_env: env.update({k:str(v) for k,v in extra_env.items()})
    args = [sys.executable, "-m", "uvicorn", entry, "--host", "127.0.0.1", "--port", str(port)]
    proc = subprocess.Popen(args, env=env)
    url = f"http://127.0.0.1:{port}"
    return proc, url

def _wait_healthy(url: str, timeout=20):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(url.rstrip("/") + "/health", timeout=2)
            if r.status_code == 200 and r.json().get("ok"):
                return
        except Exception:
            pass
        time.sleep(0.5)
    raise RuntimeError(f"Agent not healthy: {url}")

def _merge_env(acc: Dict[str,str], node: dict):
    if "env" in node and isinstance(node["env"], dict):
        acc.update({k:str(v) for k,v in node["env"].items()})

@app.command("compose-up")
def compose_up(graph_path: str, scan_dir: str = ".", session: Optional[str]=None):
    """
    Start agents referenced by name:version in the graph, wait for health,
    record PIDs in ~/.mai/sessions/<id>.json, and print the session id.
    Reuses already-running agents from the registry if healthy.
    """
    SESS_DIR.mkdir(parents=True, exist_ok=True)
    with open(graph_path, "r") as f:
        graph = yaml.safe_load(f)
    nodes = graph.get("nodes", [])
    reg = _load_reg()
    specs = _scan_specs(Path(scan_dir))

    # collect required agents and env (merged per agent)
    needed: Dict[str, dict] = {}  # "name:ver" -> {"env":{}}
    for n in nodes:
        agent = n.get("agent")
        if not agent: continue
        needed.setdefault(agent, {"env":{}})
        _merge_env(needed[agent]["env"], n)

    started: Dict[str, dict] = {}
    for namever, meta in needed.items():
        url = reg.get(namever, {}).get("url")
        # reuse if already healthy
        if url:
            try:
                _wait_healthy(url, timeout=5)
                started[namever] = {"pid": None, "url": url}
                continue
            except Exception:
                pass
        # start from AgentSpec
        name, ver = namever.split(":")
        spec_path = specs.get((name, ver))
        if not spec_path:
            raise RuntimeError(f"No AgentSpec.yaml for {namever} under {scan_dir}.")
        proc, url = _start_agent_from_spec(spec_path, meta["env"])
        _wait_healthy(url, timeout=20)
        reg[namever] = {"url": url}
        started[namever] = {"pid": proc.pid, "url": url}

    # persist session + registry
    sid = session or f"{graph.get('name','graph')}-{uuid.uuid4().hex[:6]}"
    (SESS_DIR/f"{sid}.json").write_text(json.dumps({"started": started}, indent=2))
    REG.parent.mkdir(parents=True, exist_ok=True); REG.write_text(json.dumps(reg, indent=2))

    typer.echo(f"compose-up OK. session={sid}")
    for k,v in started.items():
        typer.echo(f"  {k} -> {v['url']} (pid={v['pid']})")

@app.command("compose-down")
def compose_down(session: str):
    """Stop all processes started in a compose-up session and remove the session file."""
    sess_path = SESS_DIR/f"{session}.json"
    if not sess_path.exists():
        typer.secho("No such session", fg=typer.colors.RED); raise typer.Exit(2)
    data = json.loads(sess_path.read_text())
    for _, info in data.get("started", {}).items():
        pid = info.get("pid")
        if not pid:  # we didn't start it (was reused)
            continue
        try:
            os.kill(pid, signal.SIGTERM)
        except Exception:
            pass
    sess_path.unlink(missing_ok=True)
    typer.echo("compose-down OK.")

# ---------------- Runs (SQLite) ----------------
@app.command("runs-list")
def runs_list(db: str = "orchestrator/runs.db"):
    "List workflow_ids with first/last timestamps"
    import sqlite3, datetime
    con = sqlite3.connect(db)
    q = """
    SELECT workflow_id, MIN(ts) AS first_ts, MAX(ts) AS last_ts, COUNT(*) AS events
    FROM node_logs GROUP BY workflow_id ORDER BY last_ts DESC
    """
    for wf, first, last, n in con.execute(q):
        print(f"{wf}  events={n}  first={datetime.datetime.fromtimestamp(first)}  last={datetime.datetime.fromtimestamp(last)}")

@app.command("runs-show")
def runs_show(workflow_id: str, db: str = "orchestrator/runs.db"):
    "Show events for a workflow_id"
    import sqlite3, json, datetime
    con = sqlite3.connect(db)
    q = "SELECT node_id, event, ts, data FROM node_logs WHERE workflow_id=? ORDER BY ts"
    rows = con.execute(q, (workflow_id,)).fetchall()
    if not rows:
        print("No rows for", workflow_id); raise SystemExit(1)
    for node, ev, ts, data in rows:
        t = datetime.datetime.fromtimestamp(ts).isoformat(timespec="seconds")
        print(f"[{t}] {node:<8} {ev:<5} {json.loads(data)}")
        
if __name__ == "__main__":
    app()