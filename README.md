# Xiaomi Mi 9T (`davinci`)

| | |
| --- | --- |
| Device | Xiaomi Mi 9T |
| SoC | Snapdragon 730 (SM7150-AA, "sdmmagpie"): 2× Cortex-A76 + 6× A55 (ARMv8.2, no PAC), Adreno 618, 6 GB, UFS 2.1; `soc.dtsi` |
| State | 2026-11-24: the loader runs from `fastboot boot`; the HakiOS kernel (xnu-12377, bring-up drivers, linked with LLVM's tools) boots on all 8 cores to the root wait, draws on the panel and returns to the loader on its own (`bench run`, `phone_first`, no system image). Needs hakios-xnu-kernel's `timer-intid` (branch `davinci`). |

Nothing in the procedure writes to the phone's storage. It is started with `fastboot boot` and runs
from RAM; a reboot brings Android back. It needs an unlocked bootloader.

## State

Say what was seen on the phone and what was not. "Compiles", "passes the host tests" and "seen working
on the phone" are three different statements: give the date and the Darwin build for the last one.

| What | Feature / boot argument | State |
| --- | --- | --- |
| Boot to the home screen | — | |
| Touch | `touch-gt9889` / `touchscreen=1` | works (2026-11-24): taps at their places; needs `fw/goodix_gt9886_cfg_f10.bin` from the vendor kernel |
| Buttons | `buttons-pmic` / `buttons=1` | works: power and volume keys watched |
| CPU frequency | `cpufreq-epss` / `cpufreq=1` | partial: the A55s raised to 1804 MHz; the A76s' OSM is not the hardware's to run (left alone) |
| Brightness | `backlight { }` / `backlight=` | |
| Temperature | `thermal { }` / `thermal=` | |
| GPU | `gpu-a660` / `gpu=1` | |
| Battery | `battery-uefi` / `battery=1` | works: through the firmware's charger (`uefi-charger-no-this`) |
| Haptics, flashlight | `haptic-pmic-ldo`, `torch-pm6150l` | work: a pulse felt, the LED lit |
| Sound, camera, Wi-Fi, GPU | | not started (GPU: Adreno 618 has no driver; DSPs need an APCS mailbox) |

`tools/boards.py status davinci` on the main branch lists every feature with what it still needs.

## Where the values come from

For each section of `board.dts`: the node of the Android device tree, the file of the vendor's kernel
or of Linux, or what was measured on the phone. The device tree itself is never committed.

- **Device tree**: built from source, not yet read from the phone. Kernel: DerpFest-Devices/kernel_xiaomi_sm6150
  branch `17` (the kernel of DerpFest v17 2026-11-17), base `xiaomi-sdmmagpie.dts` + overlay
  `davinci_m0a-sdmmagpie-overlay.dts` (the phone boots with `androidboot.dtbo_idx=1`, board-id 40), merged at
  the source level. To be checked against `/sys/firmware/fdt` once the phone has root.
- **Panel**: `qcom,mdss_dsi_ss_fhd_ea_f10_cmd` (Samsung EA, command mode, DSC off), from
  `msm_drm.dsi_display0=dsi_ss_fhd_ea_f10_cmd_display` (`/proc/cmdline`).
- **buttons { }**: power key = PM6150 (SID 0) `pon@800` (`pon_1` KEY_POWER, `pon_2` KEY_VOLUMEDOWN); volume up =
  PM6150L GPIO2 (`gpio-keys`). `boards.py new` chose the PM6150L's PON (0x408), which has no keys: corrected.
- **clocks { }**: `gcc-sdmmagpie.c` (`gcc_disp_ahb_clk` 0xb00c), `dispcc-sdmmagpie.c` (`disp_cc_mdss_ahb_clk`
  0x2080), `sdmmagpie-gdsc.dtsi` (`mdss_core_gdsc` 0xaf03000 → 0x3000).
- **cpufreq { }**: the OSM (`qcom,clk-cpu-osm-sdmmagpie`: pwrcl 0x18323000 cores 0-5, perfcl 0x18325800 cores 6-7).
- **pins { }**: left out. SM7150's TLMM is tiled (`pinctrl-sdmmagpie.c`: base 0x03400000, tiles WEST 0x100000,
  NORTH 0x500000, SOUTH 0x900000), which one `tlmm` base cannot describe.

## What a boot needs besides this package

The UEFI port for the phone, the firmware files taken from the same phone, and anything that is not
published. Say plainly whether somebody else can reproduce the boot from this package and the main
branch alone.

## Notes

- Touch is a **Goodix GT9889 on I2C** (0x5d, a GENI serial engine): HakiOS's Goodix driver is SPI only, and the
  pins need a tiled TLMM; both are work in the kernel before `touch-*` can be listed.
- The GPU (Adreno 618) is not of the A660 family `board/adreno.c` knows: Darwin draws in software.
- The UEFI is a Mu-Silicium port from `Platforms/Xiaomi/phoenixPkg` (Poco X2, SM7150, `MooreaPkg`): `uefi/`.
  Three of phoenix's choices break davinci after a fastboot boot, each found by timing how long the phone took to
  come back to Android (no serial, no screen needed): Silicium's UFSDxe patch hangs UFS, Silicium's HALIOMMUDxe
  patch leaves USB without its SMMU context (the first USB event poll hangs), and PILDxe resets the phone at the
  end of DXE. davinci uses its stock UFSDxe and HALIOMMUDxe and no PILDxe.
- **No hypervisor watchdog.** SM7150's hypervisor answers the Gunyah virtual watchdog's SMCs with -1, so the
  loader arms none: a hang under the loader or the kernel stays until the power button is held (about 15 s).
- USB: this PC's chipset port stalled fastboot uploads; the phone on a USB 2.0 hub, one fastboot command per
  bootloader session, a few seconds after it appears, works.
