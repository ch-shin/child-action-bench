#!/usr/bin/env python3
"""Minimal Lambda Cloud lifecycle & sync helper for ChildPlay (keeps persistent NFS storage across server shutdowns)."""

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API_BASE = "https://cloud.lambdalabs.com/api/v1/"
DEFAULT_REGION = "us-east-1"
DEFAULT_INSTANCE_TYPE = "gpu_1x_a10"
DEFAULT_FS_NAME = "neurips2025"
DEFAULT_SSH_KEY_NAME = "uma-rebuttal-della"
DEFAULT_SSH_PRIVKEY = Path.home() / ".ssh/id_ed25519_lambda"
DEFAULT_INSTANCE_NAME = "childplay-dev"
STATE_FILE = Path.home() / ".cache/childplay_lambda_state.json"
REMOTE_ROOT = "/lambda/nfs/neurips2025/childplay"


def api(method: str, endpoint: str, payload: dict | None = None):
    key = os.environ.get("LAMBDA_API_KEY")
    if not key:
        sys.exit("LAMBDA_API_KEY is not set in environment.")
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {
        "Authorization": f"Bearer {key}",
        "User-Agent": "curl/8.5.0",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(API_BASE + endpoint, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())["data"]
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        sys.exit(f"Lambda API {method} {endpoint} failed ({e.code}): {body}")


def find_running(name: str | None = None):
    insts = api("GET", "instances")
    if name:
        insts = [i for i in insts if i.get("name") == name]
    return insts


def wait_ssh(ip: str, timeout: int = 240):
    t0 = time.time()
    while time.time() - t0 < timeout:
        res = subprocess.run(
            [
                "ssh", "-i", str(DEFAULT_SSH_PRIVKEY),
                "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
                "-o", "ConnectTimeout=5", "-o", "BatchMode=yes",
                f"ubuntu@{ip}", "echo READY",
            ],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
        )
        if res.returncode == 0 and "READY" in res.stdout:
            return True
        time.sleep(5)
    return False


def cmd_status(_args):
    insts = api("GET", "instances")
    print("=== INSTANCES ===")
    if not insts:
        print("  (none running — $0/hr)")
    for i in insts:
        print(f"  {i['id']} | {i.get('name')} | {i['instance_type']['name']} | {i['region']['name']} | {i['status']} | ip={i.get('ip')}")
    print("=== PERSISTENT FILESYSTEMS ===")
    for fs in api("GET", "file-systems"):
        gb = (fs.get("bytes_used") or 0) / (1024 ** 3)
        print(f"  {fs['name']} | {fs['region']['name']} | {fs['mount_point']} | in_use={fs['is_in_use']} | {gb:.2f} GB (~${gb*0.20:.2f}/mo)")


def cmd_up(args):
    existing = find_running(args.name)
    if existing:
        inst = existing[0]
        print(f"Already running: {inst['id']} ip={inst.get('ip')} status={inst.get('status')}")
        return
    payload = {
        "region_name": args.region,
        "instance_type_name": args.instance_type,
        "ssh_key_names": [args.ssh_key],
        "file_system_names": [args.fs],
        "quantity": 1,
        "name": args.name,
    }
    print(f"Launching {args.instance_type} in {args.region} with filesystem '{args.fs}'...")
    res = api("POST", "instance-operations/launch", payload)
    inst_id = res["instance_ids"][0]
    launched_at = time.time()
    print(f"Launched instance_id={inst_id}. Waiting for active IP + SSH...")
    ip = None
    for _ in range(90):
        info = api("GET", f"instances/{inst_id}")
        status = info.get("status")
        ip = info.get("ip")
        if status == "active" and ip:
            break
        time.sleep(5)
    if not ip:
        sys.exit(f"Timed out waiting for IP on {inst_id}")
    print(f"Active at ip={ip}. Waiting for SSH...")
    if not wait_ssh(ip):
        sys.exit(f"SSH did not come up on {ip}")
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps({
        "id": inst_id, "ip": ip, "name": args.name, "instance_type": args.instance_type,
        "region": args.region, "fs": args.fs, "launched_at": launched_at,
    }, indent=2) + "\n")
    # Run lightweight per-boot setup if already bootstrapped on NFS
    subprocess.run(
        [
            "ssh", "-i", str(DEFAULT_SSH_PRIVKEY),
            "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
            f"ubuntu@{ip}",
            f"if [ -x {REMOTE_ROOT}/bootstrap_node.sh ]; then {REMOTE_ROOT}/bootstrap_node.sh; else echo 'NFS ready at /lambda/nfs/{args.fs}'; fi",
        ],
        check=False,
    )
    print(f"READY: ssh -i {DEFAULT_SSH_PRIVKEY} ubuntu@{ip}")


def cmd_down(args):
    insts = find_running(args.name)
    if not insts:
        print("No running instances matching", args.name)
        return
    ids = [i["id"] for i in insts]
    api("POST", "instance-operations/terminate", {"instance_ids": ids})
    print(f"Terminated {ids} (persistent filesystem '{DEFAULT_FS_NAME}' preserved).")
    if STATE_FILE.exists():
        st = json.loads(STATE_FILE.read_text())
        mins = (time.time() - st.get("launched_at", time.time())) / 60.0
        print(f"Session runtime: {mins:.1f} min (est. ~${mins/60.0 * 1.29:.2f} at $1.29/hr)")
        STATE_FILE.unlink(missing_ok=True)


def get_ip(name: str) -> str:
    insts = find_running(name)
    if not insts or not insts[0].get("ip"):
        sys.exit(f"No active instance named '{name}'. Run 'lambda_dev.py up' first.")
    return insts[0]["ip"]


def cmd_ip(args):
    print(get_ip(args.name))


def _ssh_opts():
    return [
        "-i", str(DEFAULT_SSH_PRIVKEY),
        "-o", "StrictHostKeyChecking=no",
        "-o", "UserKnownHostsFile=/dev/null",
    ]


def cmd_ssh(args):
    ip = get_ip(args.name)
    os.execvp("ssh", ["ssh", *_ssh_opts(), f"ubuntu@{ip}"])


def cmd_run(args):
    ip = get_ip(args.name)
    remote_cmd = " ".join(args.command)
    prefix = f"{REMOTE_ROOT}/run_unreal.sh " if args.unreal else ""
    res = subprocess.run(["ssh", *_ssh_opts(), f"ubuntu@{ip}", f"{prefix}{remote_cmd}"])
    sys.exit(res.returncode)


def cmd_sync_up(args):
    ip = get_ip(args.name)
    src = Path(args.local).resolve()
    dst = f"ubuntu@{ip}:{REMOTE_ROOT}/{args.remote_subdir}/pilot/unreal/"
    cmd = [
        "rsync", "-az", "--info=stats1",
        "--exclude", "benchmark_data/", "--exclude", "Saved/",
        "--exclude", "Intermediate/", "--exclude", "Binaries/",
        "--exclude", "DerivedDataCache/", "--exclude", "results/",
        "--exclude", "eval*/", "--exclude", "runs*/",
        "--exclude", "*.mp4", "--exclude", "*.zip",
        "-e", "ssh " + " ".join(_ssh_opts()),
        f"{src}/", dst,
    ]
    subprocess.run(cmd, check=True)


def cmd_sync_down(args):
    ip = get_ip(args.name)
    dst = Path(args.local).resolve()
    src = f"ubuntu@{ip}:{REMOTE_ROOT}/{args.remote_subdir}/pilot/unreal/results/"
    (dst / "results").mkdir(parents=True, exist_ok=True)
    cmd = [
        "rsync", "-az", "--info=stats1",
        "-e", "ssh " + " ".join(_ssh_opts()),
        src, f"{dst}/results/",
    ]
    subprocess.run(cmd, check=True)


def main():
    default_local = str(Path(__file__).resolve().parent)
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")

    up = sub.add_parser("up")
    up.add_argument("--name", default=DEFAULT_INSTANCE_NAME)
    up.add_argument("--region", default=DEFAULT_REGION)
    up.add_argument("--instance-type", default=DEFAULT_INSTANCE_TYPE)
    up.add_argument("--fs", default=DEFAULT_FS_NAME)
    up.add_argument("--ssh-key", default=DEFAULT_SSH_KEY_NAME)

    dn = sub.add_parser("down")
    dn.add_argument("--name", default=DEFAULT_INSTANCE_NAME)

    ip = sub.add_parser("ip")
    ip.add_argument("--name", default=DEFAULT_INSTANCE_NAME)

    sh = sub.add_parser("ssh")
    sh.add_argument("--name", default=DEFAULT_INSTANCE_NAME)

    rn = sub.add_parser("run")
    rn.add_argument("--name", default=DEFAULT_INSTANCE_NAME)
    rn.add_argument("--no-unreal", dest="unreal", action="store_false", default=True)
    rn.add_argument("command", nargs=argparse.REMAINDER)

    su = sub.add_parser("sync-up")
    su.add_argument("--name", default=DEFAULT_INSTANCE_NAME)
    su.add_argument("--local", default=default_local)
    su.add_argument("--remote-subdir", default="v3-natural-sit")

    sd = sub.add_parser("sync-down")
    sd.add_argument("--name", default=DEFAULT_INSTANCE_NAME)
    sd.add_argument("--local", default=default_local)
    sd.add_argument("--remote-subdir", default="v3-natural-sit")

    args = p.parse_args()
    {
        "status": cmd_status, "up": cmd_up, "down": cmd_down, "ip": cmd_ip,
        "ssh": cmd_ssh, "run": cmd_run, "sync-up": cmd_sync_up, "sync-down": cmd_sync_down,
    }[args.cmd](args)


if __name__ == "__main__":
    main()
