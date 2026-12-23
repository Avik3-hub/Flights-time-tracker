"""Build offline version history. Run from repository root before packaging."""
import os, re, subprocess, sys
from pathlib import Path

def git(*args):
    return subprocess.check_output(["git", *args], encoding="utf-8", errors="replace").strip()

def version(source):
    m = re.search(r"""(?:android:)?versionName\s*=?\s*['"](\d+(?:\.\d+)+)['"]""", source)
    return m[1] if m else None

def generate(config, target, floor):
    path = Path(config)
    current = version(path.read_text(encoding="utf-8"))
    dynamic = "BUILD_NUMBER" in path.read_text(encoding="utf-8") and not current
    if dynamic:
        current = "0.2." + os.environ.get("GITHUB_RUN_NUMBER", "0")
    if not current:
        raise ValueError("Missing versionName in " + config)
    if git("rev-parse","--is-shallow-repository") == "true":
        raise RuntimeError("History requires checkout fetch-depth: 0")
    entries = {}
    root = str(path.parent)
    scope = [config] if not dynamic else ["app"]
    changes = git("log","--first-parent","--format=%H%x09%as%x09%s","--",*scope)
    for line in changes.splitlines():
        sha,date,subject = line.split("\t",2)
        if dynamic:
            name = date
        else:
            name = version(git("show",sha+":"+config)) if git("ls-tree",sha,"--",config) else None
            if not name or (floor != "-" and tuple(map(int,name.split("."))) <= tuple(map(int,floor.split(".")))):
                continue
        if name in entries:
            continue
        subject = re.sub(r"\s*\[(?:publish-v.*?|calendar-only|calendar-apk)\]","",subject)
        summary = subject.split(" — ",1)[-1].split(" · ",1)[-1].strip()
        if summary and not summary.startswith(("Merge ","Update build.gradle")):
            entries[name] = summary
    latest = git("log","-1","--format=%s","--",root)
    if current not in entries or dynamic:
        entries[current] = latest.split(" — ",1)[-1].strip()
    for line in Path(target+".seed").read_text(encoding="utf-8").splitlines():
        if line.strip():
            key,note = line.split("\t",1)
            entries[key] = note
    def order(v):
        return (v == current, "." in v, tuple(map(int,re.split(r"[.-]",v))))
    rows = [v+"\t"+entries[v].replace("\t"," ") for v in sorted(entries,key=order,reverse=True)]
    assert rows and rows[0].startswith(current+"\t") and entries[current].strip()
    dest = Path(target)
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text("\n".join(rows)+"\n", encoding="utf-8")
    print(dest, current, len(rows))

if __name__ == "__main__":
    for job in sys.argv[1:]:
        generate(*job.split(":"))
