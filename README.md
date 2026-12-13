# iOS 16 on the Redmi Note 11 Pro 5G (`veux`)

iOS 16.7.16 (iPhone X build 20H392) on the Xiaomi Redmi Note 11 Pro 5G (`veux`, 2201116SG / 2201116SR, Snapdragon 695 / SM6375).

## How does it work
- A small boot shim, flashed in place of Android's boot image;
- A XNU kernel patched for this phone and built by GitHub Actions;
- An iOS root filesystem, written to the `userdata` partition.

Based on [abujcec/ios-port-veux](https://github.com/abujcec/ios-port-veux), which is built on ios-sweet: this repository
holds the parts of it that boot this phone, plus our fixes.

Tracker: https://hackios.appaiproxy.com/device/redmi-note-11-pro-5g · Diary: [notes.md](notes.md)

## What works
| What | State |
| --- | --- |
| Boot to the lock screen and the Home Screen | Works; the first boot of a new root takes ~15-25 min, later boots about a minute (k95, 13/12/2026: SpringBoard starts 7.6 s after the kernel, the bootloader takes about 1 s) |
| CPU | All 8 cores; the clock follows the load (governor, k126), lower with the screen off; temperature limits |
| GPU (Adreno 619), Metal | In progress: with `veuxmetal=1 metal_ws=1` iOS's interface is drawn by the GPU through Metal (HakiOS's Arcturus engine, `ARCTURUS=1` in the root build): lock screen, Control Center, Home Screen and Settings, no artifacts since k95 (seen by the user). About 20 frames a second in use (k121, 13/12/2026, the kernel's own count: 20.5-20.7 a second over a minute; the user: "20 fps at most"): the GPU runs at 532 MHz (`veuxgpumhz`), and with `veuxfbflip=1` the display shows backboardd's frames directly, with no CPU copy (k117: 717 flips, 0 copies). Safari draws through Metal with `metal_procs=com.apple.WebKit.GPU` (k117: pages show, with light artifacts that came from the GPU running out of addresses; the fix, xnu 0018, is not confirmed yet). Other apps still draw in software. Without the boot-args the CPU draws everything, as before |
| Wi-Fi, Modem | In progress: the modem boots (`veuxmodem=1`), reads its EFS (read-only, in RAM) and runs the WLAN firmware. With `veuxwlan=2` the kernel brings the radio up and scans (5-7 networks heard, k113), and iOS's wifid runs and talks to the driver (k116). The user joined their WPA2 network from Settings and Safari loaded pages (k117). 2.4 GHz only (no 5 GHz yet), and Settings lists only the joined network although the radio hears 5-7 (k119). Mobile data and calls: not working |
| Display | Works, auto-lock too; about 26 fps with Metal in every app (k124). The panel sleeps with the screen off (k126) and a tap wakes it (k126). Brightness after a wake: fixed in k130, not yet seen; auto-brightness does not work |
| Touch (Goodix GT9896) | Works |
| Buttons (Power, Volume up, Volume down) | Work |
| Bluetooth (Qualcomm WCN39xx) | Works: pairs with a phone and with headphones, which play audio (on by default, `veuxbt=0` turns it off). When the controller is up the kernel restarts SpringBoard once, so that the Control Center toggle works (a short restart during boot is normal). With Wi-Fi on (`veuxwlan=2`), devices connected late or not at all while scans were active (k119); with passive scans headphones connect, but play no sound while Wi-Fi is joined (k121) |
| Battery level, Charging | Battery level and charger state work; normal charging works, fast charging doesn't |
| Camera | Not working |
| Sound, Mic | In progress: Bluetooth headphones play; mediaserverd crashed on every video (fixed in k130, not yet seen); the speaker's DSP channel is opened (not yet seen); mic not done |
| Vibration (AW8624) | Working: iOS haptics drive the motor (on by default, root built with `AUDIO=1`); on/off only, no waveform shaping |
| Sensors | Not working: the ADSP answers with no sensors (its registry over FastRPC is not done); the proximity sensor is behind it |
| Temperatures | Work |
| Date and time | Work |
| Torch | Works: press Volume up + Volume down together to turn it on or off (iOS has no torch button here) |
| Power off | Works from Settings (General, Shut Down); holding Volume up + Power does not open the power-off menu yet |

## What is in this repository

| Path | What |
| --- | --- |
| `.github/workflows/xnu.yml` | builds the kernel on GitHub's macOS runners (Intel) |
| `.github/workflows/xnu-intel-cache.yml` | the same build with a compiler cache kept between runs (Intel) |
| `.github/workflows/xnu-arm.yml` | the same build on an Apple Silicon runner |
| `xnu/patches/` | the XNU patches for veux, one per component ([xnu/patches/README.md](xnu/patches/README.md)) |
| `shim/` | the boot shim that loads XNU from Android's boot image format ([docs/shim.md](docs/shim.md)) |
| `tools/` | the PC's tools: device tree and payload, the root builder, the log reader, the USB command client ([docs/tools.md](docs/tools.md)) |
| `userland/` | programs that run inside iOS: the vibration driver, BlueTool's stand-in, veuxsh, and tests ([docs/userland.md](docs/userland.md)) |
| `docs/` | what each folder and file does ([docs/README.md](docs/README.md)), and every boot-arg ([docs/boot-args.md](docs/boot-args.md)) |
| [notes.md](notes.md) | what worked, day by day |

The repository holds sources only. Nothing built goes into git, and nothing from Apple or Xiaomi either:
no IPSWs, DMGs, device trees, boot images, or logs from the phone.

## The guide

You need:

- A veux with an **unlocked bootloader** (Xiaomi's unlock erases the phone once);
- A Linux PC (tested: Fedora 45, x86_64) with ~45 GB free, a USB cable and sudo;
- A GitHub account (the kernel builds on GitHub's free macOS runners);
- About 2 hours, most of it waiting.

> **This erases Android.** Step 6 overwrites `userdata` (all your data) and slot b's `boot`. To go back, flash a ROM
> again (see "Back to Android"). Nothing here touches the modem, `persist` or the bootloader.

### 1. Host tools

```sh
sudo dnf install android-tools hfsplus-tools rsync gcc-aarch64-linux-gnu binutils-aarch64-linux-gnu \
    python3 7zip cmake gcc-c++ fuse3 fuse3-devel bzip2-devel zlib-devel git
```

Also install [blacktop/ipsw](https://github.com/blacktop/ipsw) (tested 3.1.756) and the [GitHub CLI](https://cli.github.com/),
then sign in with `gh auth login`.

**apfs-fuse:** distribution packages are usually too old to read iOS 16 because they lack LZBITMAP. With an old one,
the root ends up with tens of thousands of empty files and never gets past the Apple logo. Build the current one:

```sh
git clone --recursive https://github.com/sgan81/apfs-fuse.git ~/veux/apfs-fuse && cd ~/veux/apfs-fuse
git checkout 66b86bd
sed -i '0,/#include/s//#include <cstdint>\n#include/' ApfsLib/PList.h      # GCC 13+
mkdir build && cd build
cmake -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DCMAKE_BUILD_TYPE=Release ..     # CMake 4
make -j"$(nproc)" && install -m755 apfs-fuse ~/.local/bin/apfs-fuse
command -v apfs-fuse        # must print ~/.local/bin/apfs-fuse
```

### 2. iOS files

Download the iPhone X (iPhone10,3) **iOS 16.7.16 (20H392)** IPSW from Apple, for example with
`ipsw download ipsw --device iPhone10,3 --build 20H392`. Then:

```sh
mkdir -p ~/veux/ipsw && cd ~/veux/ipsw
unzip -j PATH/TO/iPhone10,3,iPhone10,6_16.7.16_20H392_Restore.ipsw \
    087-86698-044.dmg 087-86593-047.dmg 087-86715-047.dmg Firmware/all_flash/DeviceTree.d22ap.im4p \
    'Firmware/all_flash/applelogo@3x~iphone.im4p'
```

The three DMGs are the OS, the SystemOS cryptex and the AppOS cryptex. If your IPSW uses other names,
`BuildManifest.plist` lists them. `DeviceTree.d22ap.im4p` is the iPhone X device tree, and
`applelogo@3x~iphone.im4p` is the Apple logo shown while the phone starts.

### 3. Fork, and build the kernel with GitHub Actions

Fork this repository on GitHub. Keep the fork public: public repositories get free macOS minutes. Then:

```sh
git clone https://github.com/YOU/IOS-veux ~/veux/IOS-veux && cd ~/veux/IOS-veux
gh workflow run xnu.yml -R YOU/IOS-veux --ref main
gh run list -R YOU/IOS-veux -w xnu.yml -L 1      # ~15 minutes; wait for "completed success"
gh run download RUN_ID -R YOU/IOS-veux -n veux-kernel -D ci/veux-kernel
file ci/veux-kernel/kernel.development.veux.unstripped   # "Mach-O 64-bit arm64 executable"
```

A push to `main` that changes `xnu/patches/` also starts a build in each of the three workflows; any of them gives the
same `veux-kernel` artifact. Starting a new run of a workflow cancels its run in progress. Compiling takes:

| Workflow | Compiling | Notes |
| --- | --- | --- |
| `xnu.yml` | ~15 min | Intel; always gets a machine |
| `xnu-intel-cache.yml` | ~8.5 min once its cache is filled | Intel; the first run fills the cache (~15 min) |
| `xnu-arm.yml` | ~5–7 min | Apple Silicon; GitHub sometimes has no arm64 machine free, and the run is cancelled after 15 minutes of waiting |

Use the kernel of whichever finishes first.

### 4. The boot image

```sh
# Linux device tree of veux (Mu-Silicium's copy)
mkdir -p dtb/boot_unpacked
curl -L -o dtb/boot_unpacked/dtb https://github.com/Project-Silicium/Mu-Silicium/raw/e51cd877/Resources/DTBs/veux.dtb

# Apple device tree, from the iPhone X one
mkdir -p research/ipsw-x
ipsw img4 im4p extract ~/veux/ipsw/DeviceTree.d22ap.im4p -o research/ipsw-x/d22ap.adt
python3 tools/mkadt.py shim/out/veux.adt --highmem

# kernel + device tree + boot-args -> shim boot image
python3 tools/mkpayload.py ci/veux-kernel/kernel.development.veux.unstripped shim/out/veux.adt shim/out/payload.bin \
    --logo ~/veux/ipsw/applelogo@3x~iphone.im4p \
    --gpufw ~/veux/gpu-fw/a630_sqe.fw --zapfw ~/veux/gpu-fw/a615_zap.mdt \
    --adspfw ~/veux/modem-fw/image/adsp.mdt \
    --cmdline 'debug=0xc serial=3 cpus=8 keepsyms=1 -enable_kprintf_spam -noprogress'
# Everything else is a kernel default (the root partition, Metal in every app, Wi-Fi, the GPU, standard charging...:
# the list is in docs/boot-args.md, under veuxdefaults). A boot-arg written on this line wins over its default.
(cd shim && ./build.sh ../shim/out/payload.bin)      # -> shim/out/shim-boot.img (~22 MB)
python3 tools/unpack_bootv2.py shim/out/shim-boot.img shim/out/check && cmp shim/out/check/ramdisk shim/out/payload.bin
```

What works is on by default: the writable disk and root, full CPU speed, the touch range, USB networking, vibration,
Bluetooth, and the GPU and ADSP when their firmware is given (`--gpufw`, `--zapfw`, `--adspfw`). A kernel older than
xnu 0021 also needs `ufsrw=1 rootrw=1 veuxfb_noconsole=1 veuxtouchrawx=8640 veuxtouchrawy=19200 veuxcpufreq=1` in
the line above. All the boot-args are in [docs/boot-args.md](docs/boot-args.md).

The GPU firmware (`--gpufw`, `--zapfw`: `a630_sqe.fw`, and `a615_zap.mdt` with its `.bNN` files) is your phone's own,
from its vendor partition ([docs/shim.md](docs/shim.md)), never from this repository. The ADSP firmware (`--adspfw`: `image/adsp.mdt` with its `.bNN` files, which the modem and so Wi-Fi need) is your phone's own too, from its modem partition (`modem_a`, a FAT image: copy its `image` folder), never from this repository. The boot-args you are most likely to change:

| Boot-arg | What it does |
| --- | --- |
| `veuxmetal=1 metal_ws=1` | the interface drawn by the GPU through Metal (needs the GPU firmware and ArcturusEngine in the root, step 5); leave both out to draw with the CPU |
| `veuxfb_hz=N` | at most N frames a second copied to the panel (30 above; 60 for more, at more CPU) |
| `veuxrtcoffset=N` | your phone's clock offset, so iOS starts with the right date ([Date and time](#date-and-time)) |
| `veuxsh=1` | the USB command server for `tools/veuxsh.py` (needs a root built with `VEUXSH=1`) |
| `veuxdebug=1` | a detailed log (see step 7) |
| `veuxmodem=1` | starts the modem (needed for Wi-Fi) |
| `veuxwlan=2` | Wi-Fi: the radio and iOS's Wi-Fi (needs `veuxmodem=1`; ready about 3 minutes after boot) |
| `veuxfbflip=1` | the display shows backboardd's frames directly, with no CPU copy |
| `metal_procs=com.apple.WebKit.GPU` | Safari's pages drawn through Metal too (with `veuxmetal=1 metal_ws=1`); without it they stay black on Metal |

### 5. The iOS root

```sh
cd ~/veux/IOS-veux
SDK=~/veux/sdk/iPhoneOS16.5.sdk SIZE=43000M SYSTEM_APPS=1 bash tools/build-ios-root.sh . \
    ~/veux/ipsw/087-86698-044.dmg ~/veux/ipsw/087-86593-047.dmg ~/veux/ipsw/087-86715-047.dmg ~/veux/out
```

Run it as your normal user, **not** with `sudo` in front; it asks for the password itself. The script:

1. builds an HFS+ image of `SIZE` (default 20 GB) from the three DMGs;
2. applies the veux tweaks (with `SYSTEM_APPS=1`, also moves the removable system apps into `/Applications`) and
   installs the VeuxAudio plug-in, which gives iOS its vibrations (built with LLVM clang against the public iOS 16.5
   SDK from theos/sdks, set as `SDK`; `AUDIO=0` leaves it out) and ArcturusEngine, the GPU's Metal plug-in (used only
   with boot-args `veuxmetal=1 metal_ws=1`; `ARCTURUS=0` leaves it out; its build fetches HakiOS's Arcturus with git);
3. checks for empty files;
4. runs fsck;
5. writes the sparse image.

A good run ends with:

```
empty regular files: <a few hundred>; dyld .symbols: 592101376 bytes
fsck -n: only the known journaled volume-header false positive (accepted)
DONE: fastboot -S 512M flash userdata .../ios16-root.simg
```

If the empty-file check fails, you are using the old `apfs-fuse` (see step 1). Only Linux has produced a working
root so far.

Two options:

- `SIZE=` is the size of the iOS volume, which iOS shows as the phone's capacity. It can be as large as the
  `userdata` partition less 16 MiB (the kernel keeps its log in the last 4 MiB of it). The kernel log gives the
  partition size in a line like `VEUX UFS: "userdata" on LUN 0: ... 43083 MiB`: that is a 64 GB veux, and
  `SIZE=43000M` fits it. The rest of the 64 GB holds Android's partitions.
- `SYSTEM_APPS=1` makes Calendar, Notes, Weather, Clock, Calculator, Mail, Maps and the other removable system apps
  (34) appear. iOS ships them in `/private/var/staged_system_apps` and installs them by data migration on the first
  boot, which this root skips (it takes about an hour). Without the option only Settings, App Store, Safari, Phone and
  Photos appear.

### 6. Flash and boot

Put the phone in fastboot (hold Power + Volume down), then:

```sh
fastboot -S 512M flash userdata ~/veux/out/ios16-root.simg     # ~5 min, ERASES userdata
```

Fastboot usually stops answering after this flash. Hold Power + Volume down until the fastboot screen comes back, then:

```sh
fastboot flash boot_b ~/veux/IOS-veux/shim/out/shim-boot.img
fastboot set_active b
fastboot reboot
```

Kernel text scrolls, then the Apple logo appears.

- **The first boot of a new root stays on the Apple logo for about 20–25 minutes** while iOS builds its app database.
  Leave the phone alone.
- Later boots reach the lock screen in about a minute.
- Touch starts 3 s into iOS's boot (45 s with a kernel before xnu 0023).
- To get back to fastboot at any time, hold Power + Volume down.

### 7. Reading the kernel log

The kernel keeps its log at the end of the `userdata` partition, and the next iOS boot overwrites it. To read it,
boot the phone into any recovery that gives adb a root shell before iOS starts again, then run:

```sh
cd ~/veux/IOS-veux && tools/veux-log-pull.sh logs/boot.txt      # read-only
```

By default the phone shows no kernel text on the screen (a panic still does), and the log keeps only one-time lines
and errors. Every boot-arg is described in [docs/boot-args.md](docs/boot-args.md). To get more, add these boot-args to the `--cmdline` in step 4 and rebuild the boot image (no new kernel
build is needed):

| Boot-arg | Effect |
| --- | --- |
| `veuxconsole=1` | kernel and iOS boot text is drawn on the screen again |
| `veuxdebug=1` | the log also gets one line per event (every program started, AppleKeyStore calls, IOKit lookups, touches, graphics surfaces), traces of SpringBoard and backboardd, and is written to the disk every second instead of every 10 |

### Date and time

The kernel takes the time from the phone's clock chip (the PMIC RTC). Android never writes the real date there: it
keeps its own offset. So the time is wrong by a fixed amount until you add that offset as a boot-arg. Get it once,
from OrangeFox recovery, with the PC's clock set right:

```sh
echo veuxrtcoffset=$(( $(date -u +%s) - $(adb shell cat /sys/class/rtc/rtc0/since_epoch | tr -d '\r') ))
```

Add the printed `veuxrtcoffset=...` to the `--cmdline` in step 4 and rebuild the boot image. The offset stays right
until the clock chip loses power (a fully drained battery).

### Troubleshooting

| Symptom | Fix |
| --- | --- |
| `fastboot boot` answers "unknown command" | normal on veux: flash to `boot_b` instead |
| The phone goes black and shows up on the PC as Qualcomm `05c6:900e` | crash dump mode (with `veuxmodem=1`, the modem): hold Power + Volume down until fastboot |
| With Metal the screen stops responding after some minutes | rebuild the root with the latest ArcturusEngine (`ARCTURUS=1`) and use a kernel with xnu 0033; or leave out `veuxmetal=1 metal_ws=1` |
| Fastboot hangs after flashing `userdata` | Power + Volume down, then continue |
| Apple logo forever, on later boots too | the root has empty files: rebuild it with the new apfs-fuse (step 1) |
| Touch lands in the wrong place | a kernel before xnu 0021 needs the boot-args `veuxtouchrawx=8640 veuxtouchrawy=19200` |
| Date and time not correct | If you can access date and time setting from iOS, fix it from there |
| Only Settings, App Store, Safari, Phone and Photos on the Home Screen | rebuild the root with `SYSTEM_APPS=1` (step 5) |
| iOS shows only 20 GB of storage | rebuild the root with `SIZE=` (step 5) |
| Phone slow | use `cpus=8` (step 4); a kernel before xnu 0021 also needs `veuxcpufreq=1` |
| `fastboot flash userdata` with the raw `.img` ends in `std::bad_alloc` | flash the `.simg` |

### Back to Android

Flash a complete ROM again, as its install guide says:

1. Run `fastboot -w`;
2. Sideload the ROM zip with a recovery.

## Credits

- abujcec, for ios-port-veux (the shim, the XNU patches, the root tools), built on dipa-studio's ios-sweet;
- ilikewindows-lol (ios-moonstone), for the software-I2C touch approach on SM6375;
- sgan81 for apfs-fuse, and blacktop for ipsw;
- Project-Silicium, for Mu-Silicium and the veux DTB.

iOS & XNU belongs to Apple and is not distributed here.
MIT licence ([LICENSE](LICENSE)).
