#!/usr/bin/env python3
"""
Generate a Raspberry Pi Imager (v2.x) manifest for locally downloaded
HamClock images, so Imager's OS-customisation step (hostname, user, WiFi,
locale, SSH) is enabled instead of greyed out.

Why this is needed
------------------
Since Imager 2.0, customisation is driven by the `init_format` field of an
image's manifest entry. "Use custom" images have no manifest entry, so
Imager disables customisation. This script writes a manifest entry for each
image you give it, declaring the right `init_format`:

    bookworm-based images -> "systemd"        (firstrun.sh mechanism)
    trixie-based images   -> "cloudinit-rpi"  (cloud-init mechanism)

Usage
-----
    python3 tools/make-imager-manifest.py hamclock-*.img.xz
    # then either double-click the generated hamclock.rpi-imager-manifest,
    # or:  rpi-imager --repo /path/to/hamclock.rpi-imager-manifest
    # or:  App Options > Content Repository > Edit > Use custom file

Pick the image from the OS list (not "Use custom"): HamClock images are
grouped by variant (Web / Desktop / Screen-only), then size and OS. Needs only
the Python 3 standard library.

CI builds one manifest per image, then joins them into the release's single
picker manifest with --merge (entries without an https URL are left out):

    python3 tools/make-imager-manifest.py --merge -o hamclock.rpi-imager-manifest m/*.rpi-imager-manifest
 It decompresses each image once to hash it, which takes a
minute or two per image.
"""
import argparse
import datetime
import hashlib
import json
import lzma
import os
import pathlib
import re
import sys
import urllib.request

OFFICIAL_MANIFEST = "https://downloads.raspberrypi.org/os_list_imagingutility_v4.json"

# Used only if the official manifest can't be downloaded (offline use).
FALLBACK_DEVICES = [
    {"name": "Raspberry Pi 5", "tags": ["pi5-64bit", "pi5-32bit"], "default": False, "matching_type": "inclusive"},
    {"name": "Raspberry Pi 4 / 400 / CM4", "tags": ["pi4-64bit", "pi4-32bit"], "default": False, "matching_type": "inclusive"},
    {"name": "Raspberry Pi 3 / Zero 2 W", "tags": ["pi3-64bit", "pi3-32bit"], "default": False, "matching_type": "inclusive"},
]

INIT_FORMATS = {"bookworm": "systemd", "trixie": "cloudinit-rpi"}

ICON = "https://ohb.hamclock.app/favicon.ico"
# variant -> (Imager menu name, description), in menu order
VARIANTS = {
    "web": ("HamClock Web (no monitor)",
            "No screen needed: open HamClock in any browser on your network"),
    "desktop": ("HamClock Desktop (HDMI monitor)",
                "Full desktop with HamClock fullscreen; needs a monitor and mouse"),
    "fb0": ("HamClock Screen-only (HDMI, lightweight)",
            "HamClock straight on an HDMI screen with no desktop; good for small boards"),
}
OS_LABELS = {"trixie": "Trixie (newest)", "bookworm": "Bookworm (previous)"}
# CI filenames: hamclock-<os>-<variant>[-arm64]-<size>-<version>-<date>.img.xz
NAME_RE = re.compile(r"hamclock-(bookworm|trixie)-(web|desktop|fb0)-(?:arm64-)?(\d+)x(\d+)-(.+)-\d{4}-\d{2}-\d{2}\.img\.xz$")


def hash_image(path):
    """Return (extracted_size, extracted_sha256, download_sha256)."""
    dl = hashlib.sha256()
    ex = hashlib.sha256()
    size = 0
    with open(path, "rb") as raw:
        class Tee:
            def read(self, n=-1):
                b = raw.read(n)
                dl.update(b)
                return b
        with lzma.open(Tee()) as xz:
            while True:
                chunk = xz.read(4 * 1024 * 1024)
                if not chunk:
                    break
                ex.update(chunk)
                size += len(chunk)
        # drain anything lzma didn't consume so the download hash is complete
        while True:
            b = raw.read(4 * 1024 * 1024)
            if not b:
                break
            dl.update(b)
    return size, ex.hexdigest(), dl.hexdigest()


def fetch_devices():
    try:
        with urllib.request.urlopen(OFFICIAL_MANIFEST, timeout=20) as r:
            devices = json.load(r).get("imager", {}).get("devices")
        if devices:
            return devices, True
    except Exception as e:  # noqa: BLE001
        print(f"note: couldn't fetch official device list ({e}); using built-in list", file=sys.stderr)
    return FALLBACK_DEVICES, False


def group(entries):
    """Nest image entries under one Imager menu item per variant; unrecognised names stay at the top."""
    groups, other = {v: [] for v in VARIANTS}, []
    for e in entries:
        m = NAME_RE.search(e["url"].rsplit("/", 1)[-1])
        if m:
            groups[m.group(2)].append(((m.group(1) != "trixie", int(m.group(3))), e))
        else:
            other.append(e)
    os_list = [{"name": VARIANTS[v][0], "description": VARIANTS[v][1], "icon": ICON,
                "subitems": [e for _, e in sorted(items, key=lambda t: t[0])]}
               for v, items in groups.items() if items]
    return os_list + other


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="HamClock .img.xz file(s), or manifests with --merge")
    ap.add_argument("-o", "--output", default="hamclock.rpi-imager-manifest")
    ap.add_argument("--init-format", choices=["systemd", "cloudinit", "cloudinit-rpi", "rpi-preseed"],
                    help="override the format guessed from the filename (bookworm/trixie)")
    ap.add_argument("--url", help="download URL to put in the manifest instead of a local file:// URI "
                    "(single image only; used by CI for release assets)")
    ap.add_argument("--offline", action="store_true", help="don't fetch the official device list")
    ap.add_argument("--merge", action="store_true",
                    help="join existing manifests (keeping only https entries) instead of hashing images")
    args = ap.parse_args()
    if args.url and (args.merge or len(args.files) != 1):
        sys.exit("error: --url works with exactly one image")

    if args.merge:
        entries, devices = [], None
        for f in args.files:
            with open(f) as fh:
                m = json.load(fh)
            devices = devices or m.get("imager", {}).get("devices")
            for e in m["os_list"]:
                entries += e.get("subitems", [e])
        for e in entries:
            if not e["url"].startswith("https://"):
                print(f"note: leaving out {e['url']} (no download URL; image split into parts?)", file=sys.stderr)
        write(args.output, devices or FALLBACK_DEVICES, [e for e in entries if e["url"].startswith("https://")])
        return

    devices, official = ((FALLBACK_DEVICES, False) if args.offline else fetch_devices())
    all_tags = sorted({t for d in devices for t in d.get("tags", [])})

    entries = []
    for img in args.files:
        p = pathlib.Path(img).resolve()
        if not p.is_file() or not p.name.endswith(".img.xz"):
            sys.exit(f"error: {img} is not an existing .img.xz file")
        name = p.name
        init = args.init_format
        if not init:
            for codename, fmt in INIT_FORMATS.items():
                if codename in name.lower():
                    init = fmt
            if not init:
                sys.exit(f"error: can't tell bookworm/trixie from '{name}'; pass --init-format")
        is_64 = "arm64" in name.lower()
        tags = [t for t in all_tags if "64bit" in t] if is_64 else all_tags
        m = re.search(r"(\d{4}-\d{2}-\d{2})\.img\.xz$", name)
        date = m.group(1) if m else datetime.date.today().isoformat()

        m = NAME_RE.search(name)
        if m:
            codename, _, w, h, version = m.groups()
            title = f"{w}x{h} \u00b7 {OS_LABELS[codename]}"
            desc = f"HamClock {version}, {w}x{h}, Raspberry Pi OS {codename.capitalize()}"
        else:
            title, desc = "HamClock " + name[: -len(".img.xz")], f"HamClock Pi image ({init} customisation)"

        print(f"hashing {name} ...", file=sys.stderr)
        ex_size, ex_sha, dl_sha = hash_image(p)
        entries.append({
            "name": title,
            "description": desc,
            "icon": ICON,
            "url": args.url or p.as_uri(),
            "extract_size": ex_size,
            "extract_sha256": ex_sha,
            "image_download_size": p.stat().st_size,
            "image_download_sha256": dl_sha,
            "release_date": date,
            "init_format": init,
            "devices": tags,
            "capabilities": [],
        })

    write(args.output, devices, entries)
    print(f"device list: {'official' if official else 'built-in fallback'}")
    print("Open it with Imager (double-click it, or rpi-imager --repo FILE), then choose the image from the list.")


def write(path, devices, entries):
    with open(path, "w") as fh:
        json.dump({"imager": {"devices": devices}, "os_list": group(entries)}, fh, indent=2)
    print(f"\nwrote {path} ({len(entries)} image(s))")


if __name__ == "__main__":
    main()
