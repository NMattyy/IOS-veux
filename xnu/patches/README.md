# XNU patches

The CI build (`.github/workflows/xnu.yml`, darwin-xnu-build) copies `*.sh` and `*.patch` from here. It runs every
`*.sh` first, from the XNU source root, then `git apply`s every `*.patch` in name order. **A patch that does not apply
is skipped with only a warning**, so a broken patch shows up as a missing feature, not as a failed build. Look for
"Skipping patch" in the build log.

Base: xnu-8796.141.3.

## One patch per component

Every file the port changes or adds belongs to exactly one patch, and that patch holds all of its changes. So the
patches do not depend on each other's lines, and any order applies. A component's whole history is one diff; the
steps it went through are in `notes.md` and in git history.

While a feature is being worked on, each test step is its own patch after the last one (0021, 0022...). When it is
done, the step goes into its component's patch.

Since 13 December 2026 the series is these 20 patches. It was regrouped from 0001-0063. The numbers in brackets
in the table below are those older numbers, as `notes.md` and older commits use them. Applied from scratch on the
staged base, the 20 patches give the same tree as 0001-0063 did: the k84 kernel, built from 0001-0063, is the same
source.

The test steps 0021-0047 of 13 December (k85-k101) went into their components the same day: applied from scratch, the
20 patches give the same tree as 0001-0020 plus 0021-0047 (the k102 kernel). In the table they are "steps 21-47";
`notes.md` and the commits of 13 December name them 0021-0047.

## Stage scripts

| Script | What it fetches |
|---|---|
| `0004-stage-bearssl.sh` | BearSSL, pinned commit: AES, MD5, SHA-1, SHA-384/512 (patch 0004) |
| `0005-stage-libpthread.sh` | Apple's libpthread-514.100.2, built into the kernel (patch 0005) |
| `0006-stage-hfs.sh` | Apple's hfs-627.100.6, built into the kernel (patch 0006) |

Comments in the sources still name them by older numbers (`0020-stage-bearssl.sh`, `0026-stage-hfs.sh`).

## Patches

| Patch | Component | What it does |
|---|---|---|
| 0001 | build lists | The lines every driver adds to the build and driver lists: `bsd/conf/files`, `iokit/conf/files.arm64`, `osfmk/conf/files.arm64`, `iokit/KernelConfigTables.cpp`, `config/MASTER*`, the Makefiles. They are in one patch because every component adds a line next to the others'. The code they name is in the other patches. |
| 0002 | toolchain fixes | Builds with a newer clang: a removed flag dropped, `UIO_STACKBUF` backported; fixes for the non-PAC (arm64, not arm64e) build. (0002, part of 0003) |
| 0003 | platform | The `VEUX` machine config: board config, `start.s`, FIQ/timer and `sleh` hooks, the open-source pmap, stubs for Apple-internal headers and closed-library gaps. The platform expert from the device tree, the boot CPU and the other 7 cores through PSCI, iPhone X identity (`hw.machine` iPhone10,3, `hw.model` D22AP), power off and reboot through PSCI. The SPMI bus to the PMICs. The framebuffer console and the quiet boot screen (logo kept or Apple logo, text only with `veuxconsole=1`). `kern.veuxreboot` with a reason: the IMEM word, PMK8350 SDAM 0x7148 and PM6125 PON 0x88f (the only PMIC writes). Seen: the reason is written and read back, but the bootloader still starts iOS. (0003, 0004, 0019, 0029, 0044, 0045) Steps 21: console boot-args on by default. |
| 0004 | crypto and random | kmem RNG without corecrypto, an HMAC PRNG for the kernel, AES-CBC, MD5, SHA-1 and SHA-384/512 from BearSSL, SHA-256 for libkern. (0005) |
| 0005 | pthread | libpthread built into the kernel. (0006) |
| 0006 | root filesystem | mockfs ramdisk root, built-in HFS+, an unsealed, read-write root volume, HFS link notes and rename-swap. (0007) Step 21: writable root by default. |
| 0007 | code signing | Trust cache runtime marked unavailable, a built-in AMFI with no entitlement checks, platform binaries' entitlements, cs-signed, the permissive sandbox policy, the sandbox extension token, dyld's AMFI policy call, Skywalk's privileges for the matching `com.apple.private.skywalk.*` entitlements. (0008, 0024, 0055) |
| 0008 | storage and firmware loader | The UFS host left running by the bootloader as the root disk, with writes, DMA above 4 GB and faster I/O. `veux_ufs.c` also holds the persistent console log and starts the other drivers. SCM calls and the PAS loader (GPU zap, ADSP, modem), MP_ASSIGN for shared buffers, the FAT reader and partition lookup for firmware. (0009, 0025, parts of 0050 and 0052) Steps 21, 43: storage defaults; MP_ASSIGN of the rmtfs buffer below 4 GiB. |
| 0009 | keystore | An AppleKeyStore stand-in, with key wrap/unwrap for securityd (an 8-byte tag and the key itself: no SEP, so no protection). (0010, 0042) |
| 0010 | diagnostics | Core dumps off by default, short exec log, crash reports on the console (registers, backtrace, reason, heap strings, fault region), a `/dev/null` tee for named daemons, an IOKit user-client and registry-read trace (`veuxiolog`), the process sampler, an IPv4 address and route trace, an `exit` line per process with `veuxdebug=1` (`veuxverbose=1` before 0021). (0011, 0039) Steps 21, 31, 36, 37: `veuxdebug=1` turns on the per-event log and traces; when backboardd ends on a signal SpringBoard is restarted too (`veuxbbpair=0`: off; k92: unlock and Control Center gestures work); a crash's pc and lr are traced to their Mach-O image (name, offset, UUID; found backboardd's early crash in Arcturus); exec and exit lines carry seconds since boot. |
| 0011 | watchdog | IOWatchdog, with the PMU as primary. (0012) |
| 0012 | input | HID event services, the volume and power keys, and the GT9896 touch screen on SE64 (power, GENI packing, GPI DMA, software I2C, edge, range). (0013) Steps 23, 28, 30: touch starts 3 s after boot (`veuxtouchdelay=45`: old); the touch service's `displayUUID` only with `veuxfbuuid=1` (with it iOS got no touch, k89-k90). |
| 0013 | display | IOSurface and IOMobileFramebuffer, iPhone X display size scaled onto the panel (`veuxfb_fit`, `veuxfb_smooth`), panel timing and frame pacing, display power, brightness, planes' bytes per row where 16.7 reads them. (0014, 0022, 0036, 0038, 0047) Steps 21, 24, 27, 30, 32, 33, 38, 39, 41, 42, 46: ten-bit and 'b3a8' surfaces made BGRA; IOMFBUUID only with `veuxfbuuid=1`; SwapWait returns once the swap is on the panel (at most 100 ms; `veuxfbwait=0`); the panel copy on its own thread (`veuxfbthread=0`), after waiting for every GPU submission (`veuxfbgpuwait=0`; k95: artifacts gone), split over 4 threads (`veuxfbcopythreads`, k96: 15 → 4.6 ms), making its source rows good itself (`veuxfbinval=0`); a minute's frames, copy time, GPU waits and SwapWait on the log; the surface seed read by the GPU (step 46). k97: 18.0 frames a second. |
| 0014 | battery, charger, torch, thermal | The battery service, the bq27z561 gauge and the bq25890 charger polled every second, IOPMPowerSource; with `veuxcharge=2` a 2 A input limit for every charger but a computer port (not yet seen). The LM36011 flashlight with a key combo and sysctl. Temperature sensors and EPSS CPU frequency. (0015, 0020, 0021, 0061) Step 21: thermal defaults. |
| 0015 | USB | The DWC3 controller in device mode with the femto PHY power-on, Ethernet over USB (ECM), the live log, link state. On a bus reset or a disconnect the data endpoints are ended and set up again at the next SET_CONFIGURATION (for a replug; not yet seen). (0016, 0041, 0062) Step 21: device mode on by default. |
| 0016 | RPM | RPM offset scan and GLINK requests for the Bluetooth supplies, CX and RF clock (`veuxrpmbt=1`; since 0021 always, unless `veuxbt=0`), 3 s after boot (`veuxrpmdelay`). (0018 in part, 0027, 0063 in part) Step 21: Bluetooth supplies on by default. |
| 0017 | Bluetooth | The WCN UART bring-up: clocks, serial engine, SW_CTRL, the ROM patch and NVM from bluetooth_a at 460800 baud (about 4.4 s), HCI. The controller handed to bluetoothd (`bluetooth` service, `/dev/btwake`, the iPhone X's node). The address published at boot in /chosen for MobileGestalt. The thread starts when the RPM acks the supplies. SpringBoard is restarted once if the controller comes after it. Seen: headphone audio plays; Control Center's toggle still dimmed on k83. (0017, 0028, 0032, 0037, 0049, 0051, 0058, 0059, 0060, 0063) Steps 21, 40: one flag `veuxbt`; no 3 s per bring-up step (`veuxbtstep=1`: old; k96: SpringBoard's restart at 13 s instead of 28 s). |
| 0018 | GPU | Adreno 619: CX/GX power and clocks, the command processor, SMMU page tables, zap shader through PAS, SP/TP power, the VeuxGPU submit service. The HakiosGPU service for Mesa/Arcturus with IOSurface buffers, and IOAcceleratorES for Metal (`veuxmetal=1`). Register reads through `kern.veuxgpureg`; SP/TP/HLSQ (0xa600-0xbfff) refused without bit 31. Seen: Metal blits from a program. (0018, 0023, 0030, 0034, 0040, 0046, 0053, 0057) Steps 21, 33, 39, 42, 44, 46: GPU on by default; HakiosGPU lets go of buffers of freed surfaces when its 1 GiB of addresses is full; `veux_gpu_submitted()` for the display; a buffer's caches made good once per submission that used it (`veuxgpucleanall=1`: old), and a surface's not at all at submit while its seed is unchanged (`veuxgpuseedskip=0`: old; not yet seen); a minute's submits, waits and cache work on the log; gfx3d at `veuxgpumhz` (default 532, at most 650, GX rail at the bootloader's 800 mV; k99: 585 MHz measured, no hang, about 12 ms of GPU a frame). |
| 0019 | modem and ADSP | SMEM, SMP2P, GLINK to the ADSP and the modem, sensor lookups over QMI, the modem's boot, the servreg locator and TFTP (files from modem_a), rmtfs with the EFS in RAM only (fsg and fsc never read; nothing ever written to any partition). (0026, 0043, 0048, 0050, 0052, 0054, 0056) Steps 22, 25, 26, 29, 34, 35, 43, 45, 47: the modem's SMP2P bits watched and its crash reason (SMEM 421) logged; rmtfs request 0x7 (single-SIM tag) answered 2 (`veuxsimtag`); iovec addresses physical; `veuxmsslow=1` slows replies for the disk log; modem_fs1/fs2 read read-only from modemst1/2 into RAM before the modem starts (`veuxefs=0`: blank; never written, contents never logged); the rmtfs buffer below 4 GiB (the modem uses 32-bit addresses: above, the SoC went to crash dump, k89-k96); TFTP writes under /readwrite kept in RAM only; TFTP reads with windows (wsize, at most 4) and up to 4 at once. k98: the modem ran 5 minutes, 52 QMI services, data channels open, no WLFW yet. k100: past the TFTP server check, reading its MCFG files, stopped by its watchdog on a two-block read (fixed by step 47, not yet seen). |
| 0020 | vibration and speaker | AW8624 haptics (`/dev/veux-haptic`, under the gauge's bus lock): iOS's haptics work. AW88261 amplifier probe (`veuxspk=1`): two amplifiers answer, no sound yet. (0031, 0033, 0035) Step 21: vibration on by default. |
| 0021 | modem: TFTP blocks and GLINK intents | k100: the modem's standing GLINK intents are 128 bytes, and a 4 KiB TFTP block waited for one asked for each time; the Pixel 3 port (same iOS, same modem family) found blocks above 1024 do not fit. TFTP blocks are now at most `veuxtftpblk` (default 1024), and the first 48 intents the remote gives and the first 24 we ask for are logged. Not yet seen. |
| 0022 | Wi-Fi: WLFW | the WLAN firmware's QMI control service (0x45), driven as ath10k qmi.c does for WCN3990 and the Pixel 3 port did: indications, host caps (32-bit, then 8-bit), MSA info for the region (0x86500000, 2 MiB, outside XNU's RAM; not assigned, as mainline's qcom,msa-fixed-perm for SM6375 says; `veuxwlanmsa=1` assigns it), MSA ready, capabilities, the board data bdwlan.XXX from modem_a by board id (read there, never copied), cal report, and on FW READY ath10k's copy-engine config and mission mode. TFTP reads from modem_a read ahead 32 KiB (the WLAN image is 3.9 MB). Only with `veuxwlan=1`; without it WLFW's arrival is logged. Not yet seen. |
| 0023 | display: the scaler in the DPU dump | for a scanout of iOS's own surfaces (no CPU copy): the boot-time DPU dump also reads VIG0's fetch, pixel-extension and QSEED3 scaler registers (version, op mode, steps, sizes, phase inits), CTL0's start and layer extension and LM0's border colour, as the bootloader left them. Read only. The bootloader's state (seen earlier): VIG0 scans the 1080x2400 splash at 0x85200000 out, LM0 1080x2400, INTF1's timing engine on (a video-mode panel). Not yet seen. |
| 0024 | GPU: where the cleaning goes; the DPU dump again | k104 (GPU at 533 MHz measured, Metal, 9 frames a second while used): about 40 MB of caches cleaned per submit, and step 46 skipped only 316 MB of 26 GB in a minute. The minute line now splits what is cleaned at submit into surfaces the CPU wrote and Arcturus's own buffers (with the largest). The boot-time DPU dump (step 23) came before the USB live log started: it is made again with the first frame-statistics line. Not yet seen. |
