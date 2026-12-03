import re, os, glob

ROOT = "/home/user/daejeon_project"
os.chdir(ROOT)

referenced = set(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "referenced_paths.txt")).read().split())
# normalize to "public" + path
ref_full = {("public" + p) for p in referenced}

def mtime(p):
    try:
        return os.path.getmtime(p)
    except FileNotFoundError:
        return None

scripts = [f for f in glob.glob("*.py") + glob.glob("*.cjs")]

findings = []
for s in scripts:
    text = open(s, encoding="utf-8", errors="ignore").read()
    paths = {}
    for m in re.finditer(r'(const\s+(\w+)\s*=\s*path\.join\([^;]*?["\'](public/data/[^"\']+)["\'][^;]*?\);)', text):
        paths[m.group(2)] = m.group(3)
    for m in re.finditer(r'(\w+)\s*=\s*os\.path\.join\(\s*ROOT[,)\s]*["\']?(public/data/[^"\')]+)["\']?\)', text):
        paths[m.group(1)] = m.group(2)
    if not paths:
        continue
    # which var names look like outputs
    out_vars = [v for v in paths if re.search(r'OUTPUT|^OUT$|_OUT$', v, re.I)]
    in_vars = [v for v in paths if v not in out_vars]
    for ov in out_vars:
        outp = paths[ov]
        if ("public" + "/" + outp[len("public/"):]) not in ref_full and os.path.join("public",outp[len("public/"):]) != None:
            pass
        omt = mtime(outp)
        if omt is None:
            continue
        for iv in in_vars:
            inp = paths[iv]
            imt = mtime(inp)
            if imt is not None and imt > omt:
                findings.append((s, outp, omt, inp, imt))

for s, outp, omt, inp, imt in findings:
    import datetime
    print(f"{s}: OUTPUT {outp} ({datetime.datetime.fromtimestamp(omt)}) is OLDER than INPUT {inp} ({datetime.datetime.fromtimestamp(imt)})")
