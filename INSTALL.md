# Install Guide: Workout Display on Raspberry Pi 4

Full walkthrough for a fresh Raspberry Pi 4, start to finish: flashing the
SD card through to a working kiosk display with live heart rate. Written for
someone who has never done anything like this before — every command is
explained, not just listed.

**This guide never uses SSH, or any other remote connection, between your
computer and the Pi.** The project files are copied onto the SD card
directly from your computer, and every command on the Pi is typed on a
terminal running locally on the Pi's own desktop, with a monitor, keyboard,
and mouse plugged directly into it.

(This doesn't affect the app itself once it's running — the admin page
(`/admin`) is still reached over your Wi-Fi/LAN from any other device, like
your phone or laptop, exactly as designed. Only *how you, the installer, set
up the Pi* avoids any network connection between your computer and it.)

For local development on your own machine instead, see the "Local
development" section of [README.md](README.md).

## A few terms, up front

- **Terminal** — a text window where you type commands instead of clicking
  things. On the Pi's desktop, look for a black terminal-screen icon in the
  taskbar, or open it from the applications menu (usually top-left, under
  **Accessories → Terminal**). You'll use this, on the Pi itself, for every
  command in this guide from step 4 onward.
- **`sudo`** — put in front of a command to run it with administrator
  permissions. The Pi will ask for your password when you use it (the same
  password you set up in step 1). This is normal, not an error.
- **`apt`** — Raspberry Pi OS's package manager: the tool used to install
  software (`sudo apt install <name>`).
- **Hostname vs. username** — these are two different things you both set
  in step 1, and it's an easy mix-up. The **hostname** (e.g. `scarifpi`)
  names the whole device on the network — it's what `http://scarifpi.local`
  refers to. The **username** (e.g. `tjvandy`) names *your account* on that
  device — it's what you type at the login screen, and it's what your home
  folder is named after (`/home/tjvandy`, never `/home/<hostname>`).
- **`~`** — shorthand for "your own home folder" (`/home/<your-username>` —
  e.g. `/home/tjvandy`, never the hostname). This guide uses `~` in every
  command so it works automatically no matter what username you chose —
  avoid typing a literal `/home/...` path yourself.
- Commands to type appear in gray boxes like this one — type (or copy/paste)
  them exactly, then press **Enter**:
  ```
  echo "like this"
  ```

## What you need

- Raspberry Pi 4 (any RAM size) with its official USB-C power supply
  (5V/3A) — an underpowered supply is a common cause of random reboots or a
  lightning-bolt icon in the corner of the desktop
- microSD card (16 GB+) and a way to write to it from your computer (an SD
  card slot or a cheap USB SD card reader)
- A monitor with HDMI input, a USB keyboard, and a USB mouse — plugged
  directly into the Pi. These are required for this guide, since you'll be
  typing every setup command on the Pi itself, not from your computer.
- A Windows/Mac/Linux computer, just to run Raspberry Pi Imager and copy
  files onto the SD card (this guide's screenshots/paths assume Windows;
  Mac/Linux are the same idea with different file paths)
- The Pi connected to your Wi-Fi or Ethernet (this is still needed so the
  app's admin page can be reached from other devices later, and so the
  Pi's clock stays correct — it's just never used to set the Pi up)
- A Garmin watch that supports **Broadcast Heart Rate**

You do **not** need to know git, GitHub, or SSH for this guide — the project
files are copied over using nothing but your computer's normal file
explorer.

## How this works: the two partitions on the SD card

When Raspberry Pi Imager writes Raspberry Pi OS, the card ends up with (at
least) two partitions:

- A small **boot partition** (labeled `bootfs`), formatted as FAT32 — the
  same format used by ordinary USB flash drives — which your computer can
  read and write to directly, no special software needed.
- A much larger **system partition** (`rootfs`), formatted as ext4 — a
  Linux-only filesystem — which Windows/Mac **cannot** open or browse. Your
  home folder (`~`, i.e. `/home/pi` or `/home/<your-username>` — where the
  app needs to end up) lives on this partition, which is why the project
  can't be dropped directly there from your computer.

The plan: copy the project onto the `bootfs` partition (which your computer
can see), boot the Pi with a monitor/keyboard attached, then run one command
**on the Pi's own terminal** to move the files from `bootfs` into your home
folder (`~`).

## 1. Flash Raspberry Pi OS

1. On your computer, download and install
   [Raspberry Pi Imager](https://www.raspberrypi.com/software/).
2. Put the microSD card into your computer (using its slot or a USB
   reader), then open Raspberry Pi Imager.
3. Click **"Choose Device"** and select **Raspberry Pi 4**.
4. Click **"Choose OS"** and select **Raspberry Pi OS (64-bit)** (under the
   main/recommended options at the top). This is the full "Desktop"
   version — don't pick a "Lite" option, since you'll need a working desktop
   both to run the kiosk display and to open a local terminal in this guide.
5. Click **"Choose Storage"** and select your microSD card. Double-check
   you've picked the right drive — writing the image erases whatever is on
   it.
6. Before/after clicking "Next", you'll be asked "Would you like to apply OS
   customisation settings?" — choose **Edit Settings** and set:
   - **Hostname**: `scarifpi` (this guide uses this hostname and the
     username below throughout — substitute your own if you use different
     values)
   - **Username and password**: username `tjvandy`, and a password you'll
     remember — you'll use this to log into the Pi's desktop and for `sudo`
     commands
   - **Wi-Fi SSID/password**: fill this in if the Pi will connect over
     Wi-Fi rather than a wired Ethernet cable
   - You do **not** need to turn on "Enable SSH" for this guide — leave it
     off, since it won't be used
   - Click **Save**
7. Click through to write the image. This takes a few minutes and verifies
   itself afterward. **Don't eject the card yet** — you'll use it again in
   the next step while it's still in your computer.

## 2. Copy the project onto the boot partition

1. Once Raspberry Pi Imager finishes writing and verifying, your computer
   should show a new drive, usually named **bootfs** (e.g. `E:\` in Windows
   File Explorer). Open it — you'll see files like `config.txt` and
   `cmdline.txt` already there. That's expected; your project will just sit
   alongside them.
2. Copy your project folder onto this drive, and rename the pasted copy to
   exactly `workout-display` — **all lowercase, exactly as shown** (the
   project folder is currently named "Secret Project", which has both a
   space and capital letters, neither of which play nicely with Linux
   commands). This matters more than it might seem: Linux treats
   `workout-display`, `Workout-Display`, and `Workout-display` as three
   completely different folder names. Every later command in this guide
   expects exactly `workout-display`, so if you type or paste a different
   capitalization here, later steps will fail to find the folder.
   - In File Explorer, copy `C:\Users\TJVanDerWerf\Secret Project`, paste it
     onto the `bootfs` drive, then rename the pasted copy to
     `workout-display`.
3. Eject the SD card properly (right-click the drive in File Explorer →
   **Eject**, or use the "Safely Remove Hardware" icon in the taskbar)
   before physically removing it — this avoids corrupting the copy.

## 3. Boot the Pi and log in

1. Insert the SD card into the Pi.
2. Plug in a monitor (HDMI), keyboard, and mouse directly to the Pi.
3. Connect power (and an Ethernet cable, if using a wired connection), and
   let it boot. First boot takes a couple of minutes — it may reboot itself
   once partway through, which is normal.
4. You'll land on the Raspberry Pi OS desktop, either automatically or after
   a login screen (enter the username/password you set in step 1).

From here on, every command in this guide is typed **on this desktop**,
using a terminal window open directly on the Pi — never from your own
computer.

## 4. Open a terminal and move the project into place

1. Open a terminal on the Pi's desktop: look for a black terminal-screen
   icon in the taskbar, or use the applications menu (top-left) →
   **Accessories → Terminal**.
2. Check that your files made it onto the boot partition. On current
   Raspberry Pi OS (Bookworm and later), it's mounted at `/boot/firmware`:
   ```
   ls /boot/firmware
   ```
   You should see `workout-display` listed alongside files like
   `config.txt`. (If it's not there, try `ls /boot` instead — older
   Raspberry Pi OS versions mount the boot partition there.)

   > If what's listed isn't spelled exactly `workout-display` (all
   > lowercase) — for example it shows up as `Workout-Display` — use
   > whatever exact spelling `ls` shows you as the *source* in the next
   > command, but keep the *destination* as lowercase `workout-display`
   > exactly as written below, since every later step in this guide expects
   > that exact name.
3. Copy it into your home folder, where the rest of this guide expects it
   (`~` always means your own home folder, whatever your username is):
   ```
   cp -r /boot/firmware/workout-display ~/workout-display
   ```
4. Confirm it copied correctly:
   ```
   ls ~/workout-display
   ```
   You should see `app`, `templates`, `static`, `deploy`,
   `requirements.txt`, and the rest of the project listed.

> The boot partition (`/boot/firmware`) is small and meant only for boot
> files — it's fine to leave your original copy there afterward, but you
> can also remove it once you've confirmed the copy worked, with
> `sudo rm -rf /boot/firmware/workout-display`, to keep things tidy.

## 5. Update the OS

Still in the terminal on the Pi:

```
sudo apt update && sudo apt full-upgrade -y
```

This refreshes the list of available software (`apt update`) and then
installs the latest updates (`full-upgrade -y` — the `-y` just means "yes,
proceed" automatically instead of asking to confirm). This can take several
minutes on a fresh install; that's normal. It will ask for your password
partway through (typed invisibly — no characters or dots appear, which is
normal terminal behavior).

```
sudo reboot
```

This restarts the Pi. Wait for it to boot back to the desktop and log in
again, then reopen a terminal the same way as step 4.

## 6. Install system dependencies

```
sudo apt install -y python3-venv python3-pip chromium-browser curl
```

This installs Python's virtual environment tool, pip (for installing Python
packages), the Chromium web browser (for the kiosk display), and `curl` (a
small tool the kiosk launcher uses to check the backend is ready). Bluetooth
and the Wayland/labwc desktop already ship with Raspberry Pi OS Bookworm, so
nothing extra is needed for those.

Confirm the Bluetooth adapter is present and powered on:

```
bluetoothctl show
```

Look for a line reading `Powered: yes`. If it instead says `no`, run:

```
bluetoothctl power on
```

Type `exit` if `bluetoothctl` puts you into its own interactive prompt
(`[bluetooth]#`) — that returns you to the normal shell.

## 7. Force HDMI audio output

The countdown beeps (and anything else the app plays) need to come out of
the screen's speakers over HDMI, not a headphone jack or a USB device that
might not even be connected. Raspberry Pi OS Bookworm uses PipeWire for
audio, but the simplest fix still goes through `raspi-config`:

```
sudo raspi-config nonint do_audio 2
```

`do_audio 2` forces HDMI output (`0` would be auto-detect, `1` would force
the 3.5mm headphone jack). This writes a system-wide default, so it's a
one-time step — no need to repeat it after reboots or updates.

If you still don't hear anything after that (some Bookworm setups need a
PipeWire-specific nudge as well), find and select the HDMI sink directly:

```
wpctl status
```

Look under the "Sinks" section for an entry mentioning HDMI (there may be
more than one if your Pi has two HDMI ports — pick whichever one your
screen is actually plugged into), note its ID number, then run:

```
wpctl set-default <id>
```

replacing `<id>` with that number.

## 8. Set up the Python environment

```
cd ~/workout-display
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
```

`cd` moves into the project folder. `python3 -m venv .venv` creates an
isolated Python environment just for this project (so its dependencies
don't clash with anything else on the system). The two `pip install` lines
then install the packages this app needs into that environment.

## 9. Grant Bluetooth access

Let the app use Bluetooth without running as root (the superuser account):

```
sudo usermod -aG bluetooth $(whoami)
```

`$(whoami)` fills in your actual username automatically, whatever it is.
This adds your user to the `bluetooth` group. Log out and back in (or
reboot with `sudo reboot`) for the change to take effect.

## 10. Enable Broadcast Heart Rate on the watch

On the Garmin watch itself, turn on **Broadcast Heart Rate** (the exact menu
location varies by model — usually under the heart rate widget/settings, or
an activity's data screen options). Leave it turned on before starting the
app.

Only one Bluetooth device can hold a connection to the watch at a time —
make sure no phone app (Garmin Connect, Zwift, etc.) is already connected to
it, or the Pi won't be able to.

## 11. Quick manual test (before wiring up autostart)

Run the server in the foreground first, in the terminal, so you can see
errors directly:

```
cd ~/workout-display
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

You should see log lines ending in something like
`Uvicorn running on http://0.0.0.0:8000`. Leave this running.

From another device on the same Wi-Fi/network as the Pi — your phone or
laptop — open a web browser and go to:

```
http://scarifpi.local:8000/admin
```

(if that doesn't load, find the Pi's IP address instead by running
`hostname -I` in the Pi's terminal, and use `http://<that-ip>:8000/admin`).
Confirm the **HR** tab shows `Connected`
and a live BPM once the watch is found — the Pi's terminal will also print
scan/connect progress lines as this happens.

When you're satisfied it works, go back to the Pi's terminal and press
**Ctrl+C** to stop the server.

## 12. Install the backend as a systemd service

A "systemd service" just means: the Pi will start this program automatically
every time it boots, and restart it automatically if it ever crashes,
without you needing to run the command from step 11 by hand.

Unlike the commands so far, the service file itself can't use the `~`
shortcut — it needs your actual username and home folder path written out.
The `deploy/workout-display.service` file that comes with the project
assumes your username is `pi`; this command fixes it up automatically for
whatever username you actually chose, then installs it:

```
cd ~/workout-display
sed -i "s/^User=pi$/User=$(whoami)/; s/^Group=pi$/Group=$(whoami)/; s#/home/pi/#$HOME/#g" deploy/workout-display.service
sudo cp deploy/workout-display.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now workout-display.service
sudo systemctl status workout-display.service
```

(If you're curious what that `sed` command did: it opened
`deploy/workout-display.service` and replaced the lines `User=pi`,
`Group=pi`, and every `/home/pi/` path with your real username and home
folder — the same fix you'd make by hand with a text editor, just done in
one step.)

The last command should show a green `active (running)` status (press `q`
to exit the status view if it doesn't return you to the prompt). If it
instead shows `failed`, run this to see what went wrong:

```
journalctl -u workout-display.service -e
```

> The `sed` command above assumes the project folder is named
> `workout-display` and lives directly in your home folder (as set up in
> step 4). If you renamed or moved it, open `deploy/workout-display.service`
> with `nano deploy/workout-display.service` afterward and adjust the
> `WorkingDirectory`/`ExecStart` lines by hand instead, then re-run the
> `cp`/`daemon-reload`/`enable --now` commands.

## 13. Autostart the kiosk display on boot

Raspberry Pi OS Bookworm uses Wayland with `labwc` as its desktop, which
uses a different autostart mechanism than older Raspberry Pi OS versions:

```
chmod +x deploy/kiosk-launch.sh
mkdir -p ~/.config/labwc
cat deploy/labwc-autostart >> ~/.config/labwc/autostart
```

`chmod +x` marks the launcher script as runnable. `mkdir -p` creates the
labwc config folder if it doesn't already exist. The `cat ... >>` line
appends the autostart instruction to labwc's autostart file (creating it if
needed) — `kiosk-launch.sh` itself waits for the backend to actually respond
before opening Chromium, so there's no race between the service starting up
and the browser trying to load the page too early.

## 14. Add a desktop icon (manual fallback)

In case autostart doesn't fire for some reason, or Chromium gets closed by
accident, this adds a clickable icon on the desktop that does exactly what
autostart does — wait for the backend, then open the kiosk display.

```
cp deploy/workout-display.desktop ~/Desktop/workout-display.desktop
sed -i "s#/home/pi/#$HOME/#g" ~/Desktop/workout-display.desktop
chmod +x ~/Desktop/workout-display.desktop
```

The first line copies the icon file onto the desktop; the `sed` line fixes
up the path inside it the same way step 12 did for the systemd service (in
case your username isn't `pi`); `chmod +x` makes it runnable.

Double-click the new **Workout Display** icon on the desktop to test it. The
first time you double-click a `.desktop` file like this, Raspberry Pi OS's
file manager will likely show a dialog asking whether to **Execute**,
**Execute in Terminal**, or **Display** it. Choosing **Execute** works, but
it'll ask again every single time you click the icon — here's how to make
it stop asking for good:

Open the file manager (double-click **File Manager** on the desktop, or
find it in the applications menu), then go to **Edit → Preferences →
General** tab, and tick the checkbox labeled **"Don't ask options on launch
executable file"**. Close the preferences window — from now on, double-
clicking the icon just runs it immediately.

> If that checkbox isn't present in your version of the file manager, the
> same setting can be applied from a terminal instead — add `quick_exec=1`
> under the `[ui]` section of `~/.config/pcmanfm/LXDE-pi/pcmanfm.conf` (for
> example with `nano ~/.config/pcmanfm/LXDE-pi/pcmanfm.conf`, since the
> exact section layout can vary, it's safest to look at the file yourself
> rather than blindly append a line), then log out and back in for it to
> take effect.

> If nothing visible happens for a while after double-clicking, that
> usually means the backend service isn't running — the icon (like
> autostart) waits indefinitely for `workout-display.service` to respond,
> with no on-screen message while it waits. Check
> `sudo systemctl status workout-display.service` in a terminal if that
> happens.

## 15. Reboot and verify

```
sudo reboot
```

After the Pi finishes rebooting into its desktop, Chromium should launch
fullscreen automatically, showing the clock/timer/heart-rate display. Confirm:

- [ ] The clock shows in the top-left corner, 12-hour format (e.g. `3:45`)
- [ ] The timer shows `00:00` and responds to start/pause/reset from
      `/admin` on another device
- [ ] The heart rate number changes color as BPM crosses the zone
      thresholds set on the **HR** tab
- [ ] The **HR** tab on `/admin` shows `Connected` and a live BPM from the
      watch
- [ ] The **Admin** tab shows the correct LAN IP/URL
- [ ] Quit Chromium (or unplug/replug power) and confirm the **Workout
      Display** desktop icon relaunches it manually

## Finding the admin URL later

- On the Pi's own terminal: `hostname -I`
- From another device: `http://scarifpi.local:8000/admin`, or check the
  **Admin** tab of the admin page itself (it displays this), or check your
  router's DHCP client list for the Pi's IP address.

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| No `bootfs` drive shows up on your computer after writing the image | Some computers need the card reinserted (eject and plug it back in) before Windows notices the new partition. Try that before re-flashing. |
| `ls /boot/firmware` doesn't show your project folder | Double-check you copied it onto the correct drive (`bootfs`, not some other drive letter) before ejecting, and that the SD card was ejected properly rather than yanked out mid-write. |
| `cp: cannot create directory '/home/pi/workout-display': No such file or directory` | This means you typed a literal `/home/pi/...` path instead of using `~/workout-display` as shown in this guide — and your username isn't actually `pi`, so `/home/pi` doesn't exist. Run `whoami` to see your real username, then use `~/workout-display` (which always resolves correctly) instead of typing `/home/pi` yourself. |
| `cp: cannot create directory '/home/<something>/...': No such file or directory`, where `<something>` looks like your device's hostname rather than your username | You've typed your **hostname** where your **username** belongs — they're different things (see the glossary above). Home folders are always `/home/<username>`, never `/home/<hostname>`. Just use `~` instead of typing either one out by hand. |
| `cp: cannot create directory '~/workout-display': File exists` | You've already run the copy once — either delete the old copy first (`rm -rf ~/workout-display`) or see the "Updating the app later" section below for the safe way to overwrite it. |
| Typed password shows nothing at all, not even dots | Normal terminal behavior — it's still receiving your keystrokes, just not displaying them. Type carefully and press Enter. |
| Can't find a Terminal icon on the desktop | Open the applications menu (top-left corner) → **Accessories → Terminal**, or right-click an empty part of the desktop for an "Open Terminal Here" option. |
| `systemctl status` shows `failed` | Run `journalctl -u workout-display.service -e` for the traceback. Common cause: wrong path/user in the unit file, or dependencies not installed in `.venv`. |
| Chromium shows a connection error instead of the display | The backend isn't running/reachable on `localhost:8000` — check `systemctl status workout-display.service`. |
| HR tab stuck on "Scanning…" or "Disconnected" | Confirm Broadcast Heart Rate is on and no other device is connected to the watch; run `bluetoothctl show` to confirm the adapter is powered; try the **Reconnect** button on the HR tab. |
| Can't reach `/admin` from another device | Confirm both devices are on the same Wi-Fi/network; try the Pi's IP directly (`hostname -I`, run on the Pi) instead of `.local` if mDNS isn't resolving; the service is bound to `0.0.0.0` by default in `workout-display.service`, so this shouldn't need changing. |
| Cursor visible over the kiosk display | `unclutter` (used to hide it on X11) doesn't work under Wayland/labwc; a Wayland-native alternative would need to be added separately — not included here. |
| `ls /media/$USER` shows nothing after plugging in a USB drive | Give it a few seconds to auto-mount, or open the desktop's file manager, which usually lists removable drives in its sidebar even if the auto-mount pop-up didn't appear. As a last resort, unplug and replug the drive. |
| USB drive is formatted exFAT/NTFS and won't mount | Raspberry Pi OS reads FAT32 and exFAT out of the box; NTFS sometimes needs `sudo apt install -y ntfs-3g` first. Reformatting the drive as FAT32 (via Windows' "Format" dialog) sidesteps this entirely for a drive this small. |

## Updating the app later

**Preferred: [REMOTE-UPDATE.md](REMOTE-UPDATE.md), via GitHub.** If you
have Raspberry Pi Connect access to this Pi, this is the method to use —
push updates from anywhere over the internet, no physical media, no
walking over to the Pi. The methods below are the fully-offline fallback,
for when GitHub/Connect access isn't set up or available.

**Easiest offline method: a USB flash drive.** Unlike the SD card, this doesn't require
shutting the Pi down or touching its boot partition at all — you plug the
drive into the running Pi, copy, and unplug.

1. On your computer, copy the updated project folder onto a spare USB
   flash drive, named exactly `workout-display` (same lowercase rule as
   step 2 of the initial install).
2. Eject the USB drive properly on your computer, then plug it into the Pi
   — no need to shut anything down first.
3. The Pi's desktop should auto-mount it (a file manager window may pop up
   on its own). Open a terminal and find its mount path:
   ```
   ls /media/$USER
   ```
   You'll see a folder named after the drive (e.g. its volume label).
4. Copy the update into place — swap `<drive-name>` for whatever `ls`
   showed you, and note the trailing `/.` on the source path, which copies
   the folder's *contents* into the existing `~/workout-display`,
   overwriting old files without touching your `.venv`, instead of nesting
   a new folder inside it:
   ```
   cp -r /media/$USER/<drive-name>/workout-display/. ~/workout-display/
   chmod +x ~/workout-display/deploy/kiosk-launch.sh
   cd ~/workout-display
   .venv/bin/pip install -r requirements.txt
   sudo systemctl restart workout-display.service
   ```
   The `chmod +x` line matters every time with this method: FAT32 (what the
   USB drive and SD card boot partition are formatted as) has no concept of
   Unix executable permissions, so `kiosk-launch.sh` loses its executable
   bit on every copy through this path, silently breaking both autostart
   and the desktop icon (both just run this same script) until it's
   restored.
5. Safely eject the drive before unplugging it — right-click it in the file
   manager and choose **Unmount**/**Eject**, or run
   `udisksctl unmount -b /dev/<device>` if you'd rather use the terminal
   (find `<device>` with `lsblk` if needed).

**Fallback: the SD card**, if you don't have a spare USB drive handy. This
one does require a shutdown, since you're pulling the card the Pi is
actually running from:

1. Shut down the Pi (from the desktop's power menu, or run `sudo poweroff`
   in its terminal), remove the SD card, and put it back into your
   computer's card reader.
2. Copy the updated project folder onto the `bootfs` drive again
   (overwrite the old `workout-display` folder there, or delete it first).
3. Eject the card properly, reinsert it into the Pi, and power it back on.
4. Log back into the desktop, open a terminal, and run:
   ```
   cp -r /boot/firmware/workout-display/. ~/workout-display/
   chmod +x ~/workout-display/deploy/kiosk-launch.sh
   cd ~/workout-display
   .venv/bin/pip install -r requirements.txt
   sudo systemctl restart workout-display.service
   ```
   (Same reason as the USB method above: FAT32 doesn't preserve the
   executable bit, so this needs re-applying after every copy through the
   boot partition.)

Either way, this is more manual than a network-based update (you're
physically handling media each time), which is the tradeoff for never
needing any connection between your computer and the Pi.
