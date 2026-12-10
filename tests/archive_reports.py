"""Collect build evidence for one Quartus worktree, including an unsuccessful fit."""
import argparse
import io
import subprocess
import tarfile
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("checkout",type=Path)
parser.add_argument("archive",type=Path)
args = parser.parse_args()
tree = args.checkout.resolve()
with tarfile.open(args.archive,"w:gz") as out:
    for command in (["rev-parse","HEAD"],["status","--short"],["diff","HEAD"]):
        raw = subprocess.check_output(["git","-C",str(tree),*command])
        entry = tarfile.TarInfo("git-"+command[0]+".txt")
        entry.size = len(raw)
        out.addfile(entry,io.BytesIO(raw))
    for pattern in ("NES.qsf","NES.sdc","NES.qpf","sys/sys_top.sdc","sys/sys.qip",
                    "*.log","output_files/*.rpt","output_files/*.summary","output_files/*.smsg",
                    "timing/*.rpt","timing/*.txt"):
        for path in sorted(tree.glob(pattern)):
            out.add(path,arcname=path.relative_to(tree))
