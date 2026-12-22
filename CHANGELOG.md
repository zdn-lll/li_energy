# Changelog

## 1.3.4 — 2026-12-22

- Added a native Windows desktop build (`desktop.py` + PyInstaller + pywebview/WebView2); it runs the local Flask app in a native window without opening a browser.
- Added an Android build under `android/` using Chaquopy 17.2 and a WebView shell; the Flask server runs inside the app.
- Android shell supports file chooser for CSV import, CSV export to system Downloads, back navigation, and opening official H5 login links externally.
- Added compatibility fallbacks for older Android System WebView (Chrome 83 era): avoid `String.replaceAll` / `replaceChildren`, provide non-gap flex layout fallbacks and explicit `inset` positions.
- Build scripts: `scripts/build_windows.ps1`, `scripts/build_android.ps1`.
- Release binaries are attached to GitHub release `v1.3.4`; local builds land in `dist/`.

## 1.3.3 — 2026-12-22

- Renamed the monthly "充电口径" column to "百公里充电量", added `kWh/100km` units, formula tooltip, table explanation, and matching CSV header.

## 1.3.2 — 2026-12-22

- SOC is refreshed on page open (not only during a full sync) via `/api/battery/refresh`.
- VSS scope exchange tries both main-app and Livis OAuth clients; a kicked main-app session can still read SOC.
- Added "刷新 SOC" action; failures no longer zero the stored SOC.

## 1.3.1 — 2026-12-22

- Clearly labelled daily/monthly `elecEnergy` as official drive energy (excludes HVAC, infotainment, sentry, charging losses).
- Documented why official daily actual-consumption data is unavailable and how continuous SOC sampling could estimate it.

## 1.3.0 — 2026-12-22

- Added independent "理想同学 / Livis" OAuth login slot (separate client, keySuite KID/key, refresh and VSS scope handling) so the phone's main Li Auto app can stay signed in.

## 1.2.0 — 2026-12-22

- Added VSS live SOC reading via `Vehicle.Powertrain.Battery.ResidueBattery` (%).
- Auto-update SOC during sync; manual SOC remains a fallback.

## 1.1.3 — 2026-12-22

- Interactive daily chart tooltip (date, mileage, drive energy, drive consumption); touch and keyboard focus supported.
- Outlier days show their reason.

## 1.1.2 — 2026-12-22

- Fixed real `/travel/months` parsing (`yearEnergyList[].monthlyEnergyList[]`, `travelMil`) and aggregate `day`.
- First real sync verified.

## 1.1.1 — 2026-12-22

- Fixed first-sync gate (`overview.mode=empty`) and expired refresh-token cleanup.

## 1.1.0 — 2026-12-22

- Added new-device SMS login assist via official H5 and same-device PAKE polling; password kept in memory only.

## 1.0.0 — 2026-12-22

- Initial local Flask + SQLite dashboard with Li Auto travel and charge-record sync.
