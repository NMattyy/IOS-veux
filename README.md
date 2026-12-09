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
| Boot to the lock screen and the Home Screen | Works; the first boot of a new root takes ~15 min |
| Display | Works; Auto-brightness doesn't |
| Touch (Goodix GT9896) | Works |
| Buttons (Power, Volume up, Volume down) | Work |
| GPU (Adreno 619) | Not working (In progress) |
| Wi-Fi, Bluetooth, Modem | Not working |
| Camera | Not working |
| Sound, Mic | Not working |
| Haptics, sensors | Not working |
| Battery level, Charging | Battery level and charger state work; normal charging works, fast charging doesn't |
| Date and time | Works|
| Power off | Work |

## What is in this repository

| Path | What |
| --- | --- |
| `.github/workflows/xnu.yml` | builds the kernel on GitHub's macOS runners |
| `xnu/patches/` | the XNU patches for veux (shim console, UFS root, keys, touch, ...) |
| `shim/` | the boot shim that loads XNU from Android's boot image format |
| `tools/` | the Apple device tree and payload tools, the root builder (`build-ios-root.sh`), the log reader (`veux-log-pull.sh`) |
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

A push to `main` that changes `xnu/patches/` also starts a build. Run one build at a time: starting a new run cancels
the one in progress.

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
    --cmdline 'debug=0xc serial=3 cpus=6 keepsyms=1 -enable_kprintf_spam -noprogress rd=ufsroot0 unentitled_ios_sim_launch=1 ignition_level=1 wdt_test=no_user_checkin ufsrw=1 rootrw=1 launchd_unsecure_cache=1 wdt=-1 veuxfb_noconsole=1 veuxfb_hz=30 veuxtouchrawx=8640 veuxtouchrawy=19200'
(cd shim && ./build.sh ../shim/out/payload.bin)      # -> shim/out/shim-boot.img (~22 MB)
python3 tools/unpack_bootv2.py shim/out/shim-boot.img shim/out/check && cmp shim/out/check/ramdisk shim/out/payload.bin
```

### 5. The iOS root

```sh
cd ~/veux/IOS-veux
bash tools/build-ios-root.sh . \
    ~/veux/ipsw/087-86698-044.dmg ~/veux/ipsw/087-86593-047.dmg ~/veux/ipsw/087-86715-047.dmg ~/veux/out
```

Run it as your normal user, **not** with `sudo` in front; it asks for the password itself. The script:

1. builds a 20 GB HFS+ image from the three DMGs;
2. applies the veux tweaks;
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
- Later boots reach the lock screen in a few minutes.
- Touch starts about 45 s into the boot.
- To get back to fastboot at any time, hold Power + Volume down.

### 7. Reading the kernel log

The kernel keeps its log at the end of the `userdata` partition. To read it, boot the phone into any recovery that
gives adb a root shell, then run:

```sh
cd ~/veux/IOS-veux && tools/veux-log-pull.sh logs/boot.txt      # read-only
```

By default the phone shows no kernel text on the screen (a panic still does), and the log keeps only one-time lines
and errors. To get more, add these boot-args to the `--cmdline` in step 4 and rebuild the boot image (no new kernel
build is needed):

| Boot-arg | Effect |
| --- | --- |
| `veuxconsole=1` | kernel and iOS boot text is drawn on the screen again |
| `veuxverbose=1` | the log also gets one line per event: every program started, AppleKeyStore calls, IOKit lookups, touches, graphics surfaces |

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
| Fastboot hangs after flashing `userdata` | Power + Volume down, then continue |
| Apple logo forever, on later boots too | the root has empty files: rebuild it with the new apfs-fuse (step 1) |
| Touch lands in the wrong place | the boot-args `veuxtouchrawx=8640 veuxtouchrawy=19200` are missing |
| Date and time not correct | If you can access date and time setting from iOS, fix it from there |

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
