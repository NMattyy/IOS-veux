# iOS 16 on the Redmi Note 11 Pro 5G (`veux`)

iOS 16.7.16 (iPhone X build 20H392) on the Xiaomi Redmi Note 11 Pro 5G (`veux`, 2201116SG / 2201116SR,
Snapdragon 695 / SM6375). It has three parts:

- a small boot shim, flashed in place of Android's boot image;
- an XNU kernel patched for this phone and built by GitHub Actions;
- an iOS root filesystem, written to the `userdata` partition.

Based on [abujcec/ios-port-veux](https://github.com/abujcec/ios-port-veux), which is built on ios-sweet: this repository
holds the parts of it that boot this phone, plus our fixes (touch, Volume up, the Linux root builder).

Tracker: https://hackios.appaiproxy.com/device/redmi-note-11-pro-5g · Diary: [notes.md](notes.md)

## What works

Seen on the phone on 2026-12-08, and in its kernel log.

| What | State |
| --- | --- |
| Boot to the lock screen and the Home Screen | works; the **first** boot of a new root takes ~20–25 min |
| Touch (Goodix GT9896) | works |
| Buttons (Power, Volume up, Volume down) | work |
| Apps (Settings, keyboard, ...) | open, but slowly, because the CPU draws the UI |
| Changing appearance settings | can make SpringBoard crash on every start (no GPU yet); flash the root again to recover |
| Date and time | wrong |
| GPU (Adreno 619), Wi-Fi, Bluetooth, sound, camera, modem, battery level | not working |

## What is in this repository

| Path | What |
| --- | --- |
| `xnu/patches/` | the XNU patches for veux (shim console, UFS root, keys, touch, ...) |
| `.github/workflows/xnu.yml` | builds the kernel on GitHub's macOS runners |
| `shim/` | the boot shim that loads XNU from Android's boot image format |
| `tools/` | the Apple device tree and payload tools, the root builder (`build-ios-root.sh`), the log reader (`veux-log-pull.sh`) |
| [notes.md](notes.md) | what worked, day by day |

The repository holds sources only. Nothing built goes into git, and nothing from Apple, Xiaomi or the ROMs either:
no IPSWs, DMGs, device trees, boot images, or logs from the phone.

## The guide

You need:

- a veux with an **unlocked bootloader** (Xiaomi's unlock erases the phone once);
- a Linux PC (tested: Fedora 45, x86_64) with ~45 GB free, a USB cable and sudo;
- a GitHub account (the kernel builds on GitHub's free macOS runners);
- about 2 hours, most of it waiting.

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
    087-86698-044.dmg 087-86593-047.dmg 087-86715-047.dmg Firmware/all_flash/DeviceTree.d22ap.im4p
```

The three DMGs are the OS, the SystemOS cryptex and the AppOS cryptex. If your IPSW uses other names,
`BuildManifest.plist` lists them. `DeviceTree.d22ap.im4p` is the iPhone X device tree.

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
cd ~/veux/IOS-veux
# Linux device tree of veux (Mu-Silicium's copy)
mkdir -p dtb/boot_unpacked
curl -L -o dtb/boot_unpacked/dtb https://github.com/Project-Silicium/Mu-Silicium/raw/e51cd877/Resources/DTBs/veux.dtb
# Apple device tree, from the iPhone X one
mkdir -p research/ipsw-x
ipsw img4 im4p extract ~/veux/ipsw/DeviceTree.d22ap.im4p -o research/ipsw-x/d22ap.adt
python3 tools/mkadt.py shim/out/veux.adt --highmem
# kernel + device tree + boot-args -> shim boot image
python3 tools/mkpayload.py ci/veux-kernel/kernel.development.veux.unstripped shim/out/veux.adt shim/out/payload.bin \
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

The kernel keeps its log at the end of the `userdata` partition. To read it, boot the phone into any **recovery that
gives adb a root shell**, then run:

```sh
cd ~/veux/IOS-veux && tools/veux-log-pull.sh logs/boot.txt      # read-only
```

### Troubleshooting

| Symptom | Fix |
| --- | --- |
| `fastboot boot` answers "unknown command" | normal on veux: flash to `boot_b` instead |
| fastboot hangs after flashing `userdata` | Power + Volume down, then continue |
| Apple logo for 10–25 min on the first boot | wait |
| Apple logo forever, on later boots too | the root has empty files: rebuild it with the new apfs-fuse (step 1) |
| Touch lands in the wrong place | the boot-args `veuxtouchrawx=8640 veuxtouchrawy=19200` are missing |
| Unmounting the image fails with "busy" | GNOME's indexer is reading it: the script mounts under `/run`, so do not move the mount to `$HOME` |

### Back to Android

Flash a complete ROM again, for example Evolution X, as its install guide says:

1. flash its `boot`, `vendor_boot` and `dtbo` to both slots with fastboot;
2. run `fastboot -w`;
3. sideload the ROM zip from its recovery.

## Credits

- abujcec, for ios-port-veux (the shim, the XNU patches, the root tools), built on dipa-studio's ios-sweet;
- ilikewindows-lol (ios-moonstone), for the software-I2C touch approach on SM6375;
- sgan81 for apfs-fuse, and blacktop for ipsw;
- the Evolution X veux maintainers;
- Project-Silicium, for Mu-Silicium and the veux DTB.

iOS belongs to Apple and is not distributed here.
MIT licence ([LICENSE](LICENSE)).
