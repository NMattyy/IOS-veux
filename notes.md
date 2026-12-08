# Notes

Each entry says what worked on the phone (Redmi Note 11 Pro 5G, veux) and how we got there. The newest entry is at
the top. Logs, photos and images from these boots stay out of git, because they come from Apple's files and from the
phone. Earlier work by abujcec is in [abujcec/ios-port-veux](https://github.com/abujcec/ios-port-veux).

## 08/12/2026 (night): battery level and charging

The battery gauge on veux is a TI bq27z561 at I2C 0x55 on QUP SE0 (GPIO0/1), not a PMIC block. Patch 0097 reads it
over software I2C (read-only) every 30 s and publishes its own percentage, voltage, current and temperature. On the
phone: `VEUX BATTERY: bq27z561, 100% 4414mV 0mA 29.10C external=1 ... full=1`; unplugged it showed `external=0`, and
about 30–40 s after plugging the charger in iOS showed it charging. The charger (TI bq2589x) charges by itself at its
default settings; fast charging (SC8551/LN8000 charge pumps, USB PD) needs a driver we do not have.

Power off from iOS ended in `CPU halted` with the screen still on: XNU had no platform power-off handler. Patch 0099
asks the firmware over PSCI (SYSTEM_OFF / SYSTEM_RESET). Not tested on the phone yet.

## 08/12/2026 (evening): Volume up works; a setting can crash SpringBoard

**Volume up.** The driver used to read PMIC peripheral 0x89 (PMR735A gpio2, the display reset) instead of 0x88
(gpio1, the button), saw an output pin and gave up on it. Patch 0096 reads gpio1: the log shows `mode=0` (an input)
and `VEUX KEYS: key=1 down=1` / `down=0` when the button is pressed.

**SpringBoard crash loop.** After a setting was changed in iOS's Settings, SpringBoard restarted and then crashed on
every start: a null call inside `CI::GLContext::init`, reached from `-[UIImage _imageWithStylePresets:...]` →
`-[CUICatalog imageByStylingImage:...]` → `+[CUIShapeEffectStack sharedCIContext]`. Core Image tries to set up its
OpenGL ES renderer, which does not exist without a GPU driver. A kernel without patch 0096 crashed the same way, so the
patch is not the cause. The saved setting is: flashing the root again (`ios16-root.simg` to `userdata`) fixes it.
Until there is a GPU, avoid changing appearance settings.

## 08/12/2026: touch works

iOS 16.7.16 reaches the Home Screen and touch works, calibrated. Apps open (Settings, the keyboard). Patches
0089–0095.

The touch controller is a Goodix GT9896 at I2C address 0x5d. It sits on serial engine SE8: GPIO19 SDA, GPIO20 SCL,
reset on GPIO21, interrupt on GPIO22, power rails on GPIO51 and GPIO44.

1. **SE8's FIFO is disabled by the firmware** (`GENI_IF_DISABLE_RO` = 1 on this phone's HyperOS-era firmware), so the
   original driver stopped there. abujcec's experiment `veuxtouchfifo=1` hung the touch thread, because it reads
   SE8+0x2008, which is not a GENI register. We removed it.
2. **GPI DMA**, the only transfer mode SE8 has left, was implemented from Linux's `gpi.c` and `i2c-qcom-geni.c`. The
   GPI engine answered its commands, but the phone reset soon after its channels started:
   - the apps SMMU (0xc600000) faults any stream that has no entry (`sCR0.USFCFG`);
   - the boot chain gave UFS (SID 0x60) an entry, but none for the GPI engine's SID 0xd6.

   We found this with a stage-by-stage trace (`veuxtouchstep=1`) and a read-only dump of the SMMU. The GPI path is
   still in the driver (`veuxtouchbb=0`). The SMMU entry that patch 0092 adds has never been tested on the phone.
3. **Software I2C** on GPIO19/20, the approach of
   [ilikewindows-lol/ios-moonstone](https://github.com/ilikewindows-lol/ios-moonstone) (MIT). That port is for the POCO
   X5 5G, also an SM6375 with the same SE8 problem. The GT9896 answered: product ID 9896, firmware 03.03.00.08.
4. **Calibration.** The driver first rejected touch reports as out of range: the GT9896 reports in 1/8 pixel. The
   largest values seen were 8638 × 19198, for the 1080 × 2400 panel. With the range set to 8640 × 19200, touches land
   under the finger. The settings are the boot-args `veuxtouchrawx` / `veuxtouchrawy`; patch 0095 makes this range
   the default.

**Buttons.** Power and Volume down work; Volume up does not yet (fixed in the next entry).

## 07–08/12/2026: to the lock screen

1. **HakiOS through Mu-Silicium UEFI** (the first plan, in [NMattyy/hakios-veux](https://github.com/NMattyy/hakios-veux)).
   The UEFI for veux runs, but on this phone it stops in `TzDxe` with "Out of Resources", or falls into Qualcomm's
   crash dump mode. Paused.
2. **abujcec's ios-port-veux**, which had already reached SpringBoard on its author's veux. We built the kernel with
   GitHub Actions. In that build, the artifact's `kernel.development.veux` is the dSYM file, so we packed the
   `.unstripped` kernel instead. The workflow is now fixed.
3. **The iOS root.** A root built on macOS booted to the Apple logo and stayed there.
4. **Reading the log.** `fastboot boot` does not work on this phone. So OrangeFox went onto slot a, patched into
   Evolution X's `vendor_boot` without the installer's flash of the current slot. The log showed
   that iOS was alive: SpringBoard and backboardd were up, with no crash.
5. **The empty files.** 42,532 files (22 %) of the root were empty. Apple's DMGs were intact: the readers (Fedora's
   2020 apfs-fuse, and the Mac) had failed on the files compressed with LZBITMAP. The current apfs-fuse (sgan81
   66b86bd) reads them, so we rebuilt the root on Linux (`tools/build-ios-root.sh`).
6. **The long first boot.** Symbolicated stack samples showed SpringBoard waiting for `lsd` to rebuild the
   LaunchServices database. Left alone for ~25 minutes, the boot reached the **lock screen**. Later boots on the same
   root get there without the wait.
