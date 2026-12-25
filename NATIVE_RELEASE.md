# Cambida 2.3 release/update contract

### 2.4.7 - KN administrator support

The bundled `kn.exe` is the same Windows x64 build distributed separately.
Opening it manually now requires Windows administrator approval through UAC.
If approval is declined, KN does not start. Its runtime files are stored in
`Program Files\KN Runtime`; its existing registration is reused when opened
under the same Windows account. KN remains separate from Cambida and is not
started with the recorder or with Windows. Close any running KN session
before installing this update so its executable can be replaced.

### 2.4.6 - ControlHub KN diagnostics

This local build retains the 2.4.5 licensing bot and token precedence.
Existing installations do not need to configure another bot for replay.

With the matching ControlHub Worker, `/kn xx` checks the existing active
`xx.hhan24.org` site while Cambida is running. No additional enrollment or
listener is needed for diagnosis. `system.ping` and `cambida.status` are
read-only; the latter returns the app version and last tunnel-health result.
The normal `/api/ping` monitor response is unchanged. The signed probe needs
the original machine ID, current named tunnel token, matching bound domain
and a system clock within 60 seconds of ControlHub. Reconnect after reassignment.

After acquiring the single-instance lock the packaged app starts a second
`Cambida.exe --recorder-health` process, not another recorder. It checks the
local API and PID every ten seconds. Three missed checks after a successful
ping mark the app unresponsive; 90 seconds without an initial response marks
a startup timeout. It reports transitions and the parent's exit, then exits.
It cannot restart the app, accept commands or check recording quality.
`logs/recorder-health.log` records local status. Only signed state, version,
domain, timestamp and an installation fingerprint go to ControlHub. The
Worker needs `0012_cambida_health.sql`. If live verification fails, `/kn xx`
can return the last report with `connected:false`, not a control session.
Missing credentials, broken configuration or lost connectivity may prevent
delivery; an old report is not evidence of the current state.

The manual Windows remote support client `kn.exe` is a separate file beside
`Cambida.exe`. Open it directly when support is needed, even if Cambida is
down. Use its own KN registration, not the recorder's occupied hostname.
Close it from its tray menu to end support. Neither the recorder, health
monitor nor updater starts KN. Once opened, the Rust listener and tunnel stay
available, but the 114-tool Node host starts only on a valid leased request.
Health probes do not wake it. It unloads after five idle minutes when no
request, stream, tracked work or lock is active. This does not change the
separate recorder health monitor. Before building, put the verified KN standby
binary in `staging/support/kn.exe` or supply `--kn-exe PATH`. The packager and
validator check its SHA-256. Close KN before updating to a different KN build.

Isolated checks: `python -B -m unittest discover -s tests -p test_kn_status.py`
and `python -B -m unittest discover -s tests -p test_recorder_health.py`.

### Earlier releases

Cambida 2.3.0 is the first schema-2 full-package baseline. Cambida 2.3.1 adds
client self-registration with ControlHub: a client no longer needs a
server-generated installer ZIP or a manually entered Cloudflare subdomain.
Cambida 2.3.2 is the updater bridge for 2.3.0 clients: release health checks no
longer contain a fixed localhost port, and the running app prefers the updater
shipped inside the release being installed. The current updater runs independently as updater.exe; the external watchdog
is no longer started or packaged.

## Automatic ControlHub provisioning (2.3.1+)

1. Cambida creates and persists a machine ID plus a private client secret.
2. If no Cloudflare subdomain/token is configured, the client registers itself
   with `https://server.hhan24.org` and receives a short pairing code.
3. ControlHub shows registered clients to the administrator.
4. The administrator assigns the client to a Cambida site.
5. Cambida polls automatically, receives the assigned subdomain + Tunnel Token,
   saves them locally, and starts the Named Tunnel.
6. The client-reported `server_port` is used for Cloudflare ingress, so an
   existing shop running on port 8000 or another configured port does not need
   a manual Cloudflare edit.

Manual subdomain claim and legacy one-time bootstrap remain supported for
backward compatibility.

From 2.4.4, a configured subdomain that does not exist in ControlHub (HTTP 404)
no longer traps the client in a claim retry loop. The installation continues
authenticated self-registration and waits for administrator assignment. The
assigned hostname must match the configured hostname before any token/config
is replaced. Authentication, conflict, server and network failures remain
errors; the client never creates public domains without administrator approval.

The release keeps cloudflared.exe for the tunnel connection. Manual tunnel
installation scripts in cloudflared_setup are no longer packaged; ControlHub
supplies the domain and token. Existing local tokens remain supported.

## Runtime-state preservation (2.3.3+)

- Release ZIPs never contain `config.json`, database, shop identity, Tunnel
  Token, ControlHub client secret, video, logs or caches. Copying/extracting a
  full package over an existing Cambida directory therefore does not overwrite
  those files.
- Small identity-critical state (`config.json`, `tunnel_token.txt`,
  `controlhub_machine_id.txt`, `controlhub_client_secret.txt` and legacy
  `controlhub_bootstrap.json`) is additionally mirrored outside the install
  tree under `%LOCALAPPDATA%\Cambida\runtime-state`.
- A frozen Cambida release restores only missing files from that vault before
  the first-run seed is considered. Existing runtime files always win, so
  repeating migration/startup is idempotent.
- `config.release.json` is only a clean first-install seed. It is never merged
  over an existing runtime config. Its web-server default is 8000.

## Power and firewall (2.3.8+)

- While the application runs it holds `ES_CONTINUOUS | ES_SYSTEM_REQUIRED`, so
  Windows does not enter sleep and recording continues unattended. The
  assertion lives on a dedicated thread and is released when the application
  quits; the display may still turn off.
- The frozen executable is added to the Windows Firewall inbound allow list as
  a program rule named `Cambida CCTV`. The rule is created silently when the
  process already has administrator rights. For an administrator account with
  UAC enabled, the first start asks for elevation once; a refused request is
  remembered in `%LOCALAPPDATA%\Cambida\firewall-elevation.json` so the prompt
  is not repeated (delete that file to allow the request again). Accounts
  outside the Administrators group are never prompted and the previous
  firewall behaviour is kept. A confirmed elevation that has not produced the
  rule yet is retried on the next start.
- Both features are best effort and never block recording; results are logged
  in `logs/system.log`.

## Update flow

1. Cambida checks the latest GitHub Release and selects <version>.zip.
2. It copies updater.exe outside the install directory on the same drive,
   then launches it silently. Cambida does not exit if that launch fails.
3. The independent updater removes the old watchdog's autostart and stops
   Cambida plus its child processes belonging to this installation.
4. It downloads the ZIP to a temporary directory on the same drive and checks
   the release version, manifest hashes and archive paths before copying.
5. It reads the installed update_exclude.txt; if absent, the release's TXT
   supplies the initial policy. Each nonempty line is a relative file or
   directory path. # starts a comment. Matching is case-insensitive and a
   directory rule covers its whole subtree. Listed paths are skipped; all
   other release files are overwritten, including read-only files, except
   that an identical `kn.exe` is left in place to avoid a Windows file lock.
6. It launches the entrypoint in the new update.json and reports an error
   if the process exits immediately. Details are in logs/updater.log.

A failed download or validation restarts the original application without
overwriting it. A copy or startup failure is logged as failure. There is no
automatic restart watchdog, transaction journal, stabilization window or automatic rollback.
Files absent from the ZIP are left in place.

updater.ps1 is only a compatibility bridge for older 2.3.x clients that
already download and launch a payload updater. It delegates to the
updater.exe shipped in that payload. Since 2.3.7, that bridge also works for
installations at a drive root (`D:\`): it falls back to the system temp
directory when the installation has no parent directory, quotes arguments
with the Windows `CommandLineToArgvW` rules so a trailing backslash cannot
escape the closing quote, and restarts the application if the hand-off fails
instead of leaving the recorder stopped. Its parameter signature
(`-Payload -Target -OldPid -CleanupRoot`) is unchanged for 2.3.4 clients.

## Preserved local data

The entire copy policy is in update_exclude.txt, including the TXT itself.
Its defaults preserve configuration, databases, identity/token files,
videos, caches and logs. Edit that one file to change what survives an update.
Removing a line permits a matching release file to overwrite the local file.

## Browser behavior

Starting the server is headless. The application no longer opens a browser
automatically. The tray menu remains the explicit way to open the local UI.

## HEVC browser replay with native audio (2.4.0+)

Local HEVC MP4 replay uses the self-hosted libde265 WASM Worker by default,
including on LAN HTTP. It supports timeline seek, playback speed and sequential
clips without server transcoding. This implementation caps each completed local
clip at 1 GiB (1 GB); NVR playback and live preview keep their existing paths.
The clip is buffered in browser memory, so very long clips need roughly the
file size in free RAM on the viewing device; the server never transcodes.
HEVC replay was accepted on iPhone by the user; this is not a universal
device performance guarantee.

Codec routing (2.4.2+): a small ranged MP4 header probe decides the player.
H.264 clips use the browser's native <video> element (hardware decoding and
native audio); H.265 clips use the WASM decoder above. A clip that the HEVC
demuxer rejects falls back to native playback, so mixed H.264/H.265
recordings both work. From 2.4.3, live preview uses the original server MJPEG
sub stream directly on single-camera, cut and all-camera screens, without
WebRTC negotiation (OpenCV decodes H.264 and H.265 alike). Replay and cut
players show a loading indicator while fetching, buffering or seeking; it
clears when video is ready or an error is reported. Camera configuration,
the configured server port and the recording pipeline are unchanged.

Audio extension (2.4.0): local MP4 audio is repackaged in-browser as an
audio-only MP4 Blob, preserving timing/edit lists and original media bytes.
A speaker button enables sound after a user gesture; seek, pause and rate stay
aligned to rendered video, with drift correction. Clips without audio remain
silent without a speaker button. Native audio codec support (AAC) is handled
by the browser; no server transcode or extra dependency is introduced. Each new
clip starts muted so browser autoplay restrictions cannot block video.

## Windows login startup and protected tray exit (2.4.1+)

- The native application registers its own executable in the current user's
  Windows Run key. It starts in the background on login, without opening a
  browser, and no longer depends on an old `run.cmd` launcher. Run the new
  version once to register its installed path. This is login startup, not a
  Windows service running before login.
- Selecting **Thoát** in the tray requires the fixed source-controlled master
  password. It is separate from all config/admin passwords, stored only as a
  PBKDF2 digest, and cannot be viewed or changed through the app.
- Wrong passwords, Cancel, closing the dialog or a dialog error never authorize
  shutdown. Recording continues while the password dialog is open. Automatic
  updates and application restarts retain their existing independent paths.
- This protects the application's own Exit command, not Task Manager, Windows
  shutdown or a Windows administrator. It is not an OS security boundary.

## Packaging

Build 2.4.4 with:

```powershell
.\package_native.ps1 -Version 2.4.4
```

Every GitHub release from 2.3.0 onward must attach the complete
`<version>.zip` asset. Delta packages are intentionally not used.
