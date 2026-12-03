import re, glob, os, subprocess, json

ROOT = "/home/user/daejeon_project"
os.chdir(ROOT)

SCRIPT_GLOBS = ["*.cjs", "*.py", "*.js",
                "analysis_b2/*.py", "analysis_b_fix/*.py", "analysis_congestion/*.py",
                "analysis_crowding/*.js", "analysis_lanes/*.py"]
scripts = []
for g in SCRIPT_GLOBS:
    scripts += glob.glob(g)
scripts = [s for s in scripts if s != "vite.config.js"]
scripts.sort()

# all src/ referenced /data paths
src_text = ""
for f in glob.glob("src/**/*.jsx", recursive=True) + glob.glob("src/**/*.js", recursive=True):
    src_text += open(f, encoding="utf-8").read()
src_paths = set(re.findall(r"/data/[A-Za-z0-9_./()%-]+\.(?:geojson|json|csv|xml)", src_text))

PATH_RE = re.compile(r"(public/data/[A-Za-z0-9_./()\-]+\.(?:geojson|json|csv|xml))")
WRITE_FUNCS = r"writeFileSync|json\.dump|\.to_file|fs\.writeFile|to_csv"

graph = {}  # script -> {"write":set, "read":set}
all_write_paths = set()
all_read_paths = set()

for script in scripts:
    try:
        text = open(script, encoding="utf-8", errors="replace").read()
    except Exception as e:
        continue
    var_path = {}
    # var = ...path.join(...,"a","b","c.json")... capture joined parts too (best-effort): fallback to literal regex scan
    for m in re.finditer(r'(\w+)\s*=\s*[^\n;]*?' + PATH_RE.pattern, text):
        var_path.setdefault(m.group(1), set()).add(m.group(2))
    literal_paths = set(PATH_RE.findall(text))

    writes, reads = set(), set()
    for var, paths in var_path.items():
        # check if var used as arg to a write call anywhere
        is_write = bool(re.search(r'(writeFileSync\(\s*' + re.escape(var) + r'\b|open\(\s*' + re.escape(var) + r'\b[^)]*[\'"]w|json\.dump\([^)]*\b' + re.escape(var) + r'\b|' + re.escape(var) + r'\.to_file\()', text))
        for p in paths:
            (writes if is_write else reads).add(p)
    for p in literal_paths:
        if p in writes or p in reads:
            continue
        idx = text.find(p)
        window = text[max(0, idx - 200):idx + 80]
        if re.search(WRITE_FUNCS, window):
            writes.add(p)
        else:
            reads.add(p)

    if writes or reads:
        graph[script] = {"write": sorted(writes), "read": sorted(reads - writes)}
        all_write_paths |= writes
        all_read_paths |= (reads - writes)

# Build reverse: which files are read by which scripts
readers_of = {}
for script, io in graph.items():
    for p in io["read"]:
        readers_of.setdefault(p, []).append(script)

writers_of = {}
for script, io in graph.items():
    for p in io["write"]:
        writers_of.setdefault(p, []).append(script)

# Every file physically present under public/data/
all_files = set()
for root, dirs, files in os.walk("public/data"):
    for f in files:
        full = os.path.join(root, f)
        all_files.add(full)

written_files = set(all_write_paths)
read_files = set(all_read_paths)

def norm(p):
    return p.replace("//", "/")

written_files = {norm(p) for p in written_files}
read_files = {norm(p) for p in read_files}
all_files_norm = {norm(p) for p in all_files}

# src usage: normalize src_paths ('/data/x' -> 'public/data/x')
src_used = {norm("public" + p) for p in src_paths}

report = {
    "total_scripts_scanned": len(scripts),
    "scripts_with_io": len(graph),
    "total_files_on_disk": len(all_files_norm),
    "total_write_targets": len(written_files),
    "src_referenced_count": len(src_used),
}

# Category A: files on disk that are NEVER written by any script and NEVER referenced by src -> truly unaccounted
unaccounted = sorted(f for f in all_files_norm if f not in written_files and f not in src_used)

# Category B: files WRITTEN by some script, but NEVER referenced in src and NEVER read by another script -> reference-only outputs
reference_only = sorted(p for p in written_files if p not in src_used and p not in read_files)

# Category C: files that ARE in src_used but whose generating script's output doesn't match any on-disk write exactly (dangling src refs)
dangling_src_refs = sorted(p for p in src_used if p not in all_files_norm)

out = {
    "report": report,
    "unaccounted_on_disk_not_written_not_src": unaccounted,
    "written_but_reference_only_not_src_not_read_elsewhere": reference_only,
    "dangling_src_refs_missing_file": dangling_src_refs,
    "graph": graph,
}
open("/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/audit_result.json", "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps(report, ensure_ascii=False, indent=1))
print("\nUNACCOUNTED (on disk, no writer script found, not used by src):", len(unaccounted))
for p in unaccounted:
    print(" ", p)
print("\nREFERENCE-ONLY WRITES (has a writer script, but not used by src, not read by any other script):", len(reference_only))
for p in reference_only:
    print(" ", p, "<-", writers_of.get(p))
print("\nDANGLING SRC REFS (src points to a file that doesn't exist on disk):", len(dangling_src_refs))
for p in dangling_src_refs:
    print(" ", p)
