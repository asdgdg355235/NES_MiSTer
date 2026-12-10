# NES native component correction

**Ready for local compilation.** The ARM firmware, MCL3 arithmetic, upload controller and NES output selection have been exercised in software. Quartus fitting, setup/hold slack, physical DAC operation and CRT measurements are pending user validation.

## Revisions and reference basis

| Repository | Starting commit | Published revision |
|---|---|---|
| asdgdg355235/NES_MiSTer | cf7fe6c394b9568896b903c62b38aa4ee58491f2 | The commit containing this report. Record the compiled checkout with `git rev-parse HEAD`. |
| asdgdg355235/Template_MiSTer | 12d966dd0dd081ef5b4052246a165313835a5a30 | 9cb892cbfb3567abb060f105cc8849d0a593d1e4 |
| asdgdg355235/Groovy_MiSTer | 3965c75181eab344e7e5b276ba33d7f0d9211585 | c589589a67e82dea1149c59fda66076253bd5329 |

The official NES upstream HEAD and the NES fork's master matched the specified base. The new NES branch retains its mapper, CPU, PPU, audio, controller, cartridge and memory sources. The pinned converter commit is da95c45992dc3e0f54cd56b89460b368515d5146, tree 2210e6f7e743cd337afdb5726c073d28a6fea43f. It supplied the file, published measurements from the software model, reference math and regression drivers. The converter remained read-only.

| Source inspected | Behavior used |
|---|---|
| Official and fork NES `NES.sv`, `emu`, `video`, `video_freak`, `video_mixer`; `rtl/pll/pll_0002.v` | Palette or NES composite decoder feeds the mixer. The hps_io system clock is PLL output 2, nominally 21.477272 MHz. Output 1 clocks native video at 42.954544 MHz for the checked-in NTSC configuration. NES can reconfigure its PLL. |
| NES `sys/video_mixer.sv`, `gamma_corr.sv`, `emu_ports.vh` | Freeze, pixel enables, RGB gamma, scan doubling and video fan-out. The optional raw lane shares the register and enable timing of native RGB. NES's existing named wildcard connection carries the new mixer outputs through emu. |
| NES `sys/sys_top.v`, `scanlines.v`, `osd.v`, `vga_out.sv` | Native and scaled analog muxes, direct and scaled HDMI, YC, blanking, sync switching and six-bit pin assignments. |
| NES `sys/hps_io.sv`, `sys_top.v`; Groovy `rtl/hps_ext.v`; official Main `user_io.h`, `user_io.cpp` at 75bce7615a43443b85e8ee3d79a52d904c2c4b33 | UIO command audit, system reply timing and per-core executable selection. The new controls reuse payloads of 0x6d. The audited stock decoders have no assigned component operation in 0x6d–0x72. Groovy's private extensions use a different range. |
| Template `component_lut`, `component_video`, `component_upload`; NES `rtl/dpram.vhd` | MCL3 arithmetic and original transaction semantics; Cyclone V independent port clocks and registered read address. |
| Groovy `component_file.cpp`, `component_config.cpp`, `menu.cpp`, `user_io.cpp`, `Makefile`, `build-component.sh`; psakhis/Main at 0272823a66cb7c601256406a2e80e8c6b2e93e13, `cfg.cpp`, `spi.cpp` | Existing parser/CRC, bounded chunks, per-core config, synchronous SPI, Video Processing page, base executable restart and separate ARM/XDP builds. |
| NES `NES.qsf`, `sys/sys.qip`, `sys/sys.tcl`, `sys/sys_top.sdc`, `NES.sdc` | Cyclone V 5CSEBA6U23I7, seed 1, derived PLL clocks, existing timing exceptions, FPGA source selection and analog board pinout. |

## Pixel path and arithmetic

Stock gamma acts before the analog and HDMI paths split. Changing its enable would change both. The new lane takes the frozen/expanded RGB888 pixel from the gamma pipeline before the curve, then follows the native mixer's register and CE. An aligned bit marks whether the mixer used native video. NES palette selection and decoded composite RGB feed this lane through the same mux as ordinary video. On a higher-rate scan-doubled or HQ2x stream, the native correction is ineligible.

Both RGB lanes follow the same three-edge scanline operation. The raw lane uses the same VGA OSD foreground bits, enable, position and bitmap as the ordinary lane. It needs four OSD registers and no second OSD RAM. HDMI, RGB, scaled VGA and YC retain ordinary RGB. Physical YC encoding and NES's composite-decoded palette are different parts of the path.

The LUT reads four effective tetrahedron vertices per input using eight parity-bank reads. There are 4,913 unsigned triplets in Y/Pb/Pr order, 12 bits per channel. The nodes are 0,16,…,240,255. The published tie priority, endpoint mapping, signed differences, nine fixed-point products, rounding and clamping are unchanged. Seven rising edges span sampling through output, six full periods. Native analog gains four stages over stock, about 93.1 ns at the nominal video clock. New and repeated pixels advance every video clock. HSync, VSync, CSync, DE and data travel together. Native blank is byte triplet 128/0/128 in pin order. GPIO takes the top six bits of the Pr/Y/Pb bytes. Sync-on-green uses the original board path. The feature adds no PWM, line RAM or frame store. The other encoders retain their original clocks and routing.

## Upload and clock crossings

The [immutable MCL3 v1 specification](https://github.com/asdgdg355235/Template_MiSTer/blob/12d966dd0dd081ef5b4052246a165313835a5a30/docs/component-lut-v1.md) defines the 29,494-byte file, blue-fastest vertex order, CRC32 and arithmetic. The [native status extension](https://github.com/asdgdg355235/Template_MiSTer/blob/9cb892cbfb3567abb060f105cc8849d0a593d1e4/docs/component-native-cores.md) defines all extra flags and command payloads.

Port A writes one complete validated-width triplet on the system clock. Port B registers its read address on the video clock. Hardware computes CRC and verifies the sequential index, chunk bounds and entry count before activation. Only one table exists, and uploads run in bypass. The request and return acknowledgement each use two synchronization registers. Enable changes apply on rising native VSync. Acknowledgement of bypass waits for the selected pipeline samples to drain. Reset asserts asynchronously on the reset synchronizers and releases separately in both domains. Mode and actual output-selection indications synchronize back separately for status. A stopped video clock can delay an acknowledgement; the ARM has a bounded timeout. Retrying after raster recovery performs a fresh validated upload.

The two NES clocks normally come from one PLL. Existing SDC derives both clocks and keeps them in the same core PLL group. The upload protocol also works with unrelated clocks in simulation. No broad false path, relaxed period or added multicycle exception is needed. Audit the first synchronizer stages, reset release and RAM ports in the fitted netlist. An STA result alone cannot validate the handshake.

## Resource experiment

| Isolated design or estimate | ALUT/arithmetic cells | FF | M10K | MLAB | 18×18 multiplies |
|---|---:|---:|---:|---:|---:|
| Stock NES vga_out, Yosys 0.52 | 357 | 278 | 0 | 0 | 0 |
| Dual-clock wrapper and uploader, Yosys 0.52 | 2,163 | 1,491 | 8 logical altsyncram instances | 0 inferred | 9 |
| Increment before the extra native RGB lane | 1,806 | 1,213 | 23 physical blocks estimated | 0 intended | 9 |

The JSON netlist verifies distinct write/read clock nets on each 36-bit bank. Bank depths in parity order are 729,648,648,576,648,576,576,512. At 256×40, seven banks need three blocks and the 512-word bank needs two. If packed at the next power of two per bank the count can reach 30. The design explicitly requests M10Ks. Quartus will determine physical aspect ratios and actual packing. A previous shared-clock Yosys experiment inferred 23 M10Ks directly. The stock Yosys mapping rule has one clock and cannot establish the dual-clock physical result.

The side lane adds about 250 pixel and selection registers before register merging (72 RGB bits of gamma/mixer history, 72 scanline, 96 OSD and nine native selection bits). Allow approximately 1,450–1,480 incremental FF. The 1,806 incremental ALUT/arithmetic cells plus the additional scanline and OSD datapaths give an engineering allowance of roughly 900–2,100 incremental ALMs depending on packing. Nine 18×18 multiplies can occupy five to nine variable-precision DSP blocks. These figures exclude fitter duplication. Check bank address arithmetic, the bank select mux, CRC feedback, multiplier stage, final add/round and raw-lane routing in critical paths. The [Cyclone V device handbook](https://www.intel.com/programmable/technical-pdfs/683375.pdf) lists the M10K configurations.

## Verification

Before editing, the baseline passed 17,408 legacy gamma/encoder pixel checks, 24,297 consecutive interpolated pixels per fixture on pinned Template, the original ARM config test and Groovy controller regressions. Icarus reported the inherited automatic/static initialization diagnostics. Strict whole-NES slang elaboration reported 254 errors and 112 warnings, including procedural net assignments and PS2DIV generate-local names. The feature-on and feature-off runs reproduced the same diagnostic multiset by filename and message. The changed analog shell, actual routing and mixer were separately elaborated and simulated with external producers substituted. There is no claim of clean mixed-language or vendor-IP full-core elaboration.

The Monitor 3 payload CRC was 81b1a3f8 and the file SHA-256 was 262ef693e26f2aa66cd6578e7e0a5ce240160197dac98108e10416ad2faf14bd. Re-fitting the original Monitor 3 ICC reproduced the file byte for byte. The regenerated JSON differed only in elapsed time. Training, tuning and held-out counts were 7,058, 1,687 and 15,936.

| Six-bit, PWM-off simulation | Result |
|---|---:|
| Mean / median ΔE2000 | 2.018525 / 1.702730 |
| P95 / P99 / maximum ΔE2000 | 4.612425 / 6.941925 / 14.949060 |
| Mean grayscale / white ΔE2000 | 3.376101 / 1.914639 |
| Decoder clipping / outside calibration | 0.238454% / 0% |
| Distinct near-black codes / near-black luminance reversals | 4 / 0 |

All 16,777,216 input pixels, 50,331,648 channel values, matched an independent fixed-point calculation. Against floating-point interpolation, the largest absolute error was 1.795833 12-bit LSB and the mean was 0.252290. Independent synthetic matrix/TRC validation gave mean 1.3346 and P95 3.9359 on that profile. The Monitor 3 result uses its original ICC, including the configured VCGT undo. The synthetic profile has no VCGT and used ignore.

Six runs of 29,745 consecutive pixels checked the full 36-bit result and final six-bit codes for the exact fixture, identity-channel and seeded nonlinear cross-channel tables. Every run included all vertices, the full upper cell, repeated pixels, field phase changes, blanking and a further 300 clocks of legacy comparison. System/video half periods were 5/7 and 11/3, with different initial phase. RAM variants used independent-clock behavioral memory and a model of the configured primitive's registered B address. The primitive model is independent of the vendor simulation library. Protocol cases included reserved file and wire bits, CRC, header, truncation, chunk offsets, early commit, cancel before acknowledgement, retained-table toggles, ineligible modes, reset while the video clock was stopped and partial-data exclusion.

The gamma test used 1,200 NES mixer pixel enables with an inverted 1D curve. The routing test replayed production C++ uploads into the real system decoder and checked the six-bit pins, native/ordinary OSD, RGB, normal/direct HDMI, scaler, framebuffer and YC muxes. The legacy converter suite passed all 17 unit tests. Groovy's normal and XDP executables each reproduced byte-identically on two clean builds. Host tests exercised v1, extended and unsupported cores, config restart, external reset, invalid files and 20 retained-table toggles. Controller/trigger, PS2, UDP framing and three mutation tests passed. XDP packet delivery on a physical board remains a hardware check.

Two test-environment issues were diagnosed. A temporary controller mutant needed the repository tests directory on CPLUS_INCLUDE_PATH. The shell simulation needed a driven HDMI clock at the external clock selector boundary. The isolated gamma test also exposed implicit one-bit nets in Icarus from legacy generate-local RGB declarations. The enabled mixer explicitly declares those nets at module scope. Preprocessing with the macro omitted reproduced the baseline token stream for all six affected HDL sources, including the emu interface. No Quartus installation, compilation, deployment or RBF generation took place here. Results and versions are in [component-verification.json](component-verification.json).

## Reproduction

Use the checkouts, build commands and installation instructions in [component-local.md](component-local.md). From the NES checkout, the following portable test commands assume sibling checkouts named converter, groovy, nes-stock and arm-base, Icarus 12, Yosys 0.52, Python with the converter dependencies, GCC and pyslang 12.2.0. They run no Quartus executable.

```sh
python3 tests/run_component.py ../converter ../groovy
python3 tests/stock_equivalence.py
python3 tests/compare_elaboration.py ../nes-stock /tmp/nes-lint
yosys -p 'script tests/resource.ys; write_json /tmp/nes-resource.json'
python3 tests/verify_resource.py /tmp/nes-resource.json
(cd ../converter && PYTHONPATH=. python3 tests/component_exhaustive.py docs/component17/monitor3.mcl)
(cd ../converter && PYTHONPATH=. python3 tests/verify_rtl.py ../NES_MiSTer)
(cd ../converter && python3 -m unittest discover -s tests)
(cd ../groovy && CPLUS_INCLUDE_PATH="$(pwd)/tests" python3 tests/run_controller_tests.py ../arm-base --mutation-check)
c++ -std=c++14 -Wall -Wextra -Werror -I../arm-base ../groovy/hps_linux/src/component_file.cpp ../groovy/hps_linux/src/component_config.cpp ../groovy/hps_linux/tests/component_config_test.cpp -o /tmp/nes-config
/tmp/nes-config ../converter/docs/component17/monitor3.mcl
```

## Acceptance and hardware handoff

| Requirement | Status | Evidence or release gate |
|---|---|---|
| MCL3 v1 file, arithmetic, pin order and blanking | PASS | Exact fixture, exhaustive software comparison and RTL streaming. |
| One sample per clock, fixed latency and no line/frame store | PASS | Seven-edge pipeline and continuous stream comparisons. |
| Upload integrity, independent clocks, reset, disabled path | PASS | Protocol regressions, clock ratios, drain/ack behavior and omitted-feature token equality. |
| HDMI/RGB/scaler/YC routing and gamma independence | PASS | NES shell and mixer simulation. |
| ARM persistence, mode status and deployed Groovy v1 interoperability | PASS | Host mocks and ARM-generated SPI transactions. Legacy hardware advertises no physical-active bit. |
| ARM normal/XDP build, controller/trigger regressions | PASS | Two reproducible builds per variant and host tests. |
| Original ICC benchmark | PASS | Matching file SHA and numerical metrics. |
| Independent resource analysis and project preparation | PASS | Yosys logical netlist, explicit bank parameters, QSF and QIP. |
| Clean whole-core slang elaboration | FAIL | Same 254 inherited errors and 112 warnings in all three configurations. |
| Quartus fit, physical allocation, multicorner setup/hold, TNS, unconstrained paths and RBF generation | PENDING USER VALIDATION | Collect all three archives. Inspect fitted RAM clocks, depths and blocks, MLAB growth, DSPs, ALMs, FF, setup/hold and synchronizer identification. |
| Physical CRT color, native 240p raster, modes, core switching and Groovy UDP/XDP on board | PENDING USER VALIDATION | Verify lock and first/last active pixels, sync pulse widths/SOG, black/white and primaries, OSD, HDMI gamma, reload and reset. Measure grayscale and color patches on the target CRT. |
| Groovy FPGA compilation | NOT RUN | Groovy changes are confined to ARM code, tests, documentation and the existing executable locations. |

For a hardware release, require successful fit, nonnegative setup and hold slack at every reviewed corner, zero endpoint TNS, no new unconstrained paths and correct dual-clock RAM/CDC implementation. Compare physical resource totals against both stock and omitted-feature builds. Review the three archives against their recorded commit and QSF diff. Physical color accuracy and production readiness require the subsequent CRT measurements and board regressions.
