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
| 0003 | platform | The `VEUX` machine config: board config, `start.s`, FIQ/timer and `sleh` hooks, the open-source pmap, stubs for Apple-internal headers and closed-library gaps. The platform expert from the device tree, the boot CPU and the other 7 cores through PSCI, iPhone X identity (`hw.machine` iPhone10,3, `hw.model` D22AP), power off and reboot through PSCI. The SPMI bus to the PMICs. The framebuffer console and the quiet boot screen (logo kept or Apple logo, text only with `veuxconsole=1`). `kern.veuxreboot` with a reason: the IMEM word, PMK8350 SDAM 0x7148 and PM6125 PON 0x88f (the only PMIC writes). Seen: the reason is written and read back, but the bootloader still starts iOS. (0003, 0004, 0019, 0029, 0044, 0045) |
| 0004 | crypto and random | kmem RNG without corecrypto, an HMAC PRNG for the kernel, AES-CBC, MD5, SHA-1 and SHA-384/512 from BearSSL, SHA-256 for libkern. (0005) |
| 0005 | pthread | libpthread built into the kernel. (0006) |
| 0006 | root filesystem | mockfs ramdisk root, built-in HFS+, an unsealed, read-write root volume, HFS link notes and rename-swap. (0007) |
| 0007 | code signing | Trust cache runtime marked unavailable, a built-in AMFI with no entitlement checks, platform binaries' entitlements, cs-signed, the permissive sandbox policy, the sandbox extension token, dyld's AMFI policy call, Skywalk's privileges for the matching `com.apple.private.skywalk.*` entitlements. (0008, 0024, 0055) |
| 0008 | storage and firmware loader | The UFS host left running by the bootloader as the root disk, with writes, DMA above 4 GB and faster I/O. `veux_ufs.c` also holds the persistent console log and starts the other drivers. SCM calls and the PAS loader (GPU zap, ADSP, modem), MP_ASSIGN for shared buffers, the FAT reader and partition lookup for firmware. (0009, 0025, parts of 0050 and 0052) |
| 0009 | keystore | An AppleKeyStore stand-in, with key wrap/unwrap for securityd (an 8-byte tag and the key itself: no SEP, so no protection). (0010, 0042) |
| 0010 | diagnostics | Core dumps off by default, short exec log, crash reports on the console (registers, backtrace, reason, heap strings, fault region), a `/dev/null` tee for named daemons, an IOKit user-client and registry-read trace (`veuxiolog`), the process sampler, an IPv4 address and route trace, an `exit` line per process with `veuxdebug=1` (`veuxverbose=1` before 0021). (0011, 0039) |
| 0011 | watchdog | IOWatchdog, with the PMU as primary. (0012) |
| 0012 | input | HID event services, the volume and power keys, and the GT9896 touch screen on SE64 (power, GENI packing, GPI DMA, software I2C, edge, range). (0013) |
| 0013 | display | IOSurface and IOMobileFramebuffer, iPhone X display size scaled onto the panel (`veuxfb_fit`, `veuxfb_smooth`), panel timing and frame pacing, display power, brightness, planes' bytes per row where 16.7 reads them. (0014, 0022, 0036, 0038, 0047) |
| 0014 | battery, charger, torch, thermal | The battery service, the bq27z561 gauge and the bq25890 charger polled every second, IOPMPowerSource; with `veuxcharge=2` a 2 A input limit for every charger but a computer port (not yet seen). The LM36011 flashlight with a key combo and sysctl. Temperature sensors and EPSS CPU frequency. (0015, 0020, 0021, 0061) |
| 0015 | USB | The DWC3 controller in device mode with the femto PHY power-on, Ethernet over USB (ECM), the live log, link state. On a bus reset or a disconnect the data endpoints are ended and set up again at the next SET_CONFIGURATION (for a replug; not yet seen). (0016, 0041, 0062) |
| 0016 | RPM | RPM offset scan and GLINK requests for the Bluetooth supplies, CX and RF clock (`veuxrpmbt=1`; since 0021 always, unless `veuxbt=0`), 3 s after boot (`veuxrpmdelay`). (0018 in part, 0027, 0063 in part) |
| 0017 | Bluetooth | The WCN UART bring-up: clocks, serial engine, SW_CTRL, the ROM patch and NVM from bluetooth_a at 460800 baud (about 4.4 s), HCI. The controller handed to bluetoothd (`bluetooth` service, `/dev/btwake`, the iPhone X's node). The address published at boot in /chosen for MobileGestalt. The thread starts when the RPM acks the supplies. SpringBoard is restarted once if the controller comes after it. Seen: headphone audio plays; Control Center's toggle still dimmed on k83. (0017, 0028, 0032, 0037, 0049, 0051, 0058, 0059, 0060, 0063) |
| 0018 | GPU | Adreno 619: CX/GX power and clocks, the command processor, SMMU page tables, zap shader through PAS, SP/TP power, the VeuxGPU submit service. The HakiosGPU service for Mesa/Arcturus with IOSurface buffers, and IOAcceleratorES for Metal (`veuxmetal=1`). Register reads through `kern.veuxgpureg`; SP/TP/HLSQ (0xa600-0xbfff) refused without bit 31. Seen: Metal blits from a program. (0018, 0023, 0030, 0034, 0040, 0046, 0053, 0057) |
| 0019 | modem and ADSP | SMEM, SMP2P, GLINK to the ADSP and the modem, sensor lookups over QMI, the modem's boot, the servreg locator and TFTP (read only, from modem_a), rmtfs with a blank EFS in RAM only (modemst1/2, fsg, fsc never read or written). Seen: the modem stops after rmtfs request 0x7. (0026, 0043, 0048, 0050, 0052, 0054, 0056) |
| 0020 | vibration and speaker | AW8624 haptics (`/dev/veux-haptic`, under the gauge's bus lock): iOS's haptics work. AW88261 amplifier probe (`veuxspk=1`): two amplifiers answer, no sound yet. (0031, 0033, 0035) |
| 0021 | boot-args: what works on by default | Writable disk and root, no kernel text over iOS, full CPU speed, USB device mode, vibration, GPU started (when the payload has its firmware: SQE, zap, page tables), ADSP (when the payload has its firmware), Bluetooth under one flag `veuxbt` (was `veuxrpmbt`, `veuxbtfw`, `veuxbthost`). `veuxdebug=1` turns on the per-event log, the process traces on their default lists and the disk log every second; without it the traces are off. Each old flag still turns its part off (`=0`). Not yet seen. |
| 0022 | modem: crash reason | After the modem is ready, its SMP2P `slave-kernel` bits are watched for 30 minutes (every change logged "VEUX MODEM:"); on the fatal bit, and 60 s and 600 s after ready, the crash reason the modem writes in SMEM item 421 (global heap) is logged, printable characters only. Read only. Not yet seen. |
| 0023 | touch after 3 s | The touch driver starts 3 s after boot instead of 45: the wait was there while its bus access could hang the SoC. `veuxtouchdelay=45` is the old timing. Not yet seen. |
| 0024 | ten-bit surfaces as BGRA | IOSurfaces asked for as 'w30r', 'w30R', 'l10r' (ten bits a colour) are made plain BGRA, and 'b3a8' (XR colour plus an alpha plane, the screen's surfaces once CoreAnimation draws with Metal) one plane of BGRA, as HakiOS's MiniIOSurface does: the framebuffer and the Metal plug-in work in BGRA. k85: backboardd on Metal swapped 'b3a8' surfaces and drew nothing. Not yet seen. |
| 0025 | modem: single-SIM tag | rmtfs request 0x7 is Xiaomi's single-SIM tag: answered success with TLV 0x10, one byte, 2 (dual SIM), as the phone's vendor rmt_storage does when ro.miui.singlesim is not "1"; `veuxsimtag=N` sends N. k86: our empty answer made the modem stop with "single sim tag invalid". k88: answered 2, the modem went on to read its EFS. |
| 0026 | modem: rmtfs read/write addresses | the iovec's phys_offset is the piece's physical address in the shared buffer, as Linux's rmtfs reads it (minus the buffer's start), not an offset; a piece outside is logged. k88: the first EFS read was refused and the modem stopped ("rmts_read_iovec failed"). k89: both EFS reads answered; within a second the whole SoC went to crash dump. |
| 0027 | display: IOMFBUUID | AppleCLCD gets a fixed, made-up IOMFBUUID: with Metal backboardd builds the IOMFB display and reads it, and system gestures come through touch streams named by display UUID. k87: taps worked, edge gestures did not, IOMFBUUID was missing. `veuxfbuuid=0` leaves it out. k89: backboardd read it (OSSymbol), then no touch reached iOS: see 0028. |
| 0028 | touch: displayUUID | the touch service gets `displayUUID`, the same UUID as the display's IOMFBUUID (0027), so backboardd ties the digitizer to the display. k89: backboardd asked for it, found none, and dropped every touch. k90: backboardd read both, and still no touch reached iOS. |
| 0029 | modem: slow replies for the disk log | `veuxmsslow=1`: 1.5 s before every packet to the modem, so each request's lines reach the disk log (ufslogsecs=1) before the modem goes on. For finding the last step before k89's crash dump. Off by default. |
| 0030 | display UUIDs off | 0027 and 0028 off unless `veuxfbuuid=1`: with them (k89, k90) iOS got no touch at all on Metal; also none in software with them (k90). k91: touch back. |
| 0031 | SpringBoard restarts with backboardd | when backboardd ends on a signal, the kernel restarts SpringBoard too (`veuxbbpair=0`: off). SpringBoard registers its system-gesture touch streams with the backboardd it finds at start; k87 and k91 (Metal): the first backboardd crashed early, SpringBoard stayed, taps worked and no edge gesture did; after a later crash took both, the gestures worked (the user). k92: the kernel restarted SpringBoard after backboardd's early crash; unlock and Control Center by gesture work (the user's video). |
| 0032 | display: SwapWait waits | IOMobileFramebufferSwapWait (selector 6) returns once the timer has copied that swap (or a later one) to the panel, at most 100 ms; it answered at once, and the copy caught buffers CoreAnimation was already clearing and drawing again (k87-k91 on Metal: black frames, black bands). The first 12 calls' arguments are logged. `veuxfbwait=0`: as before. Not yet seen. |
| 0033 | GPU: buffers of freed surfaces let go | when the 1 GiB of GPU addresses is full, HakiosGPU drops the buffers of IOSurfaces no one has any more (Arcturus keeps their handles after CoreAnimation frees them) and tries again; the handles stay taken until closed. k91: request 0x7e answered kIOReturnNoResources, Arcturus refused the texture, backboardd aborted three times in an hour. k92: no refusal in the log. |
| 0034 | modem: EFS from modemst1/2, in RAM | modem_fs1 and modem_fs2 are read once from the phone's own modemst1 and modemst2 into RAM, as Android's rmt_storage gives them (the user's permission): read-only, never written back, nothing of their contents logged (only how much was read). modem_fsg and modem_fsc stay blank. k89, k91: with both blank the modem read one sector of each and the whole SoC went to crash dump. `veuxefs=0`: blank. k92: read at the modem's OPEN; it took long, the modem sent OPEN again and took the SoC to crash dump before the answer: see 0035. |
| 0035 | modem: EFS read before the modem starts | modemst1/2 are read into RAM in veux_rmtfs_prepare, before TrustZone starts the modem, so OPEN is answered at once; the limit is 8 MiB, their size. Not yet seen. |
| 0036 | crash log: the image | a crash's pc and lr outside the shared cache are traced back to their Mach-O header: its address, the offset, the UUID and the dylib's id. k87-k92: the first backboardd crashed every boot in an image outside the shared cache, at the same offsets; which one was not known. |
| 0037 | log: times in exec and exit | the exec and exit lines carry the seconds since boot, to see where boot time goes (the live log had no times). |
| 0038 | display: the panel copy on its own thread | the 16 ms CPU copy to the panel ran inside the vsync timer, on every second tick; with SwapWait (0032) holding CoreAnimation until its frame is copied, k93 drew 10 frames a second with the GPU busy 25%. Now a thread copies each swap as it comes (at most `veuxfb_hz` a second) and vsync stays at 60 Hz. `veuxfbthread=0`: the old way. k94: the frames came no faster (7.4 a second, the swaps themselves were that few) and the user saw more artifacts: the copy now came before the GPU had drawn the frame (0039). |
| 0039 | display: wait for the GPU before the copy | a swap comes when CoreAnimation has handed the frame to the GPU, not when it is drawn; the copy now first waits (at most 100 ms) for every GPU submission made so far, and the timer's copy skips a tick while the GPU is busy. The minute's line counts the waits. `veuxfbgpuwait=0`: no wait. k95: the copy waited for the GPU 589 times of 614 (15.6 ms on average) and the user saw the artifacts gone. |
| 0040 | Bluetooth: no 3 s per step | each of the 6 bring-up steps waited 3 s (a debugging aid for the disk log): 18 s of every boot, the Bluetooth address and the SpringBoard restart it brings at 28 s (k95: timed). `veuxbtstep=1` brings the waits back. k96: the restart at 13 s. |
| 0041 | display: the scaled copy on four threads | the panel copy (1125 to 1080 columns, blended) took 15 ms on one core; its rows are now shared with three helper threads. `veuxfbcopythreads=N` (1-8, default 4). k96: copy 4.6 ms (15 before); still 10.3 frames a second. |
| 0042 | GPU: caches once per use | after every fence wait HakiosGPU cleaned the caches of every buffer the GPU had ever used (their fence stays set): with the window server's 11 MB surfaces, hundreds of MB a frame. Now a buffer once after each submission that used it (`veuxgpucleanall=1`: as before); the panel copy makes the source rows it reads good itself (`veuxfbinval=0`: not). The log gets a minute's submits, waits and cache work, and SwapWait's calls and timeouts. Not yet seen. |
