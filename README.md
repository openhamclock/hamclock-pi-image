# HamClock Pi Image

Ready-to-flash Raspberry Pi OS images with [HamClock](https://ohb.hamclock.app) pre-installed and pre-configured. No typing commands on the Pi: pick an image, write it to an SD card, plug it in.

This repo is the build pipeline (GitHub Actions plus a customized [`install-hc-rpi`](debian/install-hc-rpi) script) that makes the images. HamClock's source lives in the [Open HamClock Backend](https://github.com/openhamclock/hamclock) project.

---

## Quick Start

1. Install [Raspberry Pi Imager](https://www.raspberrypi.com/software/) (version 2.0 or newer) on your computer.
2. Open the [latest release](../../releases/latest), download **`hamclock.rpi-imager-manifest`** and double-click it. Imager opens with the HamClock images.
3. In Imager, choose your Pi, then **HamClock Web**, **Desktop** or **Screen-only**, then your screen size (see [Which image do I want?](#which-image-do-i-want)), then your SD card. Imager downloads and writes the image for you.
4. In Imager's settings step, set your **WiFi** and, if you like, your own username and password. For **Desktop**, also turn on **auto-login**, or HamClock won't start until someone logs in. SSH is off unless you turn on **Enable SSH** here (see [Turning on SSH](#turning-on-ssh)).
5. Put the card in the Pi and power it on. HamClock asks for your callsign the first time it runs.

If double-clicking doesn't open Imager, open Imager yourself and go to **App Options → Content Repository → Edit → Use custom file**, and pick the manifest.

Default login is **`pi` / `pi`**. Change it with `passwd` once you're in.

---

## Which image do I want?

| Variant | What it is | Screen? | Mouse? | Best for |
|---|---|---|---|---|
| **Web** | HamClock runs as a small web server; you view it in a browser on any computer or phone on your network. | No | No | Pi Zero 2 W, or any Pi without a monitor |
| **Desktop** | Full desktop with HamClock fullscreen. Links HamClock shows open in a real browser. | Yes (HDMI) | Yes | Pi 4/5 with a monitor |
| **Screen-only** (`fb0`) | HamClock drawn straight to the screen with no desktop; the lightest way to show it on a display. | Yes (HDMI) | Optional | Always-on displays, small boards with a screen |

**Not sure?** Pick **Desktop** if you have a spare monitor and mouse, otherwise **Web**. On a Pi Zero 2 W (512 MB RAM) pick Web or Screen-only.

**Size** is how big HamClock draws itself. Pick the one that fits your screen:

| Size | Screen |
|---|---|
| 800x480 | Official 7" Raspberry Pi touch display and other small screens |
| 1600x960 | Most monitors and TVs (1080p) |
| 2400x1440 | 1440p monitors |
| 3200x1920 | 4K monitors and TVs |

**OS:** pick **Trixie (newest)** unless you know you need **Bookworm (previous)**.

Screen-only images are 32-bit, because the framebuffer recipe they use is most reliable there; Web and Desktop are 64-bit.

---

## Other ways to flash

- **Download an image yourself:** every `.img.xz` file on a release can be written directly with Raspberry Pi Imager (**Choose OS → Use custom**) or balenaEtcher. You don't need to unzip it. Imager 2.0+ greys out its settings step for "Use custom" images, so set up WiFi with the `HamClock-Setup` hotspot on first boot (below).
- **Split images:** GitHub limits release files to 2 GB, so a bigger image comes as `.partNN` pieces and isn't in the picker. Join them first: `copy /b NAME.img.xz.part00+NAME.img.xz.part01 NAME.img.xz` on Windows, or `cat NAME.img.xz.part* > NAME.img.xz` on Mac or Linux.
- **Images you built or downloaded yourself:** to get Imager's settings step back, make a manifest for them with Python 3: `python3 tools/make-imager-manifest.py hamclock-*.img.xz`, then open the `hamclock.rpi-imager-manifest` it writes, as in the Quick Start.

**SD card:** 32 GB or more, A1/A2 rated, from a reputable brand (SanDisk, Samsung, Kingston). If Imager reports a "media error" partway through, try a different card first; it's almost always the card.

---

## First boot

### No WiFi configured yet?

Every image broadcasts a temporary hotspot called **`HamClock-Setup`** if it can't find a known network. Connect to it from your phone or laptop, and a setup page should pop up automatically (same as hotel/airport WiFi login pages) letting you pick your real network and enter its password. No monitor, keyboard, or Raspberry Pi Imager customization required.

### Finding the device

- **`web` variant**: open a browser to `http://<the Pi's IP address>`. Check your router's device list, or try `http://raspberrypi.local` if your network supports mDNS.
- **`desktop` / `fb0` variants**: HamClock should appear directly on the connected screen within about 10–15 seconds of boot.

### Default login

**Username:** `pi` **Password:** `pi`

This is a well-known default, printed on purpose so it's easy to remember and hand to non-technical users — but it means anyone who knows this repo exists knows how to log into any device built from it. That is why SSH is off by default. **Run `passwd` and change it** once you're set up, and always if you turn on SSH.

### Turning on SSH

SSH (remote login from another computer) is off until you ask for it. Either:

- **While flashing:** in Raspberry Pi Imager's settings step, turn on **Enable SSH**, and set your own username and password there too.
- **After flashing:** put the SD card in your computer, open the small drive called `bootfs`, and create an empty file named `ssh` (`ssh.txt` also works). Put the card back in the Pi and power it on. The Pi turns SSH on, keeps it on, and deletes the file. The login is still `pi` / `pi` unless you changed it, so run `passwd` straight away.

To turn it off again: `sudo systemctl disable --now ssh`.

### First-run setup

HamClock will ask for your callsign and other basic info the first time it runs. **Make sure your WiFi is actually connected before going past this screen** — HamClock does an NTP time check as part of setup, and running it before the network has fully settled can cause it to hang. If it does hang, unplug the Pi and power it on again, or, if you turned on SSH, log in and restart just HamClock:
```bash
# web / fb0 variants:
sudo systemctl restart hamclock.service

# desktop variant:
pkill hamclock
```
This is generally a one-time hiccup during the very first run, not a recurring issue.

---

## Display notes (`desktop` variant)

- HamClock renders at a **fixed 5:3 aspect ratio** (800x480, 1600x960, 2400x1440, or 3200x1920 — all the same shape, just bigger). Almost all modern monitors/TVs are 16:9, so unless your screen happens to support an exact 5:3 mode, you'll either see small black bars on the sides (aspect ratio preserved, no distortion) or need to scale the display to fill the screen (below).
- **Fullscreen is automatic** — no need to dig into HamClock's Setup menu.
- To eliminate black bars by having your monitor's own scaler fill the screen:
  ```bash
  xrandr --output HDMI-1 --scale-from 1600x960 --display :0
  ```
  (replace `1600x960` with whatever size you built, and `HDMI-1` with your actual output name from running `xrandr` with no arguments). This is already wired into the image as a system-wide session hook — it should apply automatically on every login without you needing to run it by hand.
- Chromium is pre-installed so HamClock's "open a web link" features work out of the box.

## Display notes (`fb0` variant)

- Draws straight to `/dev/fb0` — no desktop, no window manager, lowest overhead.
- Runs as a systemd service (`hamclock.service`) with automatic crash recovery.
- If colors look wrong or the picture doesn't display correctly, some displays need a specific framebuffer color depth — this can be tuned via the `HC_FB_DEPTH` build variable (see below).

---

## Building your own image

Go to **Actions → Build HamClock Raspberry Pi images → Run workflow**. Options:

| Input | What it does | Default |
|---|---|---|
| `hamclock_version` | Pin a specific HamClock release (e.g. `4.22`) | blank = latest |
| `hamclock_size` | Build size: `all`, `800x480`, `1600x960`, `2400x1440`, or `3200x1920`. `all` builds every size for every variant | `all` |
| `autostart` | Whether HamClock starts automatically on boot | `y` |
| `publish_release` | Also publish the images as a GitHub Release, with the picker manifest. Run from `main` it goes public; run from any other branch it stays a draft for you to check | off |

With `hamclock_size` set to `all` (the default), each of the six variants is built at all four sizes — 24 images from one run. Pick a single size to get just six. Jobs run in parallel, but GitHub limits concurrent jobs (about 20 on free plans), so some will queue. Build time is roughly 30–90 minutes per image (compiling C++ inside an emulated ARM environment isn't fast). Image filenames include the size, e.g. `hamclock-trixie-web-arm64-1600x960-...`.

**Downloading what you built:** Actions tab → your run → scroll to **Artifacts**. Each has the `.img.xz` (flash it directly, no need to unzip), a `.sha256` checksum and a one-image Imager manifest.

---

## What's actually in these images

A quick tour of what gets baked in beyond "HamClock is installed":

- **Default login** `pi`/`pi` via the same mechanism Raspberry Pi Imager itself uses, so the interactive first-boot setup wizard is skipped entirely
- **A welcome banner** on login with a security reminder about the default password
- **`en_US.UTF-8`** locale instead of Raspberry Pi OS's stock `en_GB.UTF-8`
- **WiFi onboarding** via [Comitup](https://github.com/davesteele/comitup) — the `HamClock-Setup` hotspot described above
- **Automatic crash recovery** — `web` and `fb0` run HamClock as a supervised systemd service that restarts on failure and re-restarts once the network genuinely comes online (not just "connected," but confirmed internet-reachable)
- **SSH off by default**, as in stock Raspberry Pi OS ([how to turn it on](#turning-on-ssh))
- **A custom boot splash** (`desktop` variant only) replacing the default Raspberry Pi Software logo

---

## Troubleshooting

**"Media error detected" while flashing** — almost always the SD card, not the image. Try a different card or reader; counterfeit/cheap cards commonly misreport their real capacity.

**WiFi hotspot never appears** — check `nmcli device status`; the WiFi interface should show as `disconnected` (available), not `unavailable`. If it's `unavailable`, the radio itself isn't ready — check `rfkill list` and `journalctl -u wifi-on.service`.

**HamClock isn't responsive / frozen after WiFi setup** — this was a real bug in earlier builds (the process could start before the network was actually ready) and has since been fixed via automatic restart-on-connect. If you're still hitting it, restart the service manually:
```bash
sudo systemctl restart hamclock.service   # web / fb0
```

**`desktop` variant boots to a blank/black screen or the wrong session** — check whether it fell back to a minimal Openbox-only session (a sign the primary desktop session failed to start) vs. genuinely nothing rendering; these have different causes. Check `journalctl -b` around the display-manager/session-startup lines for specifics.

**No desktop icon** — this only affects accounts that existed *before* an image update added the icon fix. A genuinely fresh flash + first boot should have it automatically; if not, check `/etc/skel/Desktop/` exists in the image and that your account is actually new.

---

## Credits

- [HamClock](https://ohb.hamclock.app) by the original author, distributed via the [Open HamClock Backend](https://github.com/openhamclock/hamclock) project
- [`pguyot/arm-runner-action`](https://github.com/pguyot/arm-runner-action) for the qemu-based image build pipeline
- [Comitup](https://github.com/davesteele/comitup) for WiFi captive-portal onboarding
- [Raspberry Pi OS](https://www.raspberrypi.com/software/) images from the Raspberry Pi Foundation

## Security note

These images ship with a well-known default password, by design, to keep setup simple. SSH is off, so that password can't be used over the network until you turn SSH on. **Change the password** (`passwd`) before deploying anywhere a stranger could reach the device, and don't publish built images somewhere untrusted people could grab one expecting that default to still be in place.
