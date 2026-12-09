# XNU patches

The CI build (`.github/workflows/xnu.yml`, darwin-xnu-build) copies `*.sh` and `*.patch` from here. It runs every
`*.sh` first, from the XNU source root, then `git apply`s every `*.patch` in name order. **A patch that does not apply
is skipped with only a warning**, so a broken patch shows up as a missing feature, not as a failed build. Look for
"Skipping patch" in the build log.

There is one patch per component. While a feature is being worked on, each test step is its own patch after the last
one. When the feature works, the steps are merged into its component patch.

Base: xnu-8796.141.3. Since 9 December 2026 the patches are grouped by component. The old number of each piece is in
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

## Order

Groups are applied in the order above. Because of dependencies it is not the order of the old numbers: the display
patch uses files that the input patch creates, and the console patch changes lines in many drivers. When the order
changes, check two things: every patch must apply with plain `git apply` on the staged base, and the resulting tree
must be the same as before.
