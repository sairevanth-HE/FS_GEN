#!/usr/bin/env python3
"""Fingerprint full-stack questions: stack, format (v1/v2), pinned versions, drift from fs-gen.

Usage: python3 -I detect.py [--json] <question dir | project dir | .zip>...
       python3 -I detect.py --self-test
Current pins are read from the fs-gen stack files' fenced blocks, so they live in one place only.
"""
import json, re, sys, tempfile, zipfile
from pathlib import Path

FSGEN = Path(__file__).resolve().parents[2] / "fs-gen" / "stacks"
SKIP = {"node_modules", ".venv", "venv", "vendor", "target", "bin", "obj", "build", ".dart_tool", "__pycache__", "dist", ".git"}
MANIFESTS = ("package.json", "requirements.txt", "pom.xml", "go.mod", "composer.json", "Gemfile", "pubspec.yaml")
SQL_BACKENDS = ("fastapi", "nodejs", "django", "flask")

# v1 slug -> (v2 target slug, action). Missing = no current stack to move to.
TARGETS = {
    "reactjs-fastapi-sqlite3": ("reactjs-fastapi", "port"),
    "reactjs-nodejs-sqlite3": ("reactjs-nodejs", "port"),
    "reactjs-springboot": ("reactjs-springboot", "port"),
    "fastapi-sqlite3": ("reactjs-fastapi", "port + new frontend"),
    "nodejs-sqlite3": ("reactjs-nodejs", "port + new frontend"),
    "springboot": ("reactjs-springboot", "port + new frontend"),
    "go": ("reactjs-go", "port + new frontend, mux/GORM/MySQL -> stdlib"),
}


def parse(text, kind):
    """Return {dependency: version} for one manifest of the given kind."""
    deps = {}
    if kind in ("package.json", "composer.json"):
        try:
            d = json.loads(text)
        except ValueError:
            return deps
        for k in ("dependencies", "devDependencies", "require", "require-dev"):
            deps.update(d.get(k) or {})
    elif kind == "requirements.txt":
        for m in re.finditer(r"(?m)^\s*([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?\s*(?:==|>=|~=)\s*([^\s;#,]+)", text):
            deps[m.group(1).lower()] = m.group(2)
    elif kind == "pom.xml":
        p = re.search(r"<parent>.*?<artifactId>([^<]+)</artifactId>\s*<version>([^<]+)</version>", text, re.S)
        if p:
            deps[p.group(1)] = p.group(2)
        for m in re.finditer(r"<dependency>(.*?)</dependency>", text, re.S):
            a = re.search(r"<artifactId>([^<]+)</artifactId>", m.group(1))
            v = re.search(r"<version>([^<]+)</version>", m.group(1))
            if a:
                deps[a.group(1)] = v.group(1) if v else "(managed)"
        j = re.search(r"<java.version>([^<]+)</java.version>", text)
        if j:
            deps["java"] = j.group(1)
    elif kind == "go.mod":
        g = re.search(r"(?m)^go\s+(\S+)", text)
        if g:
            deps["go"] = g.group(1)
        for m in re.finditer(r"(?m)^\s*(?:require\s+)?([\w.\-]+\.[\w.\-]+/\S+)\s+(v\S+)", text):
            deps[m.group(1)] = m.group(2)
    elif kind == "Gemfile":
        for m in re.finditer(r"""(?m)^\s*gem\s+["']([^"']+)["'](?:\s*,\s*["']([^"']+)["'])?""", text):
            deps[m.group(1)] = m.group(2) or "(any)"
    elif kind == "csproj":
        t = re.search(r"<TargetFramework>([^<]+)</TargetFramework>", text)
        if t:
            deps["TargetFramework"] = t.group(1)
        for m in re.finditer(r'<PackageReference\s+Include="([^"]+)"\s+Version="([^"]+)"', text):
            deps[m.group(1)] = m.group(2)
    elif kind == "pubspec.yaml":
        section = None
        for line in text.splitlines():
            top = re.match(r"^(\w+):", line)
            if top:
                section = top.group(1)
                continue
            m = re.match(r"^  (\w+):\s*(\S+)\s*$", line)
            if m and section in ("environment", "dependencies", "dev_dependencies"):
                deps[m.group(1)] = m.group(2)
            elif re.match(r"^  (\w+):\s*$", line) and section == "dependencies":
                deps[line.strip(" :")] = "(sdk)"
    return deps


def sniff(block):
    """Guess the manifest kind of a fenced block in fs-gen (blocks carry no file name)."""
    s = block.lstrip()
    if s.startswith("{") and ('"devDependencies"' in s or '"dependencies"' in s):
        return "package.json"
    if s.startswith("{") and '"require"' in s:
        return "composer.json"
    if "<project" in s and "<dependency>" in s:
        return "pom.xml"
    if "<Project Sdk" in s:
        return "csproj"
    if re.match(r"module\s+\S+", s) and re.search(r"(?m)^go\s+\d", s):
        return "go.mod"
    if re.search(r"(?m)^gem\s+['\"]rails", s):
        return "Gemfile"
    if re.search(r"(?m)^name:\s", s) and re.search(r"(?m)^dependencies:", s):
        return "pubspec.yaml"
    if re.search(r"(?m)^[A-Za-z0-9_.\-]+==\S+", s) and "{" not in s:
        return "requirements.txt"
    return None


def current_pins():
    """{v2 slug: {"backend": deps, "frontend": deps}} parsed from the fs-gen stack files."""
    def blocks(path):
        return re.findall(r"(?ms)^```[^\n]*\n(.*?)^```", path.read_text())
    front = {}
    for b in blocks(FSGEN / "_shared" / "react-vite-frontend.md"):
        if sniff(b) == "package.json":
            front.update(parse(b, "package.json"))
    pins = {}
    for f in sorted(FSGEN.glob("*.md")):
        if f.name.startswith("_"):
            continue
        back = {}
        for b in blocks(f):
            k = sniff(b)
            if k:
                back.update(parse(b, k))
        pins[f.stem] = {"backend": back, "frontend": {} if f.stem == "flutter" else front}
    return pins


def classify(back, front, files=()):
    """Return the v1-style slug for what the question is; detect() drops -sqlite3 for v2."""
    b, f = set(back) | ({"django"} if "manage.py" in files else set()), set(front)
    be = ("fastapi" if "fastapi" in b else "flask" if "flask" in b else "django" if "django" in b
          else "nestjs" if "@nestjs/core" in b else "nodejs" if b & {"fastify", "express", "sqlite3", "better-sqlite3"}
          else "springboot" if any("spring-boot" in x for x in b) else "spring" if b & {"spring-webmvc", "spring-context"}
          else "go" if "go" in b else "php" if "slim/slim" in b else "rails" if "rails" in b
          else "dotnet" if "TargetFramework" in b else None)
    if "flutter" in f or "flutter" in b:
        return "flutter"
    fe = ("nextjs" if "next" in f else "angular" if "@angular/core" in f else "vuejs" if "vue" in f
          else "react-native" if "react-native" in f else "react" if "react" in f else None)
    sql = "-sqlite3" if be in SQL_BACKENDS else ""
    if be and fe == "react":
        return f"reactjs-{be}{sql}"
    if be and fe == "angular":
        return f"angular-{be}{sql}"
    if be:
        return be + sql
    if fe == "react":
        return "reactts" if "typescript" in f else "reactjs"
    return fe or "unknown"


def detect(arg):
    root, tmp = Path(arg), None
    if root.suffix == ".zip":
        tmp = tempfile.TemporaryDirectory()
        with zipfile.ZipFile(root) as z:
            z.extractall(tmp.name)
        root = Path(tmp.name)
    tree = next((root / t for t in ("skeleton", "solution") if (root / t).is_dir()), root)
    files = [p for p in tree.rglob("*") if p.is_file() and not SKIP & set(p.relative_to(tree).parts)]
    back, front = {}, {}
    for p in files:
        kind = "csproj" if p.suffix == ".csproj" else p.name if p.name in MANIFESTS else None
        if not kind:
            continue
        deps = parse(p.read_text(errors="replace"), kind)
        ui = kind == "package.json" and bool({"react", "vue", "@angular/core", "next"} & set(deps))
        (front if "frontend" in p.relative_to(tree).parts or ui else back).update(deps)
    # v1 Django also had tests/ + sample_tests/; the v2 tell is the project README above frontend|backend|app.
    v2 = (root / "platform_config.json").exists() or any(
        (p.parent.parent / "README.md").exists() and p.parent.name in ("frontend", "backend", "app")
        for p in files if p.name in MANIFESTS or p.suffix == ".csproj")
    slug = classify(back, front, {p.name for p in files})
    if v2:
        slug = re.sub(r"-sqlite3$", "", slug)
        target = slug
    else:
        target, action = TARGETS.get(slug, (None, "no v2 target: report only"))
    want_all = current_pins().get(target or "", {})
    drift = [f"{side}:{dep} {v} -> {want_all[side][dep]}"
             for side, have in (("backend", back), ("frontend", front))
             for dep, v in sorted(have.items()) if dep in want_all.get(side, {}) and want_all[side][dep] != v]
    if v2:
        action = "bump pins" if drift else "up to date"
    else:
        drift = []  # a port regenerates every manifest, so v1 drift is noise
    if slug == "unknown":
        slug, target, action = "no code found", None, "skip"
    keys = ("react", "webpack", "vite", "typescript", "fastapi", "flask", "django", "fastify", "express", "sqlite3",
            "spring-boot-starter-parent", "go", "rails", "slim/slim", "TargetFramework", "flutter", "java")
    key = {k: back.get(k) or front.get(k) for k in keys if back.get(k) or front.get(k)}
    if tmp:
        tmp.cleanup()
    return {"path": arg, "format": "v2" if v2 else "v1", "stack": slug, "target": target, "action": action,
            "key_versions": key, "drift": drift}


def self_test():
    pins = current_pins()
    assert set(pins) == {"reactjs-nodejs", "reactjs-fastapi", "reactjs-springboot", "reactjs-go", "reactjs-dotnet",
                         "reactjs-php", "reactjs-rails", "flutter"}, sorted(pins)
    for slug, p in pins.items():
        assert p["backend"], f"no backend pins parsed for {slug}"
    assert {"react", "vite"} <= set(pins["reactjs-go"]["frontend"])
    assert parse("fastapi==0.110.0\nuvicorn[standard]>=0.29\n", "requirements.txt") == {"fastapi": "0.110.0", "uvicorn": "0.29"}
    assert parse('gem "rails", "~> 8.1"\ngem "puma"\n', "Gemfile") == {"rails": "~> 8.1", "puma": "(any)"}
    assert parse("module x\n\ngo 1.27\n\nrequire github.com/gorilla/mux v1.8.1\n", "go.mod") == {"go": "1.27", "github.com/gorilla/mux": "v1.8.1"}
    assert classify({"fastapi": "1"}, {"react": "18"}) == "reactjs-fastapi-sqlite3"
    assert classify({"express": "4"}, {}) == "nodejs-sqlite3"
    assert classify({}, {}, {"manage.py"}) == "django-sqlite3"
    assert classify({"spring-context": "5"}, {}) == "spring"
    with tempfile.TemporaryDirectory() as t:  # a v2 project with an old React pin must ask for a bump
        fe = Path(t, "shop", "frontend")
        fe.mkdir(parents=True)
        Path(t, "shop", "README.md").write_text("# shop")
        Path(fe, "package.json").write_text('{"dependencies": {"react": "19.0.0"}, "devDependencies": {"vite": "8.0.0"}}')
        Path(t, "shop", "backend").mkdir()
        Path(t, "shop", "backend", "go.mod").write_text("module shop\n\ngo 1.22\n")
        r = detect(t)
        assert (r["format"], r["stack"], r["action"]) == ("v2", "reactjs-go", "bump pins"), r
        assert any(d.startswith("frontend:react 19.0.0 ->") for d in r["drift"]) and any(d.startswith("backend:go 1.22") for d in r["drift"]), r
    print("self-test ok, backend pins per stack:", {k: len(v["backend"]) for k, v in pins.items()})


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--self-test"]:
        self_test()
        sys.exit(0)
    rows = [detect(a) for a in args if a != "--json"]
    if "--json" in args:
        print(json.dumps(rows, indent=1))
    else:
        for r in rows:
            print(f"{Path(r['path']).name:40} {r['format']}  {r['stack']:26} -> {str(r['target']):19} "
                  f"{r['action']:34} drift={len(r['drift'])}  {r['key_versions']}")
