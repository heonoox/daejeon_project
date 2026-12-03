import re, glob, os, json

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

# Reconstruct path.join(...)/os.path.join(...) calls with literal string args into a joined path string
JOIN_CALL_RE = re.compile(r'(?:path\.join|os\.path\.join)\(\s*((?:[^()]|\([^()]*\))*)\)')
STRLIT_RE = re.compile(r'''^\s*["'`]([^"'`]*)["'`]\s*$''')

def reconstruct_joins(text):
    """Return list of (full_match_span, joined_path_or_None, had_dynamic_prefix)"""
    results = []
    for m in JOIN_CALL_RE.finditer(text):
        args_raw = m.group(1)
        # split top-level args by comma (args have no nested parens after our regex, but may have nested brackets not relevant)
        parts = []
        depth = 0
        cur = ""
        for ch in args_raw:
            if ch == ',' and depth == 0:
                parts.append(cur)
                cur = ""
            else:
                if ch in '([{':
                    depth += 1
                elif ch in ')]}':
                    depth -= 1
                cur += ch
        parts.append(cur)
        parts = [p.strip() for p in parts if p.strip()]
        seg = []
        dynamic = False
        for p in parts:
            lm = STRLIT_RE.match(p)
            if lm:
                seg.append(lm.group(1))
            else:
                seg.append("*")  # dynamic var (e.g. ROOT_DIR, __dirname, D, HERE)
                dynamic = True
        joined = "/".join(seg)
        results.append((m.span(), joined, dynamic))
    return results

WRITE_FUNCS = r"writeFileSync|json\.dump|\.to_file|fs\.writeFile|to_csv"

graph = {}
for script in scripts:
    text = open(script, encoding="utf-8", errors="replace").read()
    joins = reconstruct_joins(text)
    writes, reads = [], []
    for (start, end), joined, dynamic in joins:
        if "public/data" not in joined and "public/data" not in joined.replace("*/", ""):
            # allow cases where first segment is dynamic (ROOT_DIR) followed by public/data/...
            if not re.search(r'\*?/?public/data', joined):
                continue
        # check context around this join call for write intent (within same line or var later used in write)
        window = text[max(0, start-250):end+120]
        is_write = bool(re.search(WRITE_FUNCS, window))
        tail = joined.split("public/data", 1)[-1] if "public/data" in joined else joined
        entry = "public/data" + tail
        (writes if is_write else reads).append(entry)
    if writes or reads:
        graph[script] = {"write": sorted(set(writes)), "read": sorted(set(reads) - set(writes))}

all_write = set()
all_read = set()
for s, io in graph.items():
    all_write |= set(io["write"])
    all_read |= set(io["read"])

# src usage
src_text = ""
for f in glob.glob("src/**/*.jsx", recursive=True) + glob.glob("src/**/*.js", recursive=True):
    src_text += open(f, encoding="utf-8").read()
src_paths = set(re.findall(r"/data/[A-Za-z0-9_./()%-]+\.(?:geojson|json|csv|xml)", src_text))
src_used = {("public" + p) for p in src_paths}

# files on disk
all_files = set()
for root, dirs, files in os.walk("public/data"):
    for f in files:
        all_files.add(os.path.join(root, f))

reference_only = sorted(p for p in all_write if "*" not in p and p not in src_used and p not in all_read)
print("REFERENCE-ONLY (written with literal-reconstructable path, not used by src, not read elsewhere):", len(reference_only))
writers_of = {}
for s, io in graph.items():
    for p in io["write"]:
        writers_of.setdefault(p, []).append(s)
for p in reference_only:
    print(" ", p, "<-", writers_of.get(p))

open("/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/audit2_graph.json","w",encoding="utf-8").write(json.dumps(graph, ensure_ascii=False, indent=1))
