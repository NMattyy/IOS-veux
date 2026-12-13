# Research: what comes next, and from where

Open-source ports that have already done what this one still needs, and the SM6375 values to use with them.
"Seen" means a log, photo or video of this phone. Everything else here is reading, not a result.

Last updated 13 December 2026.

## Wi-Fi

The WCN3988 (the WCN3990 family) runs its firmware inside the modem's WLAN domain, as on the Pixel 3 (SDM845)
and the Pixel 4a (SM7150). The Pixel 3 port, [andyleenz/pixel3-ios](https://github.com/andyleenz/pixel3-ios) (MIT),
runs **the same iOS 16.7.16 on the same xnu-8796**. Its Wi-Fi works on 2.4 GHz: networks in Settings, WPA2,
DHCP, Safari. Its kernel patches are the route:

| Pixel 3 patch | Stage | Here |
|---|---|---|
| 0165 | GLINK and QRTR to the modem | done (component 0019) |
| 0166 | rmtfs and pd-mapper (servreg locator) | done; our locator table is the same |
| 0167 | TFTP: the modem loads `wlanmdsp.mbn`; /readwrite in RAM | done; blocks at most 1024 since step 0021 (not yet seen) |
| 0168 | WLFW: the QMI handshake with the WLAN firmware | step 0022 (`veuxwlan=1`, not yet seen) |
| 0172 | radio: copy engines, HTC, WMI, HTT, scan (~4,900 lines, from ios-topaz/HackiOS, APSL 2.0) | to port |
| 0173 | `en0` and Apple80211 for Apple's wifid and configd (~2,250 lines, from HackiOS, APSL 2.0) | to port |

Two other ports have the same chip working, for comparison: Poco X3 Pro
([Jagaimozito/ios-vayu](https://github.com/Jagaimozito/ios-vayu), MIT, iOS 27, 2.4 and 5 GHz) and Pixel 4a
([lopro104/hakios_device_google_sunfish](https://github.com/lopro104/hakios_device_google_sunfish), no licence: read only).

### SM6375 values

From the phone's vendor device tree (`qcom,icnss@C800000`) and mainline Linux's `sm6375.dtsi` (`wifi@c800000`).
The Pixel 3's SDM845 values are in brackets.

| What | SM6375 | Notes |
|---|---|---|
| WLAN block (membase) | 0x0C800000, 8 MiB [0x18800000] | copy engines at membase + 0x240000 on the WCN3990 family |
| Apps SMMU | 0x0C600000 [0x15000000] | WLAN stream 0x80, mask 0x1 [0x40] |
| MSA region | 0x86500000, 2 MiB, no-map [0x8df00000, 1 MiB] | outside XNU's RAM (which starts at 0xd0400000); `qcom,msa-fixed-perm`: **not** assigned through TrustZone |
| Host caps | 32-bit `daemon_support` | no `snoc-host-cap-8bit-quirk` (SDM845 has it) |
| Copy-engine interrupts | SPI 358-369 (12) | the Pixel 3 polls instead |
| Rails | pm6125 S5, L2, L16, L21, L23; pmr735a L2 | all already voted on by `veux_rpmglink.c` with Bluetooth's |
| Firmware | `image/wlanmdsp.mbn` (3.9 MB) in modem_a | loaded by the modem over our TFTP |
| Board data | `image/bdwlan.bXX` (board id below 0xff), `bdwlan.XXX`, `bdwlan.bin` | 79 files in modem_a; the board id comes from WLFW's capability reply |

### Open questions

- The modem's standing GLINK intents are 128 bytes (k100). The Pixel 3 found 1024-byte TFTP blocks fit its
  modem's reusable intents. Step 0021 logs every intent we are given and ask for, to see what ours do.
- The modem's watchdog ends it about 65 s after a TFTP read stalls. 0047 should stop the stall (windows).
- After WLFW reaches mission mode, the radio needs DMA memory the WLAN block can reach. The Pixel 3 uses a
  fixed pool behind an SMMU bypass for stream 0x40. Here stream 0x80, and the SMMU's state for it is unknown.

## Display: no CPU copy

Today every frame is copied and scaled by the CPU into the panel's buffer (about 5 ms, k96-k100). The Pixel 3 port
points the display pipes at iOS's own surfaces instead (patches 0140, 0145, 0157, 0160: probe, flip, async flip,
flip thread after the GPU), at 60 Hz.

SM6375's DPU (mainline `dpu_6_9_sm6375.h`) is smaller than SDM845's, which makes it simpler:

| Block | Offset in MDSS | Notes |
|---|---|---|
| VIG0 pipe | 0x4000 | QSEED3 scaler (3.0): 1125x2436 to the panel in hardware |
| DMA0 pipe | 0x24000 | no scaler |
| CTL_0 | 0x1000 | one control path |
| LM_0 | 0x44000 | one mixer, `max_linewidth` 2160 |
| PINGPONG_0 | 0x70000 | |
| INTF_1 | 0x6a800 | DSI 0 |

The Pixel 3 needed two pipes and two mixers (one per half). Here one VIG pipe with its scaler covers the whole
frame. Its surfaces must be contiguous and below 4 GiB (the pipes' addresses are 32-bit).

What the bootloader leaves (the boot-time DPU dump): VIG0 scans the 1080x2400 splash out from 0x85200000
(stride 4320, ARGB), DMA0 is unused, LM0 is 1080x2400, and INTF1's timing engine is on: a **video-mode** panel, so
a new address takes effect at the next vsync after a CTL flush. Step 0023 also reads VIG0's QSEED3 registers: the
Pixel 3's scaler code is for SDM845's version (0x1003); SM6375's is "qseed3 3.0", to check before writing it.

Memory for the scanout surfaces: the ADT is built with `--highmem`, so XNU's RAM is above 4 GiB and the low bank's
usable RAM (0xd0400000-0xf3400000 per the phone's own /proc/iomem) is free, apart from the 3 MiB rmtfs buffer at
0xc6000000. Three 1125x2436 BGRA buffers take 33 MiB. `veux_surface_create_physical()` already makes an IOSurface
on fixed physical memory (the framebuffer's own surface uses it).

## Audio: the speaker

The Pixel 3 plays through its speaker: a HakiOS audio HAL plug-in writes to a device node, and the kernel feeds
the ADSP (ASM, ADM, AFE over quaternary TDM) and the two amplifiers (patches 0185, 0187, 0190). Here:

- the ADSP already runs and opens `apr_audio_svc` (k101 log), the channel those commands go over;
- the two AW88261 amplifiers answer on I2C (component 0020). The vendor device tree ties them (`aw882xx_smartpa`
  at 0x34 and 0x35, channels 0 and 1) to AFE port **0x1002, SECONDARY_MI2S_RX**, with their feedback on 0x1003
  (SECONDARY_MI2S_TX). The sound card enables MI2S (`qcom,mi2s-audio-intf`), as master, with the `sec-mi2s` pins.
  So it is the Pixel 3's route with secondary MI2S in place of quaternary TDM: ASM stream, ADM copp, AFE port
  0x1002 started with the MI2S clocks, then the amplifiers.

## Sensors

The ADSP answers sensor lookups with no sensors (`accel: 0 sensor(s)`, every boot). The Pixel 4a and Pixel 5 ports
got the accelerometer, gyroscope and light sensor through FastRPC to the sensor DSP: the sensor registry is
loaded from the host. That is a FastRPC channel (`fastrpcglink-apps-dsp`, which our ADSP already opens) and a
registry. Not started.

## Tests prepared for the next session

All on boot_b with `cycle.sh`. Kernel: `ci/k104` (everything up to step 0023; k103 is without 0023).

1. **GPU:** `$BA2 veuxmetal=1 metal_ws=1`, then a few minutes of normal use. Look for "MB of
   unchanged surfaces not cleaned" in the HKGPU minute line (step 46) and the fps.
2. **Modem and Wi-Fi:** `$BA veuxwlan=1`, no Metal. Look for:
   - the "remote intent N bytes" lines (step 21);
   - `wlanmdsp.mbn` sent over TFTP to the end;
   - "the WLAN firmware's service is up" (WLFW, 0x45);
   - the WLFW lines up to "mission mode on".

   If the modem's watchdog still ends it, the last TFTP lines show where.
3. **Display, either boot:** the `VEUX FB: dpu vig0 qseed3 ...` line (step 23), for the scaler's version before the scanout code is written.
