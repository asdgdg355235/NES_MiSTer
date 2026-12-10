"""Compare complete NES SystemVerilog diagnostics with a pinned upstream checkout.
Vendor IP and VHDL are treated as external modules by slang.
"""
import argparse
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def check(tree, includes, enabled):
    from pyslang.driver import Driver
    sources = [tree / "NES.sv"]
    for ext in ("*.sv", "*.v"):
        sources.extend(sorted((tree / "rtl").rglob(ext)))
    for ext in ("*.sv", "*.v"):
        sources.extend(sorted((tree / "sys").glob(ext)))
    # Driver parses quoted filenames, including checkouts under paths containing spaces.
    args = ["--single-unit", "--compat", "vcs", "--ignore-unknown-modules",
            "--allow-use-before-declare", "--top", "sys_top", "--timescale=1ns/1ps",
            "--error-limit=0", *(f'-I"{p}"' for p in [tree,includes,tree/"rtl",tree/"rtl/mappers"])]
    if enabled:
        args += ["-DMISTER_COMPONENT_LUT","-DMISTER_COMPONENT_M10K"]
    args += [f'"{p}"' for p in sources if "q13" not in str(p).lower()]
    driver = Driver()
    driver.addStandardArgs()
    assert driver.parseCommandLine("slang " + " ".join(args))
    assert driver.processOptions() and driver.parseAllSources()
    compilation = driver.createCompilation()
    driver.reportCompilation(compilation,True)
    driver.reportDiagnostics(False)


if __name__ == "__main__":
    if sys.argv[1] == "--emit":
        check(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4]=="on")
        sys.exit(0)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline",type=Path)
    parser.add_argument("logs",type=Path)
    args = parser.parse_args()
    args.logs.mkdir(parents=True,exist_ok=True)
    feature = Path(__file__).resolve().parents[1]
    baseline = args.baseline.resolve()
    assert subprocess.check_output(["git","rev-parse","HEAD"],cwd=baseline,text=True).strip()=="cf7fe6c394b9568896b903c62b38aa4ee58491f2"
    expected = None
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp)/"build_id.v").write_text('`define BUILD_DATE "test"\n')
        for name, tree in (("stock",baseline),("off",feature),("on",feature)):
            proc = subprocess.run([sys.executable,__file__,"--emit",str(tree),tmp,name],capture_output=True,text=True,check=True)
            log = proc.stdout+proc.stderr
            (args.logs/(name+".log")).write_text(log)
            diagnostics = Counter((Path(path).name,kind,message) for path,kind,message in
                                  re.findall(r"^(.*?):\d+:\d+: (warning|error): (.*)$",log,re.M))
            assert "Build " in log and diagnostics, log[-1500:]
            print(name,{kind:sum(n for (_,k,_),n in diagnostics.items() if k==kind) for kind in ("error","warning")})
            if expected is None:
                expected = diagnostics
            else:
                assert diagnostics==expected, (diagnostics-expected,expected-diagnostics)
    print("PASS no new full-hierarchy diagnostics")
