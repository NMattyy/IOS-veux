# Boot-args

The kernel reads its options (boot-args) from the `--cmdline` given to `tools/mkpayload.py` when the boot image is
made (guide step 4). Changing them needs a new boot image only, not a new kernel build.

## The standard line

```
debug=0xc serial=3 cpus=8 keepsyms=1 -enable_kprintf_spam -noprogress rd=ufsroot0 unentitled_ios_sim_launch=1 ignition_level=1 wdt_test=no_user_checkin launchd_unsecure_cache=1 wdt=-1 veuxfb_hz=30 veuxrtcoffset=N
```

`veuxrtcoffset` is different on every phone: see "Date and time" in the main README. A kernel older than xnu 0021
also needs `ufsrw=1 rootrw=1 veuxfb_noconsole=1 veuxtouchrawx=8640 veuxtouchrawy=19200 veuxcpufreq=1`: since 0021
they are the defaults.

## Apple's boot-args in the standard line

What Apple's own boot-args do, as far as this port uses them (their full meaning is Apple's).

| Boot-arg | What it does |
| --- | --- |
| `debug=0xc` | debug flags: keep going after some errors, and print more on a panic |
| `serial=3` | kernel text goes to the console (here: the log, and the screen with `veuxconsole=1`) |
| `cpus=N` | how many CPU cores to start: `8` = all (two Cortex-A78, six Cortex-A55); `6` = the A55s only |
| `keepsyms=1` | keep the kernel's symbol names, so a panic shows function names |
| `-enable_kprintf_spam` | let all kernel messages through, without rate limits |
| `-noprogress` | no Apple progress bar at boot |
| `rd=ufsroot0` | the root filesystem is the disk `ufsroot0`: the `userdata` partition (see `ufsroot`) |
| `unentitled_ios_sim_launch=1` | relaxes a launch check for programs without the expected entitlement |
| `ignition_level=1` | how much of iOS's boot preparation (libignition) runs; 1 skips the cryptex and boot-object steps this phone cannot do |
| `wdt_test=no_user_checkin` | the watchdog does not wait for iOS's daemons to check in |
| `wdt=-1` | watchdog off |
| `launchd_unsecure_cache=1` | launchd accepts its unsigned service cache |

## Our boot-args (veux)

Values are numbers unless said otherwise; "default" is the value when the boot-arg is absent.

### Screen and log

| Boot-arg | Default | What it does |
| --- | --- | --- |
| `veuxconsole=1` | 0 | draw kernel and iOS boot text on the screen (and the early boot markers). A panic always draws |
| `veuxdebug=1` | 0 | debugging: the log also gets one line per event (programs started, AppleKeyStore calls, IOKit lookups, touches, graphics surfaces; temperatures every minute instead of every 10), the process traces below on their default lists, and the log written to the disk every second. `veuxverbose=1` is its old name |
| `veuxlog=0` | 1 | do not keep the kernel log at the end of `userdata` (read it with `tools/veux-log-pull.sh`) |
| `ufslogsecs=N` | 10 (1 with `veuxdebug=1`) | write the log to the disk every N seconds. 1 shows the last line before a freeze |
| `veuxfb_noconsole=0` | 1 | keep drawing kernel text over iOS's own screen |
| `veuxfb_hz=N` | 10 | how many times a second the screen is refreshed (30 in the standard line; 60 or more = every vsync) |
| `veuxfb_native=1` | 0 | show iOS at the panel's real size (1080x2400) instead of as an iPhone X (1125x2436) |
| `veuxbl=0` | 1 | no brightness control (the brightness stays where the bootloader left it) |
| `veuxbl_svc=0` | 1 | do not publish the brightness service iOS looks for (the slider then does nothing) |
| `veuxbl_curve=N` | 60 | brightness slider curve, 0–100: 0 = linear, 100 = squared |

### CPU, temperature, power

| Boot-arg | Default | What it does |
| --- | --- | --- |
| `veuxcpufreq=0` | 1 | 1: run the cores at their top normal speed (A78 2208 MHz, A55 1804 MHz) instead of the bootloader's (A78 691 MHz). From 75 C (any CPU sensor) a middle speed, from 85 C the lowest, back up under 65 C. 0 = only log the speeds |
| `veuxpsci_off=0` | 1 | power off and reboot by spinning instead of asking the firmware (PSCI) |
| `veuxrtcoffset=N` | 0 | seconds to add to the clock chip's time: see "Date and time" in the main README |
| `veuxbattery=N` | 2 | battery service: 2 reads the fuel gauge and the charger; 0 always shows 100 %, on power; 1 an older PMIC estimate (uncalibrated) |
| `veuxbattery_secs=N` | 1 | how often (seconds) the battery is read |

### Input

| Boot-arg | Default | What it does |
| --- | --- | --- |
| `veuxtouchrawx=N veuxtouchrawy=N` | 8640, 19200 | the touch controller's coordinate range (the veux's own: no need to set them) |
| `veuxtouch=0` | 1 | no touch |
| `veuxtouchdelay=N` | 3 (45 before xnu 0023) | seconds after boot before touch starts |
| `veuxkeys=0` | 1 | no buttons (Power, Volume) |
| `veuxtorchlevel=N` | 48 | torch brightness, 1–127 (Volume up + Volume down toggles the torch) |
| `veuxhidtest=N` | 0 | press Home every N seconds (to test input without touching the phone) |
| `veuxtouchforce`, `veuxtouchirq`, `veuxtouchgpi`, `veuxtouchstep`, `veuxtouchsmmu`, `veuxtouchbb` | — | touch driver bring-up switches; leave them unset |

### Storage

| Boot-arg | Default | What it does |
| --- | --- | --- |
| `ufsroot=NAME` | userdata | which partition becomes the disk `ufsroot0` |
| `ufsrw=0`, `rootrw=0` | 1 | the disk read-only, the root filesystem mounted read-only (iOS needs both writable) |
| `ufscache=1`, `ufswait=1` | 0 | UFS driver bring-up switches; leave them unset |

### Development and tests

These are for working on the port; a normal boot does not need them.

| Boot-arg | Default | What it does |
| --- | --- | --- |
| `veuxgpu=N` | 4 with `--gpufw`, else 2 | GPU steps: 0 nothing; 1 only read its state; 2 power its always-on side; 3 also the rest (the GPU core answers); 4 also start it, with `mkpayload.py --gpufw` and your phone's own `a630_sqe.fw` (seen on k68: the command processor runs, copies and fills work); 6 also tries to leave the GPU's trusted mode (stalls a CPU: the register is protected) |
| `veuxgpustop=N` | — | with `veuxgpu=4`, stop before stage N of the GPU start (1 SMMU read, 2 SMMU setup, 3 buffers, 4 GPU registers, 5 start, 6 first command) |
| `veuxgpummu=0` | 1 | with `veuxgpu=4`, 1: the GPU's addresses through page tables (RAM at its own addresses, programs' buffers from 0x4000_0000) instead of bypass; a test write logs "mmu test" |
| `veuxsptp=0` | 1 | with `veuxgpu=4`: leaves the GPU's shader blocks (SP/TP) unpowered; with them off no shader runs |
| `veuxzap=0` | 1 | with `veuxgpu=4` and `mkpayload.py --zapfw`, 1: loads the zap shader and takes the GPU out of its secure mode. Without it shaders run but nothing they write reaches memory (seen on k68: with it, Arcturus's compute test writes all its words) |
| `veuxvib=0` | 1 | 1: vibration motor (AW8624): 12 s after boot one 0.3 s buzz, then `/dev/veux-haptic` for iOS's haptics (felt on the phone on 10/12/2026) |
| `veuxadsp=0` | 1 | 1: start the audio DSP (sensors go through it) when `mkpayload.py --adspfw` gave your phone's own `adsp.mdt`; without it nothing starts |
| `veuxspk=1` | 0 | 15 s after boot: scan the speaker amplifiers' I2C bus (gpio25/26) and read their chip ids; writes nothing |
| `veuxmodem=1` | 0 | start the modem from the phone's own `modem_a` partition (read only), 180 s after boot |
| `veuxtorch=N` | 0 | torch tests 30 s after boot: 1 lights it for 3 s; 2 only scans the camera bus |
| `veuxrpm=N` | 0 | RPM memory reads: 1 and 2 freeze the phone (still being studied) |
| `veuxusb=N` | 2 | USB: 0 off; 1 report its state; 2 also start the USB device (network and live log) |
| `veuxusblog=0` | 1 | no USB log lines |
| `veuxbt=0` | 1 | no Bluetooth. 1: its supplies through the RPM, the firmware and NVM from the phone's own `bluetooth_a` partition (read only), then the controller handed to iOS |
| `veuxbtdelay=N` | 0 | Bluetooth: wait N more seconds after its supplies are on |
| `veuxrpmdelay=N` | 3 | seconds before the RPM requests for the Bluetooth supplies ; 30 was the old timing |
| `veuxsample=LIST` | with `veuxdebug=1` SpringBoard,backboardd, else off | every 2 minutes, log where the threads of these processes are (comma separated; `-` = off) |
| `veuxscan=LIST` | backboardd,SpringBoard | when one of these crashes on an assertion, log the text found in its memory (`-` = off) |
| `veuxiolog=LIST` | with `veuxdebug=1` backboardd,SpringBoard, else off | log the IOKit lookups these processes make (`-` = off) |
| `veuxnull=LIST` | with `veuxdebug=1` backboardd,SpringBoard, else off | log what these processes write to /dev/null (`-` = off) |

## Shim build options

These are not boot-args: they are set when the shim boot image is built (`./build.sh` in this folder, guide step 4).

| Option | Default | What it does |
| --- | --- | --- |
| `SHIM_SCREEN=1 ./build.sh ...` | 0 | the shim's red loader screen and its lines on every boot. By default the shim draws nothing, except on an error |

`tools/mkpayload.py` options, also set when the image is made:

| Option | What it does |
| --- | --- |
| `--cmdline '...'` | the boot-args above |
| `--logo FILE` | Apple's boot logo (`applelogo@3x~iphone.im4p` from the IPSW), shown from the start of the boot |
| `--gpufw FILE` | your phone's own `a630_sqe.fw` (vendor partition), the GPU starts (`veuxgpu=4`) only with it |
| `--zapfw FILE` | your phone's own `a615_zap.mdt` (vendor partition, with its `.bNN` files next to it), the zap shader (`veuxzap`) |
| `--adspfw FILE` | your phone's own `image/adsp.mdt` (modem partition, with its `.bNN` files next to it), the ADSP starts only with it |
| `--serial TEXT` | the serial number iOS reads (Settings > General > About). Default `VEUX00000000`, made up. The model number (MQA52), region (LL/A) and regulatory model (A1901) are an iPhone X's, like the rest of the identity iOS sees |
| `--ramdisk FILE` | a root image in memory, booted with `rd=md0` instead of `rd=ufsroot0` |
