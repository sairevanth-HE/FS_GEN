#!/usr/bin/env python3
"""Run a v2 question's own platform_config.json commands on fresh copies of skeleton/ and solution/.

Usage: python3 -I verify.py [--json] <question dir>
Gates (exit 1 if any fails): solution passes every hidden and sample test; skeleton passes no
hidden test; every suite reports tests. Toolchains come from ~/toolchains/env.sh when present.
Commands run in order and keep going after a non-zero exit (flutter test exits 1 on any failure
and the report is written by the next command), so only the JUnit report decides pass/fail.
"""
import json, shutil, subprocess, sys, tempfile, xml.etree.ElementTree as ET
from pathlib import Path

ENV = Path.home() / "toolchains" / "env.sh"
JUNK = shutil.ignore_patterns("node_modules", ".venv", "vendor", "target", "bin", "obj", ".dart_tool", "build",
                              "__pycache__", "xunit*.xml", "test_output.txt")


def run(cmd, cwd, log, venv=None):
    pre = f"source {ENV} 2>/dev/null; " if ENV.exists() else ""
    if venv:  # the platform's python image allows pip install; a distro python may not (PEP 668)
        pre += f"source {venv}/bin/activate; "
    r = subprocess.run(["bash", "-c", pre + cmd], cwd=cwd, capture_output=True, text=True, timeout=1200)
    log.append(f"$ {cmd}  -> exit {r.returncode}\n{(r.stdout + r.stderr)[-1500:]}")
    return r.returncode


def make_venv(venv, version):
    """Venv on the pinned Python (uv) when available; else this interpreter, and say so."""
    if shutil.which("uv") and not subprocess.run(["uv", "venv", "-q", "--seed", "-p", version, str(venv)],
                                                 capture_output=True).returncode:
        return f"python {version} (uv)"
    subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
    return f"WARNING: python {version} not found, ran on {sys.version.split()[0]}"


def junit(path):
    """(passed, total) from a JUnit XML file; (0, 0) when it is missing or empty."""
    if not path.exists() or not path.stat().st_size:
        return 0, 0
    total = passed = 0
    for c in ET.parse(path).getroot().iter("testcase"):
        total += 1
        passed += not any(c.find(t) is not None for t in ("failure", "error", "skipped"))
    return passed, total


def verify(qdir):
    qdir = Path(qdir).resolve()
    configs = json.loads((qdir / "platform_config.json").read_text())
    results, logs, notes = {}, {}, set()
    with tempfile.TemporaryDirectory() as tmp:
        for tree in ("skeleton", "solution"):
            dst = Path(tmp) / tree
            shutil.copytree(qdir / tree, dst, ignore=JUNK)
            projects = [p for p in dst.iterdir() if p.is_dir()]
            if len(projects) != 1:
                sys.exit(f"{tree}/ must hold exactly one project folder, found {sorted(p.name for p in projects)}")
            project = projects[0]
            for c in configs:
                cfg, half = c["config"], c["config_type"].lower()
                src, log = project / cfg["source"], logs.setdefault(f"{tree}/{half}", [])
                venv = None
                if cfg.get("base") == "python":
                    venv = Path(tmp) / f"venv-{tree}-{half}"
                    notes.add(make_venv(venv, c["environment"].split("@")[-1]))
                for cmd in cfg["build"]["commands"]:
                    run(cmd, src, log, venv)
                for suite in ("tests", "sample_tests"):
                    report = src / cfg["evaluate"]["xmlpath"]
                    report.unlink(missing_ok=True)
                    for cmd in cfg["evaluate"][suite]:
                        run(cmd, src, log, venv)
                    results[f"{tree}/{half}/{suite}"] = junit(report)
    gates = []
    for half in sorted({c["config_type"].lower() for c in configs}):
        for suite in ("tests", "sample_tests"):
            p, t = results[f"solution/{half}/{suite}"]
            gates.append((f"solution {half} {suite}: {p}/{t} pass", t > 0 and p == t))
        p, t = results[f"skeleton/{half}/tests"]
        gates.append((f"skeleton {half} hidden: {p}/{t} pass", t > 0 and p == 0))
    return {"question": qdir.name, "results": results, "gates": gates, "ok": all(ok for _, ok in gates),
            "notes": sorted(notes), "logs": logs}


if __name__ == "__main__":
    out = verify(next(a for a in sys.argv[1:] if a != "--json"))
    if "--json" in sys.argv:
        print(json.dumps({k: v for k, v in out.items() if k != "logs"}, indent=1))
    else:
        print(out["question"], "PASS" if out["ok"] else "FAIL", *out["notes"])
        for g, ok in out["gates"]:
            print(("  ok   " if ok else "  FAIL ") + g)
        if not out["ok"]:
            for k, v in out["logs"].items():
                print(f"--- {k}\n" + "\n".join(v)[-4000:])
    sys.exit(0 if out["ok"] else 1)
