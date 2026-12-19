# Xiaomi Mi 9T (`davinci`)

| | |
| --- | --- |
| Device | Xiaomi Mi 9T |
| SoC | Snapdragon 730 (SM7150-AA, "sdmmagpie"): 2× Cortex-A76 + 6× A55 (ARMv8.2, no PAC), Adreno 618, 6 GB, UFS 2.1; `soc.dtsi` |
| State | 2026-12-13: Darwin 27 (iOS 27 userland) boots from its own partition on the phone's flash to the home screen and is used by hand: touch, GPU (Metal), sound, microphone, Wi-Fi, rotation, brightness, battery. About 57 frames a second while things move (`ui_bench=2`, 1% low about 20). Needs hakios-xnu-kernel branch `davinci`. |

The phone is started with `fastboot boot` and runs the loader from RAM; a reboot brings Android back. Nothing
in the boot chain is ever flashed. Darwin's system lives in a partition of its own (`storage { }`, entry 33 of
LUN 0), made once by shrinking userdata. Android stays bootable. The phone needs an unlocked bootloader.

## State

Say what was seen on the phone and what was not. "Compiles", "passes the host tests" and "seen working
on the phone" are three different statements: give the date and the run for the last one.

| What | Feature / boot argument | State |
| --- | --- | --- |
| Boot to the home screen | `root_apfs=ufs_darwin ufs=2` (in the board's line) | works (2026-11-24, from flash; native UFS interrupts by default 2026-12-12; `ufs_native` default since 2026-12-15) |
| Data kept between boots | `/private/var` on HFS, `var_store` | works (2026-12-12; `ufs_native`, `ufs_write` and `var_store` default on since 2026-12-15, `=0` turns each off) |
| Whole RAM and swap | `loader.cflags` (payload at 0x1F8C00000), `swap_mb=2048` | works (2026-12-12): 5343 MB seen, 2 GiB of swap used and read back intact |
| Touch | `touch-gt9889` / `touchscreen=1` | works (2026-11-24); idle 100 ms sleep by default |
| Buttons | `buttons-pmic` / `buttons=1` | works: power and volume keys |
| CPU frequency | `cpufreq-epss` / `cpufreq=1` | works: both clusters, governor with thermal limits; the A55 group runs at its top row (the loader keeps a core there) |
| Scheduler | `amp=1` | works: Edge scheduler across A76 and A55. Using the A55s better is in progress |
| GPU and Metal | `gpu-a618` / `gpu=1 metal=1` | works (2026-11-25): all 21 bring-up steps, Metal for the window server, SpringBoard and the icon renderer; shader-function memo and replay by default. 2026-12-15: capability answers chosen for Adreno (YES only where the path suits it): CoreAnimation's compute imageblock blur is answered NO (`metal_caps_deny`, default `QuartzCore:1004`), so its fragment blur draws the lock-screen glass clock and buttons correctly at `metal_profile=5` (seen on the phone); no tile shaders, raster order groups, lossy compression or extended XR10; memoryless targets YES; `metal_caps_set=` switches any answer for an A/B. Wide-colour surfaces in 4 bytes a pixel by default (`xr10=0` turns it off): GPU time 19 s against 21.5 s on `ui_bench=1`, same fps. `metal_profile=7` (Apple6) reaches the home screen: MPS is told the name it keys its Apple6 kernels on (2026-12-15). Defaults added 2026-12-15 (kernel 41c372c5): memoryless render targets (`metal_memoryless=0` off), function pointers from render (RenderBox's visible function tables), the software HEVC encoder for chronod's HEIC snapshots (`heic_sw=0` off), Adreno CP register protection, the vibrant lock clock under Metal (`clock_vibrancy=0` plain). Three boots: 53.3 fps avg, 1% low 11.1, GPU 22.7-26.1 s |
| Display | `panel_autorefresh=2 fb_scanout=2 ca_vbl=1` | works: frames on the panel's tear-effect pulses, zero-copy scan-out |
| Brightness | `backlight=2` | works (2026-11-25): DCS backlight, the Settings slider |
| Temperature | `thermal=2` | works (2026-11-25): per-domain sensors, GPU and A76 held back when hot |
| Battery | `battery_native=1` | works (2026-12-12): the PMIC's fuel gauge read directly (live charge, current, charger state); the UEFI reading stays as the fallback |
| Haptics, flashlight | `haptic-pmic-ldo`, `torch-pm6150l` | work: Control Center flashlight, pulses felt |
| Sound (speaker) | `adsp-sm7150` / `adsp=1 sound=4` | works (2026-12-12): the audio DSP up, the TFA amplifier, Darwin's sound; CoreAudio's clock corrected for the 19.2 MHz timer (no stutter) |
| Microphone | `mic=4` | works (2026-12-13): Voice Memos records and plays back. Not default yet |
| Sensors, rotation | `adsp_see=2 adsp_see_hid=2` | works (2026-12-13): accelerometer and gyroscope from the sensor DSP, the screen rotates |
| Wi-Fi | `wifi-wcn3990` / `mpss=1` | works (2026-11-25, default 2026-12-12): joins and browses. A joined network is not remembered across boots yet |
| Media playback | — | works for files and local streams (AVPlayer, AVAudioPlayer). Safari's internet streams (SoundCloud) do not play yet |
| Bluetooth | `bt_wcn=4` (default on) | works: the WCN3990's firmware loads and it scans (2026-12-13, 10 devices seen); iOS's `bluetoothd` gets through its start-up over our transport. Its BLE scanner start is being fixed |
| Sleep, battery life | — | not started: the phone never sleeps; screen off only darkens the panel. In progress |
| Cellular, camera, GPS, proximity/light, earpiece, headphone jack | — | not started |

`tools/boards.py status davinci` on the kernel's branch lists every feature with what it still needs.

## Where the values come from

For each section of `board.dts`: the node of the Android device tree, the file of the vendor's kernel
or of Linux, or what was measured on the phone. The device tree itself is never committed.

- **Device tree**: built from source. Kernel: DerpFest-Devices/kernel_xiaomi_sm6150 branch `17` (the kernel of
  DerpFest v17 2026-11-17), base `xiaomi-sdmmagpie.dts` + overlay `davinci_m0a-sdmmagpie-overlay.dts` (the phone
  boots with `androidboot.dtbo_idx=1`, board-id 40), merged at the source level.
- **Panel**: `qcom,mdss_dsi_ss_fhd_ea_f10_cmd` (Samsung EA, command mode, DSC off), from
  `msm_drm.dsi_display0=dsi_ss_fhd_ea_f10_cmd_display` (`/proc/cmdline`).
- **buttons { }**: power key = PM6150 (SID 0) `pon@800` (`pon_1` KEY_POWER, `pon_2` KEY_VOLUMEDOWN); volume up =
  PM6150L GPIO2 (`gpio-keys`).
- **clocks { }**: `gcc-sdmmagpie.c` (`gcc_disp_ahb_clk` 0xb00c), `dispcc-sdmmagpie.c` (`disp_cc_mdss_ahb_clk`
  0x2080), `sdmmagpie-gdsc.dtsi` (`mdss_core_gdsc` 0xaf03000 → 0x3000).
- **cpufreq { }**: the OSM (`qcom,clk-cpu-osm-sdmmagpie`: pwrcl 0x18323000 cores 0-5, perfcl 0x18325800 cores 6-7).
- **pins { }**: left out. SM7150's TLMM is tiled (`pinctrl-sdmmagpie.c`: base 0x03400000, tiles WEST 0x100000,
  NORTH 0x500000, SOUTH 0x900000), which one `tlmm` base cannot describe.
- **wcn3990 { }, mic { }**: the vendor kernel's `btfm` and WCD937x/bolero nodes; the Bluetooth UART's packing and
  oversampling were measured on the phone.

## What a boot needs besides this package

- The kernel's repository, branch `davinci`, and the Darwin 27 image built with its scripts.
- The UEFI port (`uefi/` here, built with Mu-Silicium).
- Firmware files taken from the same phone (GPU, audio and sensor DSP, Wi-Fi, Bluetooth). They are the vendor's,
  are kept in `firmware/davinci/` of the kernel's checkout, and are never committed or published.

So nobody can reproduce the boot from this package and the kernel alone: the firmware and Apple's files have to
come from their own phone and IPSW.

## Notes

- Touch is a **Goodix GT9889 on I2C** (0x5d, a GENI serial engine); the driver is `touch-gt9889` in the kernel.
- The GPU is an Adreno 618 (speed bin 0x80: at most 610 MHz). Its driver is the kernel's `gpu-a618`.
- The UEFI is a Mu-Silicium port from `Platforms/Xiaomi/phoenixPkg` (Poco X2, SM7150, `MooreaPkg`): `uefi/`.
  Three of phoenix's choices break davinci after a fastboot boot, each found by timing how long the phone took to
  come back to Android (no serial, no screen needed): Silicium's UFSDxe patch hangs UFS, Silicium's HALIOMMUDxe
  patch leaves USB without its SMMU context (the first USB event poll hangs), and PILDxe resets the phone at the
  end of DXE. davinci uses its stock UFSDxe and HALIOMMUDxe and no PILDxe. `EnableUfsIOC` must be 0, or the
  loader sees no block devices.
- **No hypervisor watchdog.** SM7150's hypervisor answers the Gunyah virtual watchdog's SMCs with -1, so the
  loader arms none: a hang under the loader or the kernel stays until the power button is held (about 15 s).
- The boot line has at most 607 characters, so the board's defaults live in the drivers, not in `bootargs`.
- USB: this PC's chipset port stalled fastboot uploads; the phone on a USB 2.0 hub works.
- Device identity (2026-12-15): the loader seeds serial, ECID and UDID from the SoC's SMEM socinfo serial (salted), so they stay the same at every boot. IconServices keys its cache directory on the UDID; a new identity each boot made iconservicesagent re-render every icon (2+ min CPU per boot, now about 8 s).
- Video hardware (Venus) phase 0 is in the kernel, off by default (`venus=1..4` step runs); firmware `venus.*` must sit in `firmware/davinci/fw/`.
