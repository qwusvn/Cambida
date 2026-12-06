# Cambida 2.4.3 — release evidence

- Root: `D:\1\cambida` (main machine source, not techpc).
- Authorized task: incorporate direct MJPEG live preview and replay loading into main source, then publish the full release. No remote device update/restart in this release task.
- Source revision: `78f3f41c82116b332ceafa848c1ccbacd983179b` (`c10`), containing `d856067` (`c8`, direct MJPEG) and `64c3a5c` (`c9`, replay loading).
- Before packaging: 323 pytest + 13 subtests PASS, 51 Node tests PASS. One existing requests dependency compatibility warning. Coordinator self-review and diff check PASS.
- Existing isolated build environment: Python 3.13.5, Cython 3.1.6, PyInstaller 6.16.0. No dependency install authorized or performed.
- Build command: `package_native.ps1 -Version 2.4.3`. Do not run Cambida for packaging verification.
- Config SHA256 before release: `510599ff14acd052c7475f6ecacb9f8e8488dcff26b44f11bfbd8ac9cbc4e4b1`.
- Pre-existing untracked `icon.svg` preserved, excluded from release and commit.
- Known inherited limitation: Telegram credential embedded in unchanged native application module, previously acknowledged by user for publication. Never record its plaintext value. Package scan must not introduce local machine credentials.
- Build complete: `release/2.4.3.zip`, SHA256 `894d404a292d78ff9f6ec954ae1874e7e6a39f817b6ec135f1d550c6e5bc426b`. EXE file/product version both 2.4.3.
- Offline validator PASS: 462 files, 460 manifest hashes; source snapshot matches disk. Packaged UI bytes exactly match main source, direct MJPEG and replay loading present. All 23 native application binaries unchanged from 2.4.2; local secret scan found no new exposure. Existing SDK MSVC90/OpenCV/requests warnings unchanged.
- DONE: atomic non-force push of main and annotated v2.4.3; both resolve to source `78f3f41c82116b332ceafa848c1ccbacd983179b`.
- GitHub release `471201571` published public/latest, not draft/prerelease: https://github.com/qwusvn/Cambida/releases/tag/v2.4.3 . ZIP asset `841010387`, 238185206 bytes; GitHub SHA256 matches local exactly.
- Public unauthenticated ranged download PASS: HTTP 206, `bytes 0-63/238185206`, ZIP signature `504b0304`. Runtime archive check PASS: no private application bytecode, ctypes.wintypes present. No application/device launched and no manual remote device update/restart performed by this release task.
