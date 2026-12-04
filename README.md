# V2Ray Connect

An Android V2Ray/Xray client project.

## Build status

This repository is being bootstrapped on top of the open-source [v2rayNG](https://github.com/2dust/v2rayNG) Android client. The first CI workflow builds an upstream debug APK as a reproducible baseline. It is **not yet a rebranded/customized V2Ray Connect app**.

## Planned work

- Rebrand the Android application and launcher icon.
- Add simple VLESS / VMess / Trojan / Shadowsocks import flows.
- Support pasted share links, QR import, and subscription URLs.
- Add subscription refresh and server selection.
- Build APKs automatically with GitHub Actions.

## Build

Open **Actions → Build Android APK → Run workflow**. The generated APK is uploaded as a workflow artifact.

## Upstream and licensing

The Android VPN implementation is based on [2dust/v2rayNG](https://github.com/2dust/v2rayNG), which is licensed under GPL-3.0. Preserve applicable license notices and source availability when distributing modified builds.
