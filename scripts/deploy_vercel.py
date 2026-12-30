#!/usr/bin/env python3
"""Deploy the generated WhyVisa.com site to Vercel production (project whyvisa-com).

Uploads generated site files only, excludes build.py, data.py, scripts/, docs/,
README.md, .gitignore, Makefile. Run build.py + scripts/check.py first.
"""
import base64, hashlib, json, subprocess, pathlib, sys
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path(__file__).resolve().parent.parent
TEAM = "team_ytPYZjGiLsnM3GiHvnmDgMry"
PROJECT = "whyvisa-com"
EXCLUDE_FILES = {"build.py", "data.py", "README.md", ".gitignore", "Makefile"}
EXCLUDE_DIRS = {"scripts", "docs", "content", ".github", "__pycache__", ".git"}
files = []
for p in sorted(ROOT.rglob("*")):
    rel = p.relative_to(ROOT)
    if p.is_file() and p.name not in EXCLUDE_FILES and not (set(rel.parts) & EXCLUDE_DIRS):
        data = p.read_bytes()
        files.append((str(rel), hashlib.sha1(data).hexdigest(), len(data), data))
print(f"Deploying {len(files)} files to Vercel production ({PROJECT})…", flush=True)
def upload(item):
    rel, sha, size, data = item
    args = {"teamId": TEAM, "contentLength": size, "xVercelDigest": sha,
            "requestBody": base64.b64encode(data).decode()}
    r = subprocess.run(["/opt/hatch/bin/vercel", "call-tool", "--name", "upload_file",
                        "--arguments-json", json.dumps(args)],
                       capture_output=True, text=True, timeout=120)
    return rel, r
done = 0
with ThreadPoolExecutor(max_workers=8) as pool:
    for rel, r in pool.map(upload, files):
        done += 1
        if r.returncode != 0 or "uploaded" not in r.stdout:
            print("UPLOAD FAILED", rel, r.stdout[:400], r.stderr[:400]); sys.exit(1)
        if done % 50 == 0:
            print(f"  uploaded {done}/{len(files)}", flush=True)
refs = [{"file": rel, "sha": sha, "size": size} for rel, sha, size, _ in files]
args = {"teamId": TEAM, "forceNew": "1", "requestBody": {
    "name": PROJECT, "project": PROJECT, "target": "production",
    "files": refs, "projectSettings": {"framework": None, "buildCommand": None}}}
r = subprocess.run(["/opt/hatch/bin/vercel", "call-tool", "--name", "create_deployment",
                    "--arguments-json", json.dumps(args)],
                   capture_output=True, text=True, timeout=180)
print(r.stdout[:3000]); print("exit", r.returncode)
sys.exit(r.returncode)
