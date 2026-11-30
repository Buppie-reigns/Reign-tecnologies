# WiFiResell Windows desktop app

This is the first Windows desktop application milestone. It uses Microsoft's
`NetworkOperatorTetheringManager` API to configure, start and stop Windows
tethering from inside WiFiResell. It does not automate the Windows Settings
screen and does not call MyPublicWiFi.

Microsoft documents this API as the way to create a tethering manager from the
active internet connection profile, configure its access point, start/stop
tethering, and read client count/state:
- https://learn.microsoft.com/en-us/uwp/api/windows.networking.networkoperators.networkoperatortetheringmanager
- https://learn.microsoft.com/en-us/uwp/api/windows.networking.networkoperators.networkoperatortetheringmanager.createfromconnectionprofile

## Implemented in source

- Set hotspot SSID and password.
- Start and stop Windows tethering.
- Read Windows tethering state and connected-client count.
- Display Windows errors instead of reporting false success.

Not yet implemented: customer captive portal interception, per-device internet
authorization/blocking, traffic accounting, package expiry enforcement,
Daraja STK Push/callback verification, and a signed installer.

## Development run

On Windows 11 with Python 3.11 or 3.12:

```powershell
cd WiFiResell\desktop
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py app.py
```

## Windows package capability

Microsoft documents that `CreateFromConnectionProfile` requires the
`wiFiControl` device capability in the app package manifest. This repository
includes `Package.appxmanifest` declaring that capability. A plain unpackaged
Python run may be denied by Windows even when the code and dependencies are
installed. A distributable build must package the desktop executable and its
dependencies as an MSIX, use a signing certificate, and ensure the manifest
Publisher matches that certificate. The manifest's logo assets must also be
provided before packaging.

## First acceptance test

1. Connect the laptop to the Wi-Fi network that supplies internet.
2. Close MyPublicWiFi so it is not competing for the hotspot.
3. Install/run the signed WiFiResell package.
4. Set a network name and a password of at least eight characters.
5. Press **Start Hotspot** and wait for Windows to report success.
6. Connect a phone and verify that it can browse the internet.
7. Press **Stop Hotspot** and verify that the network stops.

## Important product distinction

A working hotspot is not yet a paid hotspot. The current source controls
Windows tethering but does not yet block unpaid clients or grant paid access.
That requires a separate access-control/gateway layer. M-Pesa activation must
wait for server-side Daraja callback verification.
