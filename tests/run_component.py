"""Exercise the NES shell, production ARM transactions and MCL3 arithmetic without Quartus."""
import argparse
import hashlib
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SYS = ROOT / "sys"
TESTS = ROOT / "tests"


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("converter", type=Path)
    parser.add_argument("groovy", type=Path)
    args = parser.parse_args()
    converter = args.converter.resolve()
    arm = args.groovy.resolve() / "hps_linux"
    sys.path.insert(0, str(converter))
    from mister_gamma.component import Geometry, VERTICES, read_lut, write_lut

    fixture = converter / "docs/component17/monitor3.mcl"
    raw = fixture.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "262ef693e26f2aa66cd6578e7e0a5ce240160197dac98108e10416ad2faf14bd"
    assert len(raw) == 29494 and zlib.crc32(raw[16:]) == 0x81b1a3f8
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        pixel_sim = tmp / "pixels"
        route_sim = tmp / "routes"
        trace_exe = tmp / "trace"
        run("c++", "-std=c++14", "-Wall", "-Wextra", "-Werror",
            arm / "src/component_file.cpp", arm / "tests/component_trace.cpp", "-o", trace_exe)
        for offset, bad in [(4, 2), (5, 16), (6, 8), (7, 4), (8, 0), (12, 0)]:
            invalid = bytearray(raw)
            invalid[offset] = bad
            (tmp / "invalid").write_bytes(invalid)
            assert subprocess.run([trace_exe, tmp / "invalid"], stdout=subprocess.DEVNULL).returncode == 2
        for content in (raw[:-1], raw+b"\0", b"", raw[:16]+raw[16:][::-1]):
            (tmp / "invalid").write_bytes(content)
            assert subprocess.run([trace_exe, tmp / "invalid"], stdout=subprocess.DEVNULL).returncode == 2
        reserved = bytearray(raw)
        reserved[17] |= 128
        reserved[12:16] = zlib.crc32(reserved[16:]).to_bytes(4,"little")
        (tmp / "invalid").write_bytes(reserved)
        assert subprocess.run([trace_exe,tmp / "invalid"],stdout=subprocess.DEVNULL).returncode == 2
        run("iverilog", "-g2012", "-i", "-DMISTER_COMPONENT_LUT", "-s", "component_gamma_tb",
            "-o", tmp / "gamma", SYS / "video_mixer.sv", SYS / "video_freezer.sv",
            SYS / "gamma_corr.sv", TESTS / "component_gamma_tb.sv")
        run("vvp", tmp / "gamma")
        sources = [SYS / f for f in ("component_lut.sv","component_video.sv","component_upload.sv","vga_out.sv")]
        common = ["iverilog","-g2012","-DMISTER_COMPONENT_LUT"]
        primitive = ["-DMISTER_COMPONENT_M10K", TESTS / "altsyncram_model.sv"]
        run(*common, "-i", "-s","component_routes_tb", "-o", route_sim, *primitive, *sources,
            SYS / "sys_top.v", SYS / "scanlines.v", SYS / "osd.v", TESTS / "component_routes_tb.sv")
        rng = np.random.default_rng(23456)
        stress = tmp / "stress.mcl"
        identity = tmp / "identity.mcl"
        write_lut(identity, VERTICES * 16)
        write_lut(stress, rng.integers(0,4096,size=(4913,3)))
        samples = np.vstack([VERTICES, np.indices((16,16,16)).reshape(3,-1).T+240,
                             rng.integers(0,256,(16384,3)), np.repeat(VERTICES[:512],8,axis=0),
                             np.repeat(np.arange(256)[:,None],3,axis=1), np.zeros((6,3),int)])
        geometry = Geometry.from_rgb(samples)
        for table_path in (fixture, identity, stress):
            table = read_lut(table_path)
            vectors = tmp / "vectors"
            trace = tmp / "commands"
            with trace.open("w") as f:
                run(trace_exe, table_path, stdout=f)
            with vectors.open("w") as f:
                for i, (pixel, value) in enumerate(zip(samples, geometry.interpolate(table))):
                    field, x = divmod(i, 127*17+63)
                    hs = (x+63*(field%2))%127 < 9
                    vs = x<127
                    de = 12 <= x%127 < 108 and not vs
                    flags = (hs<<3) | (vs<<2) | ((hs^vs)<<1) | int(de)
                    f.write("%02x%02x%02x %x %03x%03x%03x\n" % (*pixel,flags,*value))
            if table_path == fixture:
                y,pb,pr = Geometry.from_rgb(np.array([[16,64,240]])).interpolate(table)[0] >> 6
                expected = (pr<<12) | (y<<6) | pb
                run("vvp",route_sim,f"+trace={trace}",f"+expected={expected:x}")
            for opts, sys_half, vid_half, phase in (([],5,7,0),(primitive,11,3,2)):
                run(*common, "-s","component_tb","-o",pixel_sim,*opts,*sources,TESTS/"component_tb.sv")
                print(table_path.name, "RAM model" if opts else "inferred RAM",
                      f"sys/vid half periods {sys_half}/{vid_half}, phase {phase}",flush=True)
                run("vvp", pixel_sim,f"+trace={trace}",f"+vectors={vectors}",
                    f"+sys_half={sys_half}",f"+vid_half={vid_half}",f"+vid_phase={phase}")


if __name__ == "__main__":
    main()
