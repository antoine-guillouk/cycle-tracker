# Hosting V2: the Mac rehearsal, then the Pi

How to serve the app to the owner's devices over Tailscale: first from the MacBook, to prove HTTPS
and the iPhone install before any hardware is bought, then from the Raspberry Pi. The decisions behind
it are ADRs [0010](adr/0010-serve-v2-from-a-home-pi-that-holds-only-ciphertext.md),
[0011](adr/0011-reach-the-pi-over-tailscale.md) and
[0012](adr/0012-install-on-the-iphone-home-screen-without-a-service-worker.md).

**Status: not run yet.** These steps are written from the tools' documentation. Correct this page as
you follow it.

Every step here is done by the owner, in a terminal or on the devices. None of it prints the data key
or the Garmin tokens, and neither ever goes to the Pi.

## 1. Tailscale, once

1. Create a Tailscale account. Sign in through an identity provider that has two-factor sign-in on
   (GitHub, for instance, with two-factor on the GitHub account): whoever controls that account can
   add a device to the network.
2. Install Tailscale on the Mac and on the iPhone, and sign in on both. On the Mac, in Settings, tick
   "Launch Tailscale at login": the daily push needs it running when the job starts.
3. In the admin console (<https://login.tailscale.com/admin/dns>), under DNS, check that MagicDNS is
   on, and read the tailnet's own name there. Keep it only if it says nothing about you (`tailXXXX.ts.net`
   is fine). If it contains your name, rename the tailnet on that page. **Do not enable HTTPS
   Certificates yet.**
4. Choose the name the Pi will have, and give it to the Mac for now (admin console, Machines, the
   "..." menu of the machine, "Edit machine name"). Two reasons:
   - The address is the app's identity on the phone. The saved key and the Home Screen app belong to
     it. If the Mac and later the Pi answer at the same address, nothing has to be installed twice.
   - A certificate publishes the name in public Certificate Transparency logs, for good. It must say
     nothing: not "cycle", not a person's name, not the name your employer gave the Mac.
5. Only now, on the DNS page, enable HTTPS Certificates. The page warns that machine and tailnet
   names go in public logs: that is why the names come first.

On the Mac, the command line of the Tailscale app is inside the app:

```
alias tailscale="/Applications/Tailscale.app/Contents/MacOS/Tailscale"
```

## 2. Can Tailscale and another VPN run together?

Skip this if you use no other VPN. Otherwise, settle it before buying the Pi. Tailscale's
documentation says iOS runs one VPN at a time, and that connecting another VPN turns VPN On Demand off
for Tailscale until it is connected by hand again.

If the other VPN is off by default, the two only meet when it is turned on on purpose, which makes
"one at a time" a small cost: switch it off to open the app. One check is
enough to know what to expect:

| Check | Result |
|---|---|
| iPhone, Tailscale on: turn the other VPN on. Which one stays connected? | |

The other checks are worth doing only if that one is a surprise:

| Check | Result |
|---|---|
| iPhone: does the other VPN reconnect by itself afterwards, and drop Tailscale? | |
| iPhone: with VPN On Demand on and Tailscale off, does opening the app's address wake Tailscale? | |
| Mac: with the other VPN connected, does `tailscale ping` reach the iPhone? | |

The Mac matters for the push: if the other VPN is on at 08:00 and it cuts Tailscale, that day's push fails
and the next sync pushes again. The phone shows the data getting older, nothing else.

If the two cannot be lived with after all, the fallback is option B of ADR 0011 (Meshnet with an own
domain). Only the server's certificate setup changes; the app and the sync do not.

## 3. The rehearsal on the Mac

Caddy serves the app on the Mac itself, in plain HTTP, on a port only the Mac can reach.
`tailscale serve` puts HTTPS in front of it for the tailnet. Nothing listens on the home network.

Install Caddy (`brew install caddy`), then, from the root of the repo:

```
(cd web && npm test && npm run build)

APP_DIR="$PWD/web/dist" DATA_DIR="$PWD/contract/fixtures" DATA_FILE=demo.bin \
  caddy run --config deploy/Caddyfile.mac
```

That serves the invented fixture. In another terminal:

```
tailscale serve --bg --https=443 localhost:8080
tailscale serve status          # shows the https://NAME.tailXXXX.ts.net address
```

### Check from the Mac

Replace `ADDRESS` with the address shown by `tailscale serve status`.

```
curl -sI https://ADDRESS/                       # 200, Content-Security-Policy, Cache-Control: no-cache
curl -sI https://ADDRESS/data.bin               # 200, Cache-Control: no-store
curl -sI https://ADDRESS/manifest.webmanifest   # 200, Content-Type: application/manifest+json
curl -sI https://ADDRESS/demo.key.txt           # 404: nothing else of the data directory is served
```

The `Content-Security-Policy` header must end with `frame-ancestors 'none'`.

### Check on the iPhone

Open the address in Safari, with Tailscale on.

| Check | Expected | Result |
|---|---|---|
| The page opens with no certificate warning | Yes | |
| Paste the fixture key (`contract/fixtures/demo.key.txt`) | The dashboard shows | |
| Does iOS offer to save the key as a password? | No. If it does, decline, and note it: that would copy the key to iCloud | |
| Share, "Add to Home Screen" | The name is "Orbite", the icon a grey ring on a dark square | |
| Open it from the Home Screen | No Safari bars. It asks for the key once more: an installed app has its own storage | |
| Close it fully, open it again | The dashboard shows without asking for the key | |
| The layout on the phone's width | The ring, the countdown and the legend fit; the "?" windows stay inside the card | |
| Tap "Oublier la clé", turn Tailscale off, paste the key again | "Serveur injoignable", "Activez Tailscale, puis réessayez.", with "Réessayer" and no "Changer la clé" | |
| Turn Tailscale on, come back to the app | The dashboard shows by itself | |
| Leave the app open, come back to it the next day | The day number has moved on, with no reload by hand | |
| Close the app fully, turn Tailscale off, open it | iOS's own "cannot connect" page: the app's screen cannot show, the page itself comes from the server. Note what it looks like | |
| Same, with VPN On Demand on | Tailscale wakes and the app opens | |
| Tap "Oublier la clé", stop Caddy on the Mac, paste the key again | An error screen with "Réessayer" and no "Changer la clé" | |

A dashboard already on screen stays there when the server becomes unreachable the same day: what it
shows is still right. The app only loads again on a new day, or after a failed load.

### Then with the real file

Stop Caddy and start it again on the file the sync writes:

```
APP_DIR="$PWD/web/dist" DATA_DIR="$HOME/Library/Application Support/cycle-tracker" \
  caddy run --config deploy/Caddyfile.mac
```

In the installed app, tap "Oublier la clé". Then move the key to the phone, leaving no copy behind:

1. If the Mac runs a clipboard-history app (Raycast, Alfred, Paste, Maccy), pause it or exclude the
   terminal first. Otherwise it keeps the key in its history.
2. On the Mac, from `sync/`, run `uv run python -m scripts.cycle_sync show-key` and copy the key.
3. Paste it on the phone through Universal Clipboard. Do not send it through Messages, Mail or Notes.
4. On the Mac, copy something else to replace the key in the clipboard, and clear the terminal
   (Cmd-K) so that the key does not stay in its scrollback.

### When done

```
tailscale serve reset
```

Stop Caddy. Leave the Mac its neutral name until the Pi takes it: the app installed on the phone, and
its key, then carry over to the Pi.

## 4. The Pi: system

What ends up on the Pi: the built app, the encrypted file and two public keys. Never the data key,
never the Garmin tokens. A stolen Pi reveals nothing, and a dead one is replaced by following this
page again.

In the commands below, `ADMIN` is the admin account you create, `NAME` the neutral machine name and
`ADDRESS` its full Tailscale name (`NAME.tailXXXX.ts.net`).

1. Flash Raspberry Pi OS Lite (64-bit) with Raspberry Pi Imager. In its settings: the neutral
   hostname, an admin account that is not `pi`, SSH with public-key authentication only and your
   Mac's public key, and the Wi-Fi if the Pi is not wired.
2. Boot it and connect from the home network: `ssh ADMIN@NAME.local`.
3. Update, and let security updates install themselves:

   ```
   sudo apt update && sudo apt full-upgrade
   sudo apt install unattended-upgrades
   sudo dpkg-reconfigure -plow unattended-upgrades
   ```

4. Refuse passwords and root over SSH. Create `/etc/ssh/sshd_config.d/10-hardening.conf`:

   ```
   PasswordAuthentication no
   KbdInteractiveAuthentication no
   PermitRootLogin no
   ```

   Then `sudo sshd -t && sudo systemctl reload ssh`.

## 5. The Pi: Tailscale

1. Install Tailscale following <https://tailscale.com/download/linux>, then `sudo tailscale up`.
   Do not pass `--ssh`: Tailscale SSH stays off, so that being on the network is not enough to log in
   (ADR 0011). Logging in takes an ordinary SSH key.
2. In the admin console, Machines:
   - Give the Mac its own name back, and give the Pi the neutral name.
   - "Disable key expiry" on the Pi. Otherwise it drops off the network after 180 days.
   - "Disable key expiry" on the Mac too. An expired Mac stops pushing without any error on the
     phone other than data getting older.
3. From the Mac, `ssh ADMIN@ADDRESS` must now work. Use that address from here on.

Optional, later: an access rule in the admin console so that the phone reaches the Pi on port 443
only, and the Mac on 22 and 443.

## 6. The Pi: firewall

Connect over Tailscale first (`ssh ADMIN@ADDRESS`), or the last command cuts your own session.

```
sudo apt install ufw
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow in on tailscale0
sudo ufw allow 41641/udp          # lets Tailscale connect devices directly
sudo ufw enable
```

Check from a device on the home network with Tailscale off, using the Pi's home address: ports 22
and 443 must not answer.

## 7. The Pi: Caddy

1. Install Caddy from its own package repository:
   <https://caddyserver.com/docs/install#debian-ubuntu-raspbian>. It runs as the user `caddy`.
2. Let that user ask Tailscale for the certificate. Add this line to `/etc/default/tailscaled`, then
   `sudo systemctl restart tailscaled`:

   ```
   TS_PERMIT_CERT_UID=caddy
   ```

3. Create the directories. The app and the data are kept apart, so that deploying the app can
   never delete the data file.

   ```
   sudo mkdir -p /srv/orbite/app /srv/orbite/push/data
   sudo chown ADMIN: /srv/orbite/app
   ```

4. From the Mac, copy the configuration (the two files go side by side):

   ```
   scp deploy/Caddyfile deploy/app.caddy ADMIN@ADDRESS:/tmp/
   ```

   On the Pi: `sudo mv /tmp/Caddyfile /tmp/app.caddy /etc/caddy/`.
5. Give Caddy its three values with `sudo systemctl edit caddy`:

   ```
   [Service]
   Environment=SITE_NAME=ADDRESS
   Environment=APP_DIR=/srv/orbite/app
   Environment=DATA_DIR=/srv/orbite/push/data
   ```

6. `sudo systemctl restart caddy`, then `systemctl status caddy`. The configuration turns off
   Caddy's admin endpoint, so a change always needs a restart: `reload` does not work.

## 8. The Pi: the account that receives the file

An account that can do one thing: write into one directory, over SFTP. It has no shell, no password
and no forwarding, and it is locked inside its directory.

```
sudo adduser --system --group --no-create-home --home /srv/orbite/push \
  --shell /usr/sbin/nologin cycle-push
sudo chown root:root /srv/orbite/push
sudo chmod 755 /srv/orbite/push
sudo chown cycle-push:caddy /srv/orbite/push/data
sudo chmod 2750 /srv/orbite/push/data
```

The last line matters: the directory hands its group, Caddy's, to every file put in it. The sync
uploads the file readable by its owner and that group only.

Create `/etc/ssh/sshd_config.d/20-cycle-push.conf`:

```
Match User cycle-push
    AuthorizedKeysFile /etc/ssh/authorized_keys/%u
    ChrootDirectory /srv/orbite/push
    ForceCommand internal-sftp -d /data
    AllowTcpForwarding no
    AllowAgentForwarding no
    X11Forwarding no
    PermitTTY no
    PasswordAuthentication no
```

The key that may push is added in the next section. Then `sudo sshd -t && sudo systemctl reload ssh`.

## 9. The Mac: the push key

The sync pushes with a key of its own, which can do nothing but replace that one encrypted file.

1. Create it, with a passphrase:

   ```
   ssh-keygen -t ed25519 -C orbite-push -f ~/.ssh/orbite_push
   ```

2. Install its public half on the Pi, in a file that only root can change:

   ```
   scp ~/.ssh/orbite_push.pub ADMIN@ADDRESS:/tmp/
   ```

   On the Pi:

   ```
   sudo mkdir -p /etc/ssh/authorized_keys
   echo "restrict $(cat /tmp/orbite_push.pub)" | sudo tee /etc/ssh/authorized_keys/cycle-push
   rm /tmp/orbite_push.pub
   ```

3. Record the Pi's host key, and check it against the Pi itself. On the Pi:
   `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`. On the Mac:

   ```
   ssh-keyscan -t ed25519 ADDRESS > ~/.ssh/known_hosts_orbite
   ssh-keygen -lf ~/.ssh/known_hosts_orbite
   ```

   The two fingerprints must be the same.
4. Add the alias to `~/.ssh/config`:

   ```
   Host orbite-push
       HostName ADDRESS
       User cycle-push
       IdentityFile ~/.ssh/orbite_push
       IdentitiesOnly yes
       UserKnownHostsFile ~/.ssh/known_hosts_orbite
       UseKeychain yes
       AddKeysToAgent yes
   ```

5. Put the passphrase in the Keychain: `ssh-add --apple-use-keychain ~/.ssh/orbite_push`.
6. Try it by hand: `sftp orbite-push` must open in `/data`; `quit` to leave. `ssh orbite-push` must be
   refused.
7. Run the sync once with the push, from `sync/` (this calls Garmin once):

   ```
   CYCLE_PUSH_TARGET=orbite-push uv run python -m scripts.cycle_sync run
   ```

   Expect `synced: True` then `pushed: True`. On the Pi, `sudo ls -l /srv/orbite/push/data` shows
   `cycle-data.bin`, owned by `cycle-push`, group `caddy`, mode `rw-r-----`.

   If it says `pushed: False`, do not run the sync again to find out why: every run calls Garmin,
   and repeated calls are what gets the account blocked. Look for the cause with `sftp -v
   orbite-push`, which shows each step of the connection, until step 6 works. The next daily sync
   pushes the file.
8. Make the daily job push:

   ```
   uv run python -m scripts.install_launchd --push-target orbite-push
   ```

   Then remove and load the job again with the two `launchctl` commands it prints. Loading it runs
   the sync once more, so do this once.

To verify: the next morning, `~/Library/Logs/cycle-tracker/sync.log` ends with `pushed: True`. If it
says `pushed: False` there while the push works by hand, launchd could not get the passphrase. The
fallback is a push key without a passphrase: it still can only replace one encrypted file.

## 10. Deploying the app

From the root of the repo, on the Mac:

```
(cd web && npm test && npm run build)
rsync -rt --delete web/dist/ ADMIN@ADDRESS:/srv/orbite/app/
```

Check as in section 3, with `curl -sI https://ADDRESS/` and `/data.bin`, then open the app on the
phone. If the rehearsal used the same address, the installed app and its key are already there.
Otherwise install it and paste the key as in section 3.

On the iPhone, turn on VPN On Demand in the Tailscale app, so that opening the app wakes Tailscale.

## 11. Upkeep

- **A new version of the app:** the two commands of section 10.
- **A change to the Caddy configuration:** copy the files again, `sudo systemctl restart caddy`.
- **The phone shows "Dernière synchronisation il y a N jours":** the Mac did not sync or did not
  push. Look at the end of `~/Library/Logs/cycle-tracker/sync.log`.
- **The Pi is replaced:** follow sections 4 to 10 again. The next sync fills it. Record the new host
  key (section 9, step 3): the sync refuses a server whose key it does not know.
- **The push key is lost or exposed:** remove its line from `/etc/ssh/authorized_keys/cycle-push`
  and make a new one.
