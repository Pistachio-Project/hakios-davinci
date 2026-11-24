# Building this phone

This repository describes one phone for the HakiOS kernel: `board.dts` (what the phone has and where), `soc.dtsi`
(where its chip's blocks are), and `README.md` (what works on it, and how that was seen). The kernel, the loader and
every driver are in the kernel's repository; nothing of them is copied here. Every file and directory of a
repository like this one, who writes it and whether it is committed: the kernel's Documentation/porting.md, "Or keep
it in a repository of your own".

In a checkout of the kernel's repository:

```sh
make phone FROM=URL-OF-THIS-REPOSITORY DEVICE=davinci   # this package brought in, the kernel and the loader built, one image
make image DEVICE=davinci DEFCONFIG=phone_look       # again, for another kind of run
make publish DEVICE=davinci REPO=PATH-OF-A-CHECKOUT-OF-THIS-REPOSITORY   # the image into images/ here
```

`FROM=` also takes the directory of a checkout of this repository, for work that is not pushed yet. The image is
`build/images/davinci/` of the kernel's checkout; it has a `boot.img` for `fastboot boot` when the phone's UEFI build is in
`firmware/davinci/uefi/` there and `board.dts` has a `uefi { }` section (Documentation/porting.md, step 2).

To run it from the phone's RAM (nothing is written to its storage) with the kernel's `./bench`:

```sh
BENCH_BOARD=davinci make ready                     # what the runs need, all here? before the phone is connected
BENCH_BOARD=davinci make day                       # the runs in order; their logs and a summary in logs/day-TIME/
```

`tools/device.py add --from URL#v1` takes this repository at a tag or a commit, `tools/device.py update davinci` takes
it again as it is now; `tools/boards.py check` says what is not right in it yet and `tools/boards.py status davinci` what
the phone can turn on next. The kernel's Documentation/porting.md goes through a port step by step, and
Documentation/images.md through images.

## What is not here, and never is

- Apple's files: no IPSW, no system image, no identity made from one. An image published in `images/` carries none;
  whoever boots it gives it their own (`tools/image.py personalize`).
- The phone's device tree as Android has it, and its firmware files: they are the vendor's.
- The UEFI build (`firmware/davinci/uefi/` in the kernel's checkout) unless you may publish its vendor's drivers: then
  `tools/image.py publish --with-uefi` puts `boot.img` beside the payload.

`.gitignore` keeps the usual ones out, and `tools/device.py add` leaves the same files where they are when it brings
the package in from a directory; the check in `.github/workflows/` holds every push to the kernel's checks of a
package.

## davinci: the UEFI, the loader and a first run (as done on 2026-11-24)

```sh
uefi/apply.sh ../mu-silicium EXTRACT          # EXTRACT: UEFIReader's output for this phone's xbl
cd ../mu-silicium && PAYLOAD_BASE=0x1F8C00000 python3 build_uefi.py -d davinci -r RELEASE
cp Build/davinciPkg/RELEASE_CLANGPDB/FV/SILICIUM_UEFI.fd BootShim/BootShim.bin ../hakios-xnu-kernel/firmware/davinci/uefi/
cp Resources/DTBs/davinci.dtb ../hakios-xnu-kernel/firmware/davinci/uefi/device-tree.dtb
cd ../hakios-xnu-kernel
LOADER_CFLAGS="-DPAYLOAD_BASE=0x1F8C00000ULL" arch/arm64/boot/build.sh
```

The payload lives in the top 64 MB of RAM (0x1F8C00000): the memory map's "XNU Payload", the shim's
PAYLOAD_BASE and the loader's must say the same. Below it the RAM from 0xA2000000 up is one block, about
5.4 GB for the kernel (at 0xF0000000, as on the first phones, it cut the RAM into 1.2 and 4.2 GB).

fastboot uploads stall on some USB 3 ports of the host: one `fastboot boot` per bootloader session, a few
seconds after the phone appears, through a USB 2.0 hub. SM7150 has no hypervisor watchdog: a hang needs the
power key held for about 15 s. Do not leave the phone on a still screen (AMOLED).

## Darwin 27 from the phone's flash (works, 2026-11-24)

The system image lives in the `darwin` partition (sda33, `storage { }` in board.dts); only the 4 MB boot
volume goes over USB. `/private/var` is kept between boots in `darwin` past block 2042368 (var_store).

    # once, from Android (adb root): the full system image into darwin
    LAUNCHDAEMONS=../ios27/jobs26 WORK=../ios27/image-tree-full \
        python3 darwin/tools/mkimage26.py --metal ../ios27/system27-full.apfs
    HAKIOS_BOARD=davinci DARWIN_WRITE=yes python3 darwin/tools/darwin-write.py write ../ios27/system27-full.apfs 0

    # every boot (the phone in Android or fastboot)
    ./bench enter && ./bench ramdisk ../ios27/flashboot.apfs
    BENCH_DEFCONFIG=phone_first BENCH_CMDLINE="cpus=8 systrace=0 cpufreq=1 launchd_unsecure_cache=1 \
        touchscreen=1 buttons=1 battery=1 root_apfs=ufs_darwin ufs=2 bootcpu=7 ufs_write=1 var_store=1" ./bench run

- `bootcpu=7`: the loader stays on core 0 to serve the storage (and `bench screenshot` during the run);
  `cpus=8` gives the kernel the other seven. The first boot with an empty store: `var_store=new`.
- The UEFI must have `EnableUfsIOC = 0` (ConfigurationMapLib): davinci's IORT says UFS0 is not IO-coherent,
  and with 1 HALIOMMU refuses the attach (0x18) and UFSDxe gives no Block I/O.
- `firmware/davinci/darwin.json` (beside the kernel's checkout, not committed) names the partition for darwin-write.py.

## The GPU (Adreno 618) and Metal (works, 2026-11-25)

From lopro104's Pixel 4a branch (cherry-picked into hakios-xnu-kernel `davinci-sm7150`). All 21 bring-up steps pass on
the Mi 9T, and backboardd draws with Metal on the Adreno: Liquid Glass shows.

    # the GPU's firmware, from Android's /vendor/firmware, into firmware/davinci/fw/ (top level, never committed):
    #   a630_sqe.fw a618_gmu.bin a615_zap.mdt a615_zap.b00..b02
    # the Metal plug-in for the A618 (Mesa needs meson and ninja: pip-installed into the Mesa venv, on PATH)
    PATH=$XNUDEPS/build/mesa/venv/bin:$PATH HAKIOS_METAL_CHIP=618 HAKIOS_METAL_TARGET=out/ios/libhakios-metal.a \
        bash darwin/userland/metal.sh
    bash darwin/userland/root26-darwin.sh            # the bundle and fw/ into the small image
    # the run: as the flash boot above, plus
    BENCH_CMDLINE="... gpu=1 adreno_delay=0 metal=1 metal_procs=backboardd" ./bench run

- The zap shader's memory is the Mi 9T's gpu_region (0x97f15000), board bootarg `adreno_zap_memory`.
- A run after a GPU run needs the phone reset first (the GMU's RSCC/PDC stay programmed): bench's fastboot boot does it.
