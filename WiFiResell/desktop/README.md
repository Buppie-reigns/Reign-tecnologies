# WiFiResell Windows desktop app

## Current implementation

The desktop UI is connected to a Windows hotspot engine that attempts to use:
- Windows WLAN Hosted Network (`netsh wlan`)
- Windows Internet Connection Sharing (ICS) through the Windows HNetCfg COM API

This portable route works only when the installed Wi-Fi driver reports
`Hosted network supported: Yes`. The engine checks that first and reports a
clear error if the driver does not expose it. MyPublicWiFi working does not
guarantee that the legacy Hosted Network interface is enabled; it may use a
different Windows tethering mechanism or driver-specific path.

The separate Windows WinRT tethering API path is documented by Microsoft, but
it requires the `wiFiControl` device capability in a packaged app manifest.
See:
- https://learn.microsoft.com/en-us/uwp/api/windows.networking.networkoperators.networkoperatortetheringmanager.createfromconnectionprofile
- https://learn.microsoft.com/en-us/uwp/api/windows.networking.networkoperators.networkoperatortetheringmanager

## Run on Windows 11

1. Download the repository ZIP from GitHub and extract it.
2. Open `WiFiResell/desktop`.
3. Install Python 3.11 or 3.12 if it is not already installed. During setup,
   select **Add Python to PATH**.
4. Double-click `install_and_launch.bat`.
5. Approve the Windows administrator prompt.
6. Connect the laptop to its normal internet Wi-Fi, then enter the hotspot
   network name and password and press **Start Hotspot**.
7. Connect a phone and test internet access.

Close MyPublicWiFi before testing WiFiResell so both programs do not compete
for the same Wi-Fi adapter. Start MyPublicWiFi again only after stopping
WiFiResell.

The first launch installs the Python dependencies into a local `.venv`
folder. It does not change Windows network settings until you press Start.

## Build a Windows executable

After running `install_and_launch.bat` once, double-click
`build_windows.bat`. The output is `dist/WiFiResell/WiFiResell.exe`.
This is a portable folder build, not yet a signed commercial installer.

## Current limitations

- No customer portal interception or per-device authorization yet.
- No time/data usage enforcement yet.
- No M-Pesa integration yet; manual admin confirmation is the planned first
  sales workflow.
- Connected-client count depends on the Windows Hosted Network command output.
- Internet sharing is configured through Windows ICS. The selected upstream
  connection is the active default-route adapter.

## Troubleshooting

If the app reports that Hosted Network is unsupported, do not repeatedly run
it or change random adapter settings. That means this portable path is not
available on the driver. The next build must use a packaged Windows
`NetworkOperatorTetheringManager` app with the `wiFiControl` capability or
another driver-supported route.

If the hotspot starts but clients have no internet, stop WiFiResell and send
the exact error message. ICS may not have found the correct virtual adapter
or source connection on that Windows installation.
