import re, os, subprocess, json

ROOT = "/home/user/daejeon_project"

def mtime(p):
    try:
        return os.path.getmtime(p)
    except FileNotFoundError:
        return None

scripts = subprocess.run(["bash","-c","cd %s && ls *.py *.cjs 2>/dev/null" % ROOT], capture_output=True, text=True).stdout.split()

results = []
for s in scripts:
    path = os.path.join(ROOT, s)
    text = open(path, encoding="utf-8", errors="ignore").read()
    # find write targets: python open(X, "w"), writeFileSync(X,...), write_csv/write_json style to a path var
    writes = set()
    for m in re.finditer(r'(?:writeFileSync|createWriteStream)\(\s*["\']([^"\']+)["\']', text):
        writes.add(m.group(1))
    for m in re.finditer(r'open\(\s*([A-Za-z_][A-Za-z0-9_.]*)\s*,\s*["\']w', text):
        writes.add("VAR:" + m.group(1))
    for m in re.finditer(r'(OUTPUT_PATH|OUT|output_path)\s*=\s*os\.path\.join\([^)]*["\']([^"\']+)["\']', text):
        writes.add(m.group(2))
    results.append((s, sorted(writes)))

print(json.dumps(results, ensure_ascii=False, indent=1))
