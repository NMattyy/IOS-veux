# XNU patches

The CI build (`.github/workflows/xnu.yml`, darwin-xnu-build) copies `*.sh` and `*.patch` from here. It runs every
`*.sh` first, from the XNU source root, then `git apply`s every `*.patch` in name order. **A patch that does not apply
is skipped with only a warning**, so a broken patch shows up as a missing feature, not as a failed build. Look for
"Skipping patch" in the build log.

There is one patch per component. While a feature is being worked on, each test step is its own patch after the last
one. When the feature works, the steps are merged into its component patch.

Base: xnu-8796.141.3. Since 9 December 2026 the patches are grouped by component (0001-0019); since 11 December
2026 also the later ones (0020-0036). The old number of each piece is in
brackets, for the notes and commits written before that.

## Stage scripts

| Script | What it fetches |
|---|---|
| `0005-stage-bearssl.sh` | BearSSL, pinned commit: AES, MD5, SHA-1, SHA-384/512 (patch 0005) |
| `0006-stage-libpthread.sh` | Apple's libpthread-514.100.2, built into the kernel (patch 0006) |
| `0007-stage-hfs.sh` | Apple's hfs-627.100.6, built into the kernel (patch 0007) |

## Patches

| Patch | Component | What it does |
|---|---|---|
| 0001 | build lists | The lines every driver adds to the build and driver lists: `bsd/conf/files`, `iokit/conf/files.arm64`, `iokit/KernelConfigTables.cpp`, `config/MASTER*`, `bsd/conf/Makefile.template`. They are kept in one patch because every component adds a line next to the others'. The code they name is in the other patches. |
| 0002 | toolchain fixes | Builds with a newer clang: drops a removed flag and backports `UIO_STACKBUF` (0001, 0002). Fixes for the non-PAC (arm64, not arm64e) build (0005). |
| 0003 | machine config | The `VEUX` machine config: board config, Makefiles, `start.s`, FIQ/timer and `sleh` hooks (0004). The `MASTER.arm64.veux` config with the open-source pmap and asm (0006, 0037 bindfs, 0057 no external resolver). Stubs for Apple-internal headers (0007), filling closed-library gaps, kpc stub (0008), and dropping Apple-SoC-only exports (0009). |
| 0004 | platform, CPUs, power | Platform expert from the device tree (0016), the virtual timer IRQ (0017), the boot CPU driver (0018), physmap alignment padding (0011), iPhone X identity: `hw.machine` iPhone10,3, `hw.model` D22AP (0059), the other CPUs through PSCI (0065), all 8 cores (0080), `pid_hibernate` returning 0 as on iOS (0070), power off and reboot through PSCI (0099). |
| 0005 | crypto and random | kmem RNG without corecrypto (0013), an HMAC PRNG for the kernel (0014), AES-CBC (0020), MD5 (0027), SHA-1 (0032) and SHA-384/512 (0033) from BearSSL, SHA-256 for libkern (0023). |
| 0006 | pthread | libpthread built into the kernel (0019). |
| 0007 | root filesystem | mockfs ramdisk root (0021, 0022, 0024), built-in HFS+ (0026), an unsealed root volume (0029), a read-write root (0031), HFS link notes (0041), HFS rename-swap (0052). |
| 0008 | code signing | Trust cache runtime marked unavailable (0015), a built-in AMFI with no entitlement checks (0025), entitlements of platform binaries (0035), cs-signed (0036), the sandbox policy (0050), priv for work intervals (0064). |
| 0009 | UFS storage | The UFS host left running by the bootloader as the root disk (0028), writes (0030), DMA above 4 GB (0034), faster I/O (0069). `bsd/dev/veux_ufs.c` also holds the persistent console log and the calls that start the keys, touch, USB, Bluetooth, GPU and sampler drivers. All of its changes are here (from 0047, 0054, 0060, 0072, 0077, 0079, 0100). |
| 0010 | keystore | An AppleKeyStore stand-in (0038). |
| 0011 | diagnostics | Core dumps off by default (0039), short exec log (0042), crash reports on the console with registers, backtrace, reason, heap strings and fault region (0043, 0044, 0051, 0053, 0066), a `/dev/null` tee for named daemons (0048), an IOKit user-client trace (0049), the process sampler (0054, 0055), an IPv4 address and route trace (0082). |
| 0012 | watchdog | IOWatchdog (0040), with the PMU as primary (0045). |
| 0013 | input: touch and buttons | HID event services (0058), the keys and touch drivers (0060), touch power (0062), Goodix GENI packing (0063), touch edge (0071), touch bring-up on SE64: TLMM pull-ups, FIFO, GPI DMA, SMMU, software I2C, raw scale and GT9896 range (0084–0086, 0089–0095), volume up on GPIO1 (0096). Old 0087 and 0088 were dropped: the build had been skipping them because they no longer applied. |
| 0014 | display | IOSurface and IOMobileFramebuffer (0046), throttled present (0056), iPhone X display size (0061), cached surface lookup (0068), display power (0081), brightness (0098), the sampler hook in the framebuffer (from 0054). |
| 0015 | battery | SPMI access and the battery service (0062), the bq27z561 gauge and the bq25890 charger, polled every second (0097, 0106 in part, old 0108, old 0110). |
| 0016 | USB | DWC3 probe (0072), device mode with EP0 (0073), VBUS override (0074), Ethernet over USB, ECM (0075, 0076), live log (0079), link state (0083). |
| 0017 | Bluetooth | HCI bring-up (0077). |
| 0018 | GPU and RPM | Adreno 619 probe (0100), CX power and clocks (0101–0103), RPM GLINK probe, off unless `veuxrpm=1` (0104, 0105, 0108), the GX rail's regulator state read over SPMI (0112). |
| 0019 | console and boot screen | Framebuffer serial console (0003), early framebuffer debug kept after TTBR0 (0010, 0012), persistent console log (0047), console mute (0067). Quiet boot: no text unless `veuxconsole=1`, per-event logs only with `veuxverbose=1` (0106, 0107), the bootloader logo kept or the Apple logo drawn (0109, 0110), early boot markers hidden (0111). |
| 0020 | torch, charger, gauge | Flashlight on the LM36011 with volume-key combo and sysctl (0020, 0023, 0024, 0026, 0040), bq27z561 gauge reads and the charger's state to IOPMPowerSource (0021, 0024, 0040). |
| 0021 | thermal and CPU frequency | Temperature sensors (0021), EPSS CPU frequency and the FPS fix (0027). |
| 0022 | display timing | Panel timing and DPU dump (0025, 0025 fix), frame pacing (0027), auto-lock diagnostic (0056). |
| 0023 | GPU | Command processor start, SMMU bypass and stream setup, holi init, CP_MEM_WRITE fences, 266 MHz PLL, GX rail (0023, 0024, 0028-0037, 0039, 0046), the VeuxGPU submit service (0043), zap shader through PAS (0047), SMMU after zap (0049), RPM peek (0051). |
| 0024 | AMFI | Sandbox extension token (0038), dyld's AMFI policy call (0041). |
| 0025 | firmware loader | SCM calls (0044), PAS loader for the GPU zap, ADSP and modem, staged (0047, 0051, 0053, 0055), FAT reader and partition lookup for the modem's firmware (0059). |
| 0026 | SMEM, SMP2P, GLINK | SMEM and SMP2P (0052, 0055), GLINK to the ADSP (0057), sensors over QMI (0058), modem boot (0059). |
| 0027 | RPM | RPM offset scan (0022), RPM GLINK requests for the Bluetooth supplies, CX and RF clock (0060, 0061). |
| 0028 | Bluetooth power | Core clocks staged (0048), serial engine address (0049), one byte per TX word (0050), clock errno (0042). |
| 0029 | platform | RTC and platform expert additions (0020, 0042), registry-busy release (0045), 256 MiB I/O map (0054), SPMI helpers (0020, 0021, 0023), key combo (0026). |
| 0030 | GPU page tables | SMMU page tables for the GPU (0062, 0065, 0068 of 11/12/2026). Seen: k38, TRANSLATED. |
| 0031 | vibration | AW8624 driver, early start, TLMM pin base, `/dev/veux-haptic` (0063, 0066, 0067, 0069). Seen: k40, iOS haptics on the motor. |
| 0032 | Bluetooth firmware | SW_CTRL (0064), TLMM pin base (0067), firmware and NVM download from bluetooth_a (0070), HCI opcode wait (0071). Seen: k41, HCI 8. |
| 0033 | speaker probe | AW88261 probe on the charger's bus (0072, 0073, 0075), `veuxspk=1`. Seen: k45, two amplifiers. |
| 0034 | HakiosGPU service | msm-DRM-shaped GPU service for Mesa/Arcturus (0074, 0076). Seen: k45, service registers; not yet used by a program. |
| 0035 | haptic bus lock | AW8624 transfers under the gauge's bus lock (0077). Seen: k57, bluetoothd's exit from its fatal-error path ("LeSecurityManager hit a keychain problem"). |
| 0036 | display fit | iPhone X frame scaled onto the panel, `veuxfb_fit` (0078). Seen: k57, bluetoothd's exit from its fatal-error path ("LeSecurityManager hit a keychain problem"). |
| 0037 | Bluetooth to iOS | The controller handed to bluetoothd: service `bluetooth`, `com.apple.uart.sk.bluetooth`, `/dev/btwake` (HakiOS bt_host), `veuxbthost=1`. Seen: k49, service registered; bluetoothd not yet connected. |
| 0038 | display smoothing | Uniform scale with bars and bilinear smoothing, `veuxfb_fit=3`, `veuxfb_smooth=1`. Seen: k50, laggy. |
| 0039 | display full height | Default fit: all rows, middle `veuxfb_cols` (1105) columns, nearest pixel. Seen: k57, bluetoothd's exit from its fatal-error path ("LeSecurityManager hit a keychain problem"). |
| 0040 | GPU open after self-test | Programs' submissions refused until the kernel's own command buffer went through (an early veuxgputest stopped the CP: k43, k49, k50). Seen: k52, "open to programs: yes" after both kernel tests. |
| 0041 | diagnostics: exits, properties | With `veuxverbose=1` an `exit name[pid] status/signal` line per process; the `veuxiolog` trace also lists registry property reads (key, found or not, never the value), up to 1500 lines; the `veuxnull` tee drops lines that mention an address. Seen: k57, bluetoothd's exit from its fatal-error path ("LeSecurityManager hit a keychain problem"). |
| 0042 | GPU stuck dump | Once per boot, for a submission that does not finish: its first command buffer's address and words and the CP's IB1 position. Seen: k57, bluetoothd's exit from its fatal-error path ("LeSecurityManager hit a keychain problem"). |
| 0043 | USB HS PHY | The Synopsys femto PHY's power-on sequence with veux's tuning words, before the controller starts (`veuxusb=2`, `veuxusbphy=0` skips it): from boot_b nobody sets it up, and this bootloader refuses `fastboot boot`. The old probe's QUSB2 read is gone (wrong PHY). k55: the PHY's registers were already as the sequence leaves them (the bootloader sets it up); harmless. |
| 0044 | Bluetooth node properties | The rest of the iPhone X's own bluetooth node on the service (`compatible` bluetooth,n88, `device_type`, `vendor-id` 0x5ac, `product-id` 0x12a0, `supported-profiles`, `coex`); the IOKit trace also shows whole-table reads. k53: bluetoothd read transport-encoding and /product, then exited 1. k55: changed nothing; bluetoothd reads none of them (still transport-encoding, /product, exit 1). |
| 0045 | GPU buffers and the CPU cache | VeuxGPU and HakiosGPU clean and invalidate a program's buffers before a submission and after a wait. k53: the CP took veuxgputest's CP_MEM_WRITE as an opcode error (cp_int 0x1) though memory held it: the words were still in the CPU's cache. k55: needed but not enough (Arcturus's first submission still stops). |
| 0046 | GPU command buffers behind the tables | The kernel's MMU test also runs a command buffer at a translated address (as every program's is); a stuck submission's log shows the oldest one, its address translated, 16 words, and IB1/IB2. k55: the stuck one was Arcturus's first, at a translated address. Seen: k57, bluetoothd's exit from its fatal-error path ("LeSecurityManager hit a keychain problem"). |
| 0047 | USB pipe clock | Before the controller reset, the Qualcomm wrapper as Linux dwc3-qcom sets it for veux (`qcom,select-utmi-as-pipe-clk`): the UTMI clock as the pipe clock, and the VBUS session forced on (it came after endpoint 0 before). k52/k55: endpoint 0's first command timed out. Seen: k57, bluetoothd's exit from its fatal-error path ("LeSecurityManager hit a keychain problem"). |
| 0048 | exit backtrace | A process named in boot-arg `veuxexitbt` that calls exit() with a non-zero status gets the crash reporter's lines (registers, backtrace, slide). For bluetoothd, which exits 1 without a message. Seen: k57, bluetoothd's exit from its fatal-error path ("LeSecurityManager hit a keychain problem"). |
| 0049 | keychain key wrap | AppleKeyStore selectors 10/11 (aks_wrap_key/aks_unwrap_key) for securityd: an 8-byte tag and the key itself (no SEP: no protection, the keychain is as readable as the data partition). k57: securityd's wraps were unsupported, so no keychain item could be written and bluetoothd crashed on purpose. Not yet seen. |
| 0050 | GPU CP_MEMCPY sizes | Before the GPU opens to programs: CP_MEMCPY (as Arcturus sends it, with CP_WAIT_MEM_WRITES and CP_WAIT_FOR_ME) of 16 words at physical addresses and through the tables, then 0x400, 0x8000, 0xffff and 0x10000 words; the first that fails stops the rest. k57: Arcturus's 0x10000 + 0xe848-word copy never finished. Boot-arg `veuxgpumemcpy=0` skips it. Seen: k61, every size copied (0x10000 words in 0.7 ms): the size is not why Arcturus's copy hangs. |
| 0051 | sensor lookups retried | SUID lookups every 10 s for 2 minutes until the accelerometer is found; the first round also asks for gyro, mag, prox, ambient_light, pressure, sensor_temperature, registry and suid, and every answer logs how many sensors it has. k57: "accel" answered with none at t=100 ms, nothing later. Not yet seen. |
| 0052 | reboot with a reason | sysctl `kern.veuxreboot` (root): 0 normal, 1 fastboot, 2 recovery; writes the IMEM restart_reason word (0x0c12565c: 0x77665501/00/02, as Android's msm-poweroff) and restarts. Android also writes the PMK8350 SDAM byte 0x7148, which this does not (PMIC access stays read-only): whether the bootloader honours IMEM alone is unknown. For veuxsh's `reboot`. Seen: k61, `reboot fastboot` restarted the phone, which came back to iOS: the bootloader does not honour the IMEM word alone. |
| 0053 | GPU copies through the tables | The CP_MEMCPY test adds 0x400 and 0x10000 words between buffers behind the tables (65 pages each), then the same with the command buffer behind them too. A stuck submission's dump reads its CP_MEMCPY packets and counts the source and destination pages not mapped, and destination pages read-only. Seen: k63, every copy finished, and Arcturus's pages are all mapped and writable: the copies were never the problem (its CP_WAIT_FOR_IDLE is, see notes.md). |
| 0054 | reboot reason in the PMIC | The one PMIC write: PMK8350 (SID 6) SDAM byte 0x7148, bits 1-7, value 0/1/2 (none/recovery/bootloader, Linux's pon reasons), through the arbiter's read-write channel and only if that channel's owner is EE 0; address fixed, other values refused. Logs the byte before and after. kern.veuxreboot writes it with the IMEM word. Seen: k63, the write went through (byte 0 -> 0x4, read back 0x4), but the phone still came back to iOS (cold reset). |
| 0055 | GPU registers by sysctl | `kern.veuxgpureg` (root): write a register number (words, < 0x10000), read its value, live. `kern.veuxgpuregw` writes one { register, value }, only with boot-arg `veuxgpuregw=1`, every write logged. For veuxsh's `gpureg`/`gpuregw`: trying Linux's a6xx_hw_init settings without a kernel each time. Seen: k64, reads work (RBBM_STATUS 0xc00001 idle, 0xe01005 with a dispatch stuck). |
| 0056 | warm reset for a reason | A restart with a reason (kern.veuxreboot 1 or 2) tries PSCI SYSTEM_RESET2 / SYSTEM_WARM_RESET first, as Linux with reboot_mode=warm; the cold SYSTEM_RESET follows if the firmware returns. k63: cold reset with the reason in IMEM and the PMIC came back to iOS. Seen: k64, still back to iOS. |
| 0057 | GPU registers: GMU wrapper, guard | kern.veuxgpureg/-regw: 0x10000 + n is word n of the GMU wrapper (0x0596a000, where Linux's a6xx_sptprac_enable powers SP/TP on the A619 holi); 0xa600-0xbfff (VFD/SP/TP/HLSQ) refused unless bit 31 is set. k64 froze reading HLSQ_ADDR_MODE_CNTL (0xbe05): a block without power or clock. Seen: k65, the wrapper read SPTPRAC power control 0x778001 (off); word 0x10d0 (Linux's status) and SP_ADDR_MODE_CNTL (0xae01, even with SP/TP on) stalled the CPU. |
| 0058 | GPU: SP/TP power, programs below 4 GiB | At init, GMU wrapper word 0x81 (GMU_GX_SPTPRAC_POWER_CONTROL) = 0x778000, as Linux's a6xx_sptprac_enable on the A619 holi (boot-arg `veuxsptp=0` skips it). The programs' GPU range moves from 256 GiB to 1 GiB (0x40000000, 1 GiB), as Linux's ADRENO_QUIRK_4GB_VA for the A619. k65 by hand: with SP/TP on, RBBM_STATUS went 0xc00001 -> 0x1, CP_WAIT_FOR_IDLE ends, Arcturus's end_only dispatch completes; fill_id's stores (buffers at 0x40_xxxx_xxxx) did not land. Seen on k66: SP/TP powered at boot (0x778001 -> 0x778000), RBBM_STATUS 0x1, end_only completes; fill_id still writes none of its words at 1 GiB, so the range was not the cause. |
| 0059 | GPU registers: SMMU context bank | kern.veuxgpureg/-regw: 0x20000 + n is word n of the GPU SMMU context bank (FSR 0x16, FAR 0x18/0x19), to see whether a shader's stores fault. Not yet seen. |

## Order

Groups are applied in the order above. Because of dependencies it is not the order of the old numbers: the display
patch uses files that the input patch creates, and the console patch changes lines in many drivers. When the order
changes, check two things: every patch must apply with plain `git apply` on the staged base, and the resulting tree
must be the same as before.
