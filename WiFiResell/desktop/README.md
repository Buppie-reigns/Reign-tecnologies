# WiFiResell — Windows network engine

This folder contains the first Windows-side engineering utility.

## Network diagnostics (read-only)

Run on the Windows 11 laptop that currently runs MyPublicWiFi:

```powershell
py network_diagnostics.py
```

It creates `network_diagnostics_report.json` in this folder and prints the same report. The report includes:
- Windows version and whether the terminal is elevated
- Wi-Fi driver capabilities reported by Windows
- Current WLAN interface state
- Network adapters, including virtual adapters
- Internet Connection Sharing (ICS / SharedAccess) service state

**Safety:** this first utility is read-only. It does not start/stop a hotspot, alter Internet Connection Sharing, change firewall rules, or reveal saved Wi-Fi passwords.

## Why diagnostics come first

MyPublicWiFi is a compiled Windows executable. Static inspection can reveal executable metadata and imported Windows libraries, but it does not provide its source code or prove its exact hotspot implementation. WiFiResell will implement its own network-sharing engine; it will not require MyPublicWiFi to be installed.

Windows 11 hotspot behavior depends on the Wi-Fi adapter, driver, Windows build, and Internet Connection Sharing/virtual networking state. We must identify the laptop's actual capabilities before choosing the control method. The legacy `netsh wlan hostednetwork` feature is not a reliable assumption for modern Windows 11 adapters.

## Planned engine milestones

1. Collect and review diagnostics from the target laptop.
2. Implement hotspot start/stop using a supported Windows networking interface for that machine.
3. Verify internet forwarding from the upstream Wi-Fi adapter to the hotspot clients.
4. Discover connected clients and their network identities.
5. Add per-customer authorization and time/data enforcement at a network gateway layer.
6. Connect verified Daraja M-Pesa callbacks to package activation.

A hotspot broadcast alone is not a paid-access control system. Payment activation must not be treated as proof that Windows has actually restricted or enabled a customer's traffic.
