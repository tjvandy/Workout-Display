# Remote Updates via Raspberry Pi Connect

**This is the preferred way to update the app once it's running.** Once set
up, it lets you push an update to the Pi from anywhere over the internet —
no physical media, no walking over to the Pi, and no SSH. The USB-drive/SD-card
process in [INSTALL.md](INSTALL.md#updating-the-app-later) still works and
stays fully offline, but is now the fallback for when GitHub/Connect access
isn't available.

**Why this doesn't count as "using SSH":** Raspberry Pi Connect's **Remote
Shell** is a terminal that runs in your browser, tunneled through
Raspberry Pi's own relay service — it's a different mechanism from the SSH
protocol, and your computer never opens a direct SSH connection to the Pi.
Getting files onto the Pi still can't use `scp` though (Connect has no
file-transfer feature, only a terminal), so this guide uses **git and
GitHub** instead — pushing from your computer with GitHub Desktop (no
command-line git needed), then pulling on the Pi through Remote Shell.

## One-time setup, part 1: pair the Pi with Raspberry Pi Connect

Skip this if you've already got Connect access to this Pi (as you
mentioned) — jump to "One-time setup, part 2" below.

1. Create a free Raspberry Pi ID at
   [id.raspberrypi.com](https://id.raspberrypi.com) if you don't have one.
2. On the Pi's own desktop (monitor/keyboard attached, same as the rest of
   this project's setup): open a terminal and run, if not already
   installed:
   ```
   sudo apt update && sudo apt install -y rpi-connect
   ```
3. Look for the Raspberry Pi Connect icon in the taskbar (log out and back
   in first if it just got installed). Click it, choose **Sign in**, and
   follow the prompt to authenticate with your Raspberry Pi ID.
4. From any browser afterward, go to
   [connect.raspberrypi.com](https://connect.raspberrypi.com), sign in, and
   the Pi should appear in your device list with a **Remote Shell** option.

## One-time setup, part 2: push the project to GitHub

A quick note on the two tools involved, since the names are easy to
confuse: **git** is the underlying program that records versions/changes of
your project; **GitHub** is a website that stores a copy of a git project
online so other computers (like the Pi) can download it; **GitHub Desktop**
is a free app that does all the git/GitHub work for you by clicking
buttons, instead of typing git commands in a terminal.

### 1. Create a GitHub account

Go to [github.com/join](https://github.com/join) if you don't already have
an account. It just needs an email address, a username, and a password —
like signing up for most websites.

### 2. Install and sign in to GitHub Desktop

Download [GitHub Desktop](https://desktop.github.com) and run the
installer — on Windows it installs and launches itself automatically, no
options to configure. The first time it opens, click **Sign in to
GitHub.com**. This opens your regular web browser to a GitHub login page;
sign in there (if you aren't already), click **Authorize**, and your
browser will hand control back to the GitHub Desktop app automatically.

### 3. Add this project as a local repository

In GitHub Desktop, go to **File → Add local repository**. A dialog appears
with a text box and a **Choose...** button — click **Choose...** and
browse to your project folder (`C:\Users\TJVanDerWerf\Secret Project`),
then click **Add repository**.

This project already has git set up internally (you can see a hidden
`.git` folder inside it if you show hidden files in Windows Explorer), so
GitHub Desktop should recognize it immediately and add it to the list of
repositories in its left sidebar. You should *not* see a message saying
"this directory does not appear to be a Git repository" — if you do,
double check you pointed it at the right folder.

### 4. Review and commit your files

After adding it, GitHub Desktop shows a **Changes** tab listing every file
in the project, each with a checkbox (checked by default) — this is what
will be included in your first "commit." A **commit** is just a saved
snapshot of the project at this exact moment, stored inside git's history;
making one doesn't send anything to the internet yet, it's purely local.

At the bottom-left, there's a small text box labeled "Summary" — type a
short description like `Initial commit`, then click the blue **Commit to
master** button underneath it.

### 5. Publish the repository to GitHub

A **Publish repository** button now appears near the top of the window —
click it. A dialog opens with:

- **Name** — pre-filled from your folder name (e.g. `Secret-Project`);
  feel free to rename it to something clearer, like `workout-display`.
- **Description** — optional, can leave blank.
- A checkbox: **"Keep this code private"** — checked by default.

**Recommendation: uncheck "Keep this code private."** This project doesn't
contain any passwords, API keys, or personal data — it's just the app code
you've been building. A public repository means anyone (including your Pi)
can download it with a plain `git clone`/`git pull` and no login step at
all, which is the simplest option for this use case.

If you'd rather keep it private anyway, that's fine too, but it changes
what happens on the Pi later: instead of `git pull` working silently, it
will interactively ask for a GitHub username and password. GitHub doesn't
accept your actual account password for this (they disabled that in 2021
for security) — you'd need to generate a **Personal Access Token** instead,
which is really just a long random string that acts as a stand-in password
with limited permissions. To generate one: on github.com, click your
profile picture (top-right) → **Settings** → scroll down to **Developer
settings** (bottom of the left sidebar) → **Personal access tokens** →
**Tokens (classic)** → **Generate new token (classic)**. Give it a name,
pick an expiration (a longer one, like 90 days or "no expiration," means
you won't have to redo this soon, at the cost of it being a longer-lived
credential — your call), tick the **repo** checkbox (this grants exactly
the read/write-to-repository access `git pull` needs, nothing more), and
click **Generate token**. Copy the long string it shows you immediately —
GitHub will never show it to you again after you leave the page. The first
time the Pi runs `git pull` against a private repo, it'll prompt for your
GitHub username, then a password — paste the token there (it won't show
any characters as you paste, same as any password prompt).

### 6. Publish

Click **Publish Repository** to finish. GitHub Desktop uploads everything
from your commit to a brand-new repository under your GitHub account —
this takes a few seconds. Afterward, the button that said "Publish
repository" changes to **Fetch origin** (used later for pulling down any
changes made elsewhere, not relevant here) — that's your confirmation it
worked.

### 7. Double-check it on github.com

In a browser, go to `github.com/<your-username>` and confirm the new
repository shows up, with `app`, `templates`, `static`, `deploy`,
`requirements.txt`, and the rest of the project's files inside it.

## One-time setup, part 3: clone it onto the Pi

On the repo's GitHub page, click **Code** → **HTTPS**, and copy the URL
(looks like `https://github.com/<your-username>/workout-display.git`).

Open **Remote Shell** from [connect.raspberrypi.com](https://connect.raspberrypi.com)
and run — note this clones to a *different* folder name than the existing
`~/workout-display` from your original SD-card install, to avoid clobbering
it before you're ready to switch over:

```
git clone https://github.com/<your-username>/workout-display.git ~/workout-display-git
```

Compare the two folders, confirm `~/workout-display-git` looks right, then
swap it into place (keeping your `.venv` so you don't have to reinstall
dependencies):

```
mv ~/workout-display/.venv ~/workout-display-git/.venv
mv ~/workout-display ~/workout-display-old
mv ~/workout-display-git ~/workout-display
chmod +x ~/workout-display/deploy/kiosk-launch.sh
```

The `chmod +x` shouldn't strictly be necessary (git tracks and restores the
executable bit correctly, unlike a USB drive or SD card), but costs nothing
to double-check here and after any update if the kiosk icon or autostart
ever stops launching.

From here on, `~/workout-display` is a git checkout, and `~/workout-display-old`
is your original copy — remove it once you're confident everything still
works (`rm -rf ~/workout-display-old`).

## Ongoing remote updates

Whenever you change the project on your computer:

1. In **GitHub Desktop**, review the changes, write a commit summary, click
   **Commit to master**, then **Push origin**.
2. Open **Remote Shell** on [connect.raspberrypi.com](https://connect.raspberrypi.com)
   and run:
   ```
   cd ~/workout-display
   git pull
   chmod +x deploy/kiosk-launch.sh
   .venv/bin/pip install -r requirements.txt
   sudo systemctl restart workout-display.service
   ```

No USB drive, no SD card, no walking over to the Pi.

## Verifying it worked

Since you're not standing in front of the Pi, use Connect's **Screen
Sharing** (also on the device's page at connect.raspberrypi.com) to
visually confirm the kiosk display picked up the change, or just check from
your phone/laptop at `http://<hostname>.local:8000/admin`.

## If something goes wrong

- `systemctl status workout-display.service` showing `failed` after an
  update — check `journalctl -u workout-display.service -e` for the
  traceback, same as any other update method.
- `git pull` failing with local changes conflicting — this shouldn't happen
  if the Pi's copy is only ever updated by pulling (never hand-edited
  directly on the Pi). If you did edit something directly on the Pi, run
  `git status` to see what's changed before deciding whether to keep or
  discard it (`git checkout -- <file>` discards a specific file's local
  edits).
