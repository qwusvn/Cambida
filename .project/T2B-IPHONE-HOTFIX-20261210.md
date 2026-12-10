# T2B iPhone hotfix — 2026-12-10

## Scope and verified state
- User requested remote T2B first, document now and release later. No new GitHub release authorized by this task.
- T2B updater failed at 11:41 with go2rtc.exe locked (3 orphan processes); Cambida stopped after partial copy. Restored exact public 2.4.4 package after SHA256/460 file checks, preserved config/token/identity, restarted. Then applied scoped HTML/native backend hotfix.
- Remote backup: `D:/cambida-hotfix-iphone-20261210/index.before.html` and `cambida_app.before.pyd` (original 2.4.4); complete package/state backup in `D:/cambida-recovery-244`. Do not publish state backups.
- Current Cambida PID 14768; internal/public ping HTTP200. Remote HTML SHA256 `0E861EB9C1CA2E8226553D0EA86507A7235FC71166B681FCC0486F6BC63E5B85`; backend `00405F84AAFEE3F34FEC075D1BCB2FAC370DE7913D86CBF95B6ECCED0051BB64`. Protected config/token/identity hashes unchanged.

## Changes
- iPhone QR replay no longer redirects from LAN. User watches/cuts on LAN. On completed cut only, iOS HTTP redirects through `/iphone-save/cam<ID>/<filename>` to HTTPS `/save/cam<ID>/<filename>` using existing one-time 60s HMAC handoff. Validates direct LAN, license, camera privacy, camera-owned safe existing clip. HTTPS page resumes exact completed file, not live/list/merge. Public unauthenticated access still requires viewer auth. Ticket scope/replay/tamper protection retained.
- Local camera IP/user no longer imply an NVR. Selected Local no longer becomes all sources. T2B Local list measured HTTP200/92ms; previous NVR port81 error verified in logs.
- Local merge stream-copy HEVC is tagged hvc1 (bounded head/tail inspection), including concat/fallback, without transcoding AVC or altering originals. Original clip `merge_cam1_f2e63fcc.mp4` was HEVC hev1, 2880x1620 +AAC, 200.74s, 62805567 bytes. Added non-destructive same-size hvc1 copy `merge_cam1_f2e63fcc_iphone.mp4`. Apple-device playback/save acceptance pending.
- Share button locked until native share promise settles; cancellation is not an error; failed preparation no longer incorrectly enables Ready. Revoke share object URLs. Preparing title differs from completed title. Avoid competing native preview download during iOS share preparation.

## Verification / open issues
- 328 pytest +22 subtests; 53 Node tests PASS. Coordinator self-review and scoped diff check. Modern Web Guidance performance consulted; Web Share-specific search yielded no relevant guide.
- Actual T2B iPhone User-Agent GET /replay/cam1 remains local HTTP200. Actual LAN handoff follows to exact HTTPS save page HTTP200. Public authenticated page snapshot shows completed clip download screen; screenshot tool returned inconsistent page image, do not count it as reliable final visual proof. Prior real live image 640x360 verified. No real iPhone Photos save proven by desktop browser.
- Remaining: original HEVC WASM replay downloads full ~100MB clip before first frame and stayed loading on public desktop probe; LAN-first removes tunnel overhead but is not proof buffering is fixed. Tight cut handles unchanged. Camera2 NetSDK connect error after restart remains; do not alter hardware config without diagnosis.
- Updater orphan go2rtc omission in APP_NAMES and no restart after partial-copy failure are diagnosed but not fixed in this hotfix. Do not claim update reliability repaired. No auto-retry update/release.
