# XNU patches

The CI build (`.github/workflows/xnu.yml`, darwin-xnu-build) copies `*.sh` and `*.patch` from here. It runs every
`*.sh` first, from the XNU source root, then `git apply`s every `*.patch` in name order. **A patch that does not apply
is skipped with only a warning**, so a broken patch shows up as a missing feature, not as a failed build. Look for
"Skipping patch" in the build log.

There is one patch per component. While a feature is being worked on, each test step is its own patch after the last
one. When the feature works, the steps are merged into its component patch.

Base: xnu-8796.141.3. Since 9 December 2026 the patches are grouped by component (0001-0019); since 11 December
2026 also the later ones (0020-0036, and 0037-0044 from the steps 0037-0059). The old number of each piece is in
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
| 0037 | Bluetooth to iOS | The controller handed to bluetoothd: service `bluetooth`, `com.apple.uart.sk.bluetooth`, `/dev/btwake` (HakiOS bt_host), `veuxbthost=1` (0037); the rest of the iPhone X's bluetooth node on the service: `compatible` bluetooth,n88, `device_type`, `vendor-id`, `product-id`, `supported-profiles`, `coex` (0044). Seen: k49, service registered; k61, bluetoothd stays alive. Bluetooth is still greyed out in Control Center and absent from Settings. |
| 0038 | display fit and smoothing | Uniform scale with bars and bilinear smoothing, `veuxfb_fit=3`, `veuxfb_smooth=1` (0038; k50: laggy); default fit: all rows, middle `veuxfb_cols` (1105) columns, nearest pixel (0039). |
| 0039 | diagnostics: exits | With `veuxverbose=1` an `exit name[pid] status/signal` line per process; the `veuxiolog` trace also lists registry property reads (key, found or not, never the value); the `veuxnull` tee drops lines that mention an address (0041). A process named in `veuxexitbt` that exits non-zero gets the crash reporter's lines (0048). Seen: k57, bluetoothd's exit traced to its fatal path ("LeSecurityManager hit a keychain problem"). |
| 0040 | GPU for programs | Programs' submissions only after the kernel's own command buffer went through (0040); once-per-boot dump of a stuck submission: its words, IB1/IB2, its CP_MEMCPY pages (0042, 0046, 0053); program buffers cleaned/invalidated around submissions (0045); CP_MEMCPY self-tests of every size, physical and through the tables, `veuxgpumemcpy=0` skips (0050, 0053); `kern.veuxgpureg`/`kern.veuxgpuregw` (`veuxgpuregw=1`) for live register reads/writes: GPU < 0x10000, GMU wrapper 0x10000 + n, SMMU context bank 0x20000 + n, VFD/SP/TP/HLSQ (0xa600-0xbfff) refused without bit 31 (0055, 0057, 0059); SP/TP powered at init through the GMU wrapper (GMU_GX_SPTPRAC_POWER_CONTROL = 0x778000, as Linux's a6xx_sptprac_enable; `veuxsptp=0` skips) and the programs' GPU range at 1 GiB (0058). Seen: k66, RBBM_STATUS idle (0x1), Arcturus's copies, fills, 40 buffers in flight and 16 MB at 472 MB/s pass, end_only completes; fill_id's 1024 stores reach UCHE (WRITE_REQUESTS_SP +0x400) but not the buffer. Seen on k68 with `veuxzap=1` (zap shader, GPU out of secure mode): Arcturus's whole test passes, fill_id writes 1024 of 1024 words; without the zap the stores are dropped inside the GPU (GBIF write beats 6). SMMU window (0059) seen: no fault for those stores. |
| 0041 | USB device | The femto PHY's power-on sequence before the controller starts (`veuxusb=2`, `veuxusbphy=0` skips) (0043); the Qualcomm wrapper's UTMI clock as pipe clock and the VBUS session forced on, before the controller reset (0047). Seen: k57+, enumerates as 1209:0001, network and live log over the cable. |
| 0042 | keychain key wrap | AppleKeyStore selectors 10/11 (aks_wrap_key/aks_unwrap_key) for securityd: an 8-byte tag and the key itself (no SEP: no protection, the keychain is as readable as the data partition) (0049). Seen: k61, securityd's wraps return 0 and bluetoothd no longer exits. |
| 0043 | sensor lookups retried | SUID lookups every 10 s for 2 minutes; the first round asks for many types and every answer logs its count (0051). Seen: k61, only "suid" answers with a sensor; the rest need the FastRPC registry. |
| 0044 | reboot with a reason | `kern.veuxreboot` (root): 0 normal, 1 fastboot, 2 recovery; writes the IMEM restart_reason word (0052), the PMK8350 SDAM byte 0x7148 (the only PMIC write, fixed address, owner EE 0 checked) (0054), and tries PSCI warm reset first (0056). Seen: k63/k64, the reason is written and read back, but the bootloader still starts iOS: reaching fastboot this way does not work. |
| 0045 | reboot reason in the PM6125 | kern.veuxreboot also writes the PM6125 PON's SOFT_RB_SPARE (SID 0, 0x88f; bits 7-1 the reason, bit 0 kept; only through our own EE 0 channel): the vendor DT's active PON is the PM6125's (qcom,power-on@800, qcom,system-reset), the PMK8350's are disabled and nothing names the SDAM cell. At boot, logs that byte and the PON reason registers 0x808-0x80c (read only). Seen on k69: `veuxsh reboot fastboot` wrote 0x4 (reads back 0x4) and the phone was in fastboot 3 s later. |
| 0046 | GPU: IOSurface buffers | HakiosGPU request 0x7e (HakiOS's surfaceBuffer): an IOSurface's pages (VeuxSurface, buffer or the panel's physical memory) entered into the GPU's address space as a buffer of the client, the surface held while it lives, one handle per surface; handle 0xffffffff in only describes it. Arcturus's iosurface/ycbcr probes asked for it (ENOSYS on k69). Seen on k70: a texture over an IOSurface drawn by the GPU and read back through IOSurfaceLock, 4096 of 4096 pixels right. |
| 0047 | IOSurface plane row bytes | A plane's bytes per row at +0x10 of its record in the lock result, where 16.7's IOSurfaceClientGetBytesPerRowOfPlane reads it (it was at +0x08: every plane answered 0). Not yet seen. |
| 0048 | modem: servreg locator and TFTP | On the modem's QRTR edge, what Linux's pd-mapper and tqftpserv give it: the service registry locator (0x40) answers GET_DOMAIN_LIST from the phone's modemr.jsn/modemuw.jsn (wlan/fw and kernel/elf_loader in msm/modem/wlan_pd, instance 180), and TFTP (0x1000) serves read requests from modem_a (read only; writes and missing files get a TFTP error), one block per ACK, blksize up to 4096, tsize/rsize/seek honoured. The GLINK poll no longer stops after 10 minutes. Host-tested with stubs; not yet seen. |
| 0049 | Bluetooth address for MobileGestalt | The controller's own address also in IODeviceTree /chosen mac-address-bluetooth0 and arm-io/uart1/bluetooth local-mac-address, set at boot (never in a file): libMobileGestalt's bluetooth capability is "an address of 6 bytes, not all zero" from those (then syscfg BMac); it was 0, and BluetoothManager/CoreBluetooth never asked bluetoothd. Not yet seen. |
| 0050 | modem: rmtfs in RAM | rmtfs (QMI 0x0e) on the modem's edge with a blank EFS kept in RAM only: no partition read or written (modemst1/2, fsg, fsc untouched); a 3 MiB contiguous shared buffer given to HLOS, MSS_MSA and NAV through SCM MP_ASSIGN (veux_scm_assign, as Linux qcom_scm_assign_mem). The modem's send path gets a 4-packet queue. Host-tested with stubs; not yet seen. |
| 0051 | MobileGestaltHelper asks again | Once the Bluetooth address is in /chosen, the kernel ends MobileGestaltHelper (SIGKILL; launchd starts it again on demand): it answers MobileGestalt's bluetooth key for every process and keeps its first answer, computed before the address existed. On k73, killing it by hand turned bluetooth from 0 to 1 and CoreBluetooth from unsupported (2) to unauthorized (3). Not yet seen from the kernel. |
| 0052 | modem: rmtfs buffer before the start | On k75 the GLINK poll thread stopped for good right after offering rmtfs, with no rmtfs line: the 3 MiB buffer and its TrustZone assignment now happen in the modem's start thread, before the modem runs, each step logged; every rmtfs request is logged on arrival; the announcements go to the modem's node 0 (as Linux's qrtr ns answers a HELLO) instead of the broadcast address. Not yet seen. |
| 0053 | planar surface: plane 0's rows | HakiosGPU's surface request answers a planar surface's first plane's bytes per row and start, not the surface's own (its width times the default element size): on k76 a 64x64 '420f' said 256, and the GPU read its 64-byte luma rows 256 apart (1792 of 4096 pixels right). Not yet seen. |
| 0054 | rmtfs: unknown requests unanswered | Seen on k76 with 0052: the modem opens /boot/modem_fs1 and modem_fs2 and takes the shared buffer, then sends request 0x7; our QMI_ERR_NOT_SUPPORTED stopped it. Like Linux's rmtfs, an unknown request is now logged and not answered. Not yet seen. |
| 0055 | Skywalk privileges by entitlement | The permissive Sandbox policy grants Skywalk's privileges (register user/kernel pipe, net-if, flow switch, low-latency channel, observe) to a process with the matching com.apple.private.skywalk.* entitlement, as iOS does. bluetoothd has register-user-pipe; refused (privilege 12000), its Bluetooth-audio channel was NULL and it crashed in os_channel_get_fd when headphones connected (k75, user report and crash log). Not yet seen. |
| 0056 | rmtfs: request 0x7 answered success | The modem's request 0x7 (after ALLOC_BUFF; not in Linux's rmtfs) stopped it both when refused (k76) and when left unanswered (k77): now a plain success with no data. Not yet seen. |
| 0057 | IOAcceleratorES for Metal | The service Metal.framework looks for a GPU on, under HakiosGPU; with boot-arg veuxmetal=1 it names Arcturus's plug-in (MetalPluginName ArcturusEngine, MetalPluginClassName ArcturusDevice). Seen on k79: Metal loads the plug-in; a blit through it is right. |
| 0058 | Bluetooth: SpringBoard restarted once | SpringBoard asks MobileGestalt for Bluetooth before the address is published (about 87 s) and keeps the answer: Control Center's Bluetooth stays dimmed. Once a boot, after MobileGestaltHelper, the kernel restarts it. Not yet seen. |
| 0059 | Bluetooth address at boot | The address is chosen in veux_bt_init, before launchd: tag 2 of the NVM file (image/apnv10.bin on bluetooth_a), else a random static one given to the controller later; put in /chosen at once, so MobileGestalt's bluetooth is true from SpringBoard's first question. When the controller runs, the restarts of 0051/0058 happen only if the address changed. Not yet seen. |
| 0060 | Bluetooth UART at 460800 for the download | The ROM patch (56 KB, 231 segments) and the NVM are sent at 460800 baud (EDL_SET_BAUDRATE 0xfc48, code 7, then the host's divider 1 of 7372800 Hz), then the UART goes back to 115200 for the hand-over. Boot-arg veuxbtbaud (0 or 115200: off); the download's time is logged. Not yet seen. |
| 0061 | Charger input limit 2 A for wall adapters | With veuxcharge=2, for every bq25890 input type but a computer's port (1) and OTG (7), REG00 IINLIM 2000 mA and EN_ILIM off; VINDPM takes it down for a weak charger. A 120 W charger gave about 2% in half an hour (500 mA limit). Not yet seen. |

## Order

Groups are applied in the order above. Because of dependencies it is not the order of the old numbers: the display
patch uses files that the input patch creates, and the console patch changes lines in many drivers. When the order
changes, check two things: every patch must apply with plain `git apply` on the staged base, and the resulting tree
must be the same as before.
