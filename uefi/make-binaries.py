#!/usr/bin/env python3
"""Make Mu-Silicium's Binaries/davinci from the phone's own firmware.

    make-binaries.py EXTRACT DEST

EXTRACT is what UEFIReader (github.com/WOA-Project/UEFIReader) wrote for the phone's xbl partition: the directory
named after the firmware build, BOOT.XF.3.1-00571-SM6150LZB-1.360815.1.402679.1. DEST is Mu-Silicium/Binaries/davinci.

Nothing of the vendor's is kept in this repository; this script is how the directory is made again. It copies the
extraction, then applies the Silicium patches phoenix's binaries carry (Device-Binaries a1501e0c, phoenix/README.md),
ported to davinci's builds of the same drivers: each one is checked against the file's SHA-256 and the bytes it
replaces, so a phone on other firmware stops here instead of getting a patch in the wrong place. A patched driver is
written as NAME.patched.efi beside the original and its .inf is pointed at it, as in Device-Binaries.
"""
import hashlib, pathlib, shutil, sys

FIRMWARE = "BOOT.XF.3.1-00571-SM6150LZB-1.360815.1.402679.1"

# driver: (sha256 of davinci's original, [(offset, original bytes, patched bytes, why)])
# The offsets were found by matching the instructions around each of phoenix's patch sites
# (V13.0.6.0.SGHCNXM, BOOT.XF.3.1.c3-00001) in davinci's driver, branch and address immediates masked.
PATCHES = {
    "QcomPkg/Drivers/ButtonsDxe/ButtonsDxe.efi": (
        "cbb1a99fe775f36ca6d004fd6e9fcb26cc029ed21043a839b26781f2c79441b1", [
            (0x3490, "51208052", "b1018052", "power key: ENTER instead of SUSPEND (key code)"),
            (0x3494, "f1330079", "f1370079", "power key: ENTER instead of SUSPEND (store)"),
        ]),
    "QcomPkg/Drivers/DisplayDxe/DisplayDxe.efi": (
        "24a310358db6549b98f6b0b4f4096594f7fc1cbbbf48249e168388fe11610def", [
            (0x16c8, "e1031f32", "21008052", "MDP init without setting up the MMU the firmware already set up"),
        ]),
    "QcomPkg/Drivers/HALIOMMUDxe/HALIOMMUDxe.efi": (
        "72bdfde0fb278a2a5bbaa6eb8a6f72a36d3b3b3e61864f6e6aad6f59c6da52e5", [
            (0x15b8, "6e010094", "000080d2", "SDC1/SDC2/SDC4/USB MMU domains: not created again (bl -> mov x0, #0)"),
            (0x1600, "5c010094", "000080d2", "  ..."),
            (0x1648, "4a010094", "000080d2", "  ..."),
            (0x1690, "38010094", "000080d2", "  ..."),
        ]),
    "QcomPkg/Drivers/QcomChargerDxe/QcomChargerDxeLA.efi": (
        "ac6bede609b6e2fbacc7696a5a73b122cae7b2446d087f7b5766b56e7a9705c8", [
            (0x1970, "041c0012", "04008052", "charger init does not enable the watchdog (and w4 -> mov w4, #0)"),
            (0x1994, "051c0012", "05008052", "  ... (and w5 -> mov w5, #0; phoenix 0x1af8)"),
        ]),
    "QcomPkg/Drivers/UFSDxe/UFSDxe.efi": (
        "7549f618b3e511a5cedca84c6e76870062961add72753b37d0221a87ba5802dc", [
            (0x24f8, "ff0301d1", "00008052", "MMU domain setup returns 0 at once (phoenix's own UFSDxe.patched.efi_phoenix)"),
            (0x24fc, "f44f02a9", "c0035fd6", "  ... ret"),
        ]),
    "QcomPkg/Drivers/UsbMsdDxe/UsbMsdDxe.efi": (
        "c48a12c5bbcb7b43de7463cd0b15305f3313c8bc4eb6c2a9584fbffe738c843c", [
            (0x37ac, "eb031932", "0b008052", "mass storage: non-removable (hard drive, not USB drive)"),
        ]),
}


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dest = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    if src.name != FIRMWARE:
        sys.exit(f"make-binaries: {src} is not the extraction of {FIRMWARE}; the patches are for that build only")
    # check everything before writing anything
    for rel, (sha, edits) in PATCHES.items():
        data = (src / rel).read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            sys.exit(f"make-binaries: {rel}: not the driver the patches were made for (SHA-256 differs)")
        for off, old, _new, _why in edits:
            if data[off:off + 4].hex() != old:
                sys.exit(f"make-binaries: {rel} @{off:#x}: {data[off:off + 4].hex()}, expected {old}")
    if dest.exists():
        sys.exit(f"make-binaries: {dest} already exists")
    shutil.copytree(src, dest)
    for rel, (_sha, edits) in PATCHES.items():
        efi = dest / rel
        data = bytearray(efi.read_bytes())
        for off, _old, new, why in edits:
            data[off:off + 4] = bytes.fromhex(new)
            print(f"{rel} @{off:#x}: {why}")
        patched = efi.with_name(efi.stem + ".patched.efi")
        patched.write_bytes(data)
        inf = efi.with_suffix(".inf")
        text = inf.read_text()
        line = f"PE32|{efi.name}|*"
        if line not in text:
            sys.exit(f"make-binaries: {inf}: no '{line}' to point at the patched driver")
        inf.write_text(text.replace(line, f"PE32|{patched.name}|*"))
    print(f"make-binaries: {dest} made, {sum(len(e) for _s, e in PATCHES.values())} patches in {len(PATCHES)} drivers")


if __name__ == "__main__":
    main()
