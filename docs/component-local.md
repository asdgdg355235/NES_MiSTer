# Building and checking NES component correction

Use a working Quartus Prime Lite 17.0 installation with Cyclone V device support, or a licensed Standard installation. The hardware owner runs Quartus after software verification. The project uses 5CSEBA6U23I7 and seed 1. Run all three configurations with the same installation.

## Comparison worktrees

Starting in a new checkout of this branch:

```sh
git worktree add --detach ../NES-stock cf7fe6c394b9568896b903c62b38aa4ee58491f2
git worktree add --detach ../NES-on HEAD
git worktree add --detach ../NES-off HEAD
sed -i '/^set_global_assignment -name VERILOG_MACRO "MISTER_COMPONENT_LUT=1"/d' ../NES-off/NES.qsf
git -C ../NES-off diff -- NES.qsf
git -C ../NES-on rev-parse HEAD
git -C ../NES-off rev-parse HEAD
```

Run the following block in each worktree. Keep the compiler version, commit and exact QSF diff with the reports. The current feature checkout supplies the collection script for stock as well. The archive command collects partial logs after a failed fit.

```sh
set -o pipefail
quartus_sh --version | tee toolchain.log
if quartus_sh --flow compile NES 2>&1 | tee compile.log; then
    quartus_sta -t ../NES-on/tests/local_reports.tcl 2>&1 | tee report-collection.log
fi
python3 ../NES-on/tests/archive_reports.py . "../$(basename "$PWD")-reports.tar.gz"
```

Review the memory summary for eight dual-clock banks, physical M10K count and mode, and any unexpected MLAB expansion. Compare fitted ALMs, registers and DSPs against stock and off. Review setup and hold slack and endpoint TNS at each operating condition, the unconstrained report, clock transfers and the synchronizers. The three archives exclude bitstreams.

## Firmware and LUT

Use the existing Groovy branch's ARM executables, or run its `hps_linux/build-component.sh` with an ARM hard-float toolchain on PATH. Both builds overlay psakhis/Main_MiSTer revision 0272823a66cb7c601256406a2e80e8c6b2e93e13. The build script creates isolated normal and XDP source trees.

The converter's pinned da95c45992dc3e0f54cd56b89460b368515d5146 checkout contains the ready-made monitor3.mcl in docs/component17. A new profile can be fitted offline with the published converter. Use the actual source profile, target, decoder, VCGT policy and output bit depth.

```sh
python3 -m venv venv
venv/bin/pip install .
venv/bin/mister-icc-gamma display.icc --format component17 --path io6 --signal ypbpr --decoder bt601 --vcgt undo --mode balanced --train 6144 --validation-grid 25 --benchmark -o component-output
```

After successful local FPGA validation, install the new core alongside the stock RBF. Back up the active INI and any existing alternate ARM executable before replacement. Install the Groovy executables under their original names at the MiSTer storage root. Keep the stock MiSTer executable available. Store the LUT in the gamma directory.

```ini
[NES]
main=MiSTer_groovy
vga_mode=ypbpr
vga_scaler=0
forced_scandoubler=0
```

Select MiSTer_groovy_XDP for installations using XDP. Select native output with Scandoubler Fx at None. Open Video Processing, select the MCL file and check Active. Verify Mode bypass after switching output, and that HDMI retains its own gamma response. Reopen the core and check persistence. To revert, restore the prior INI or remove the NES executable override, then launch the stock NES core. The executable can also be set explicitly to MiSTer for that core.
