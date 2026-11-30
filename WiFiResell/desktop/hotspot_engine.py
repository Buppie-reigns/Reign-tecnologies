"""WiFiResell hotspot engine for Windows 10/11.

Preferred portable path: Windows WLAN Hosted Network + Internet Connection
Sharing (ICS), when the installed Wi-Fi driver reports Hosted Network support.
This path requires an elevated process and pywin32.

The Windows Wi-Fi tethering WinRT API remains available as a future packaged
MSIX path, but it requires the wiFiControl package capability.
"""
from __future__ import annotations

import json
import platform
import re
import subprocess
import time
from dataclasses import dataclass


@dataclass
class HotspotResult:
    success: bool
    message: str
    client_count: int | None = None


def _run(args: list[str], timeout: int = 25) -> subprocess.CompletedProcess:
    return subprocess.run(
        args, capture_output=True, text=True, errors="replace",
        timeout=timeout, check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def _is_admin() -> bool:
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


class WindowsHotspotEngine:
    def _check_windows_admin(self):
        if platform.system() != "Windows":
            raise RuntimeError("WiFiResell hotspot control requires Windows 10/11.")
        if not _is_admin():
            raise PermissionError(
                "WiFiResell needs administrator permission to configure the hotspot "
                "and Windows Internet Connection Sharing. Close it and reopen using "
                "'Run as administrator'."
            )

    def _drivers(self) -> str:
        result = _run(["netsh.exe", "wlan", "show", "drivers"])
        if result.returncode != 0:
            raise RuntimeError(result.stderr or result.stdout or "Could not read Wi-Fi driver information.")
        return result.stdout

    def _hosted_network_supported(self) -> bool:
        output = self._drivers()
        match = re.search(r"Hosted network supported\s*:\s*(Yes|No)", output, re.I)
        if not match:
            raise RuntimeError(
                "Windows did not report the Wi-Fi driver's Hosted Network capability. "
                "This laptop may require the packaged Windows tethering API path."
            )
        return match.group(1).lower() == "yes"

    def _powershell_json(self, command: str):
        result = _run([
            "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-Command", command,
        ])
        if result.returncode != 0:
            raise RuntimeError(result.stderr or result.stdout or "Windows network query failed.")
        raw = result.stdout.strip()
        if not raw:
            return []
        data = json.loads(raw)
        return data if isinstance(data, list) else [data]

    def _adapter_rows(self):
        return self._powershell_json(
            "Get-NetAdapter -IncludeHidden | Select-Object Name,InterfaceDescription,Status,ifIndex "
            "| ConvertTo-Json -Compress"
        )

    def _find_hosted_adapter(self):
        rows = self._adapter_rows()
        candidates = [
            row for row in rows
            if "hosted network virtual adapter" in str(row.get("InterfaceDescription", "")).lower()
            or "hosted network" in str(row.get("Name", "")).lower()
        ]
        if not candidates:
            candidates = [
                row for row in rows
                if "wi-fi direct virtual adapter" in str(row.get("InterfaceDescription", "")).lower()
            ]
        up = [row for row in candidates if str(row.get("Status", "")).lower() == "up"]
        return (up or candidates)[0] if (up or candidates) else None

    def _find_upstream_adapter(self):
        rows = self._powershell_json(
            "$r=Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue "
            "| Sort-Object RouteMetric,InterfaceMetric | Select-Object -First 1; "
            "if($r){Get-NetAdapter -InterfaceIndex $r.InterfaceIndex "
            "| Select-Object Name,InterfaceDescription,Status,ifIndex} "
            "| ConvertTo-Json -Compress"
        )
        if not rows:
            raise RuntimeError("No active default internet route was found. Connect to your source Wi-Fi first.")
        row = rows[0]
        if str(row.get("Status", "")).lower() != "up":
            raise RuntimeError("The selected internet adapter is not connected.")
        return row

    def _configure_ics(self, public_name: str, private_name: str):
        try:
            import pythoncom
            import win32com.client
        except ImportError as exc:
            raise RuntimeError("Windows sharing component missing. Install requirements.txt (pywin32).") from exc

        pythoncom.CoInitialize()
        try:
            manager = win32com.client.Dispatch("HNetCfg.HNetShare")
            connections = list(manager.EnumEveryConnection)
            by_name = {}
            for connection in connections:
                props = manager.NetConnectionProps(connection)
                by_name[str(props.Name).casefold()] = connection

            public = by_name.get(public_name.casefold())
            private = by_name.get(private_name.casefold())
            if public is None:
                raise RuntimeError(f"Could not locate the source internet connection '{public_name}' for sharing.")
            if private is None:
                raise RuntimeError(f"Could not locate the hotspot adapter '{private_name}' for internet sharing.")

            # Clear previous ICS configuration only on these two selected
            # connections; do not alter sharing on unrelated adapters.
            public_cfg = manager.INetSharingConfigurationForINetConnection(public)
            private_cfg = manager.INetSharingConfigurationForINetConnection(private)
            try:
                if public_cfg.SharingEnabled:
                    public_cfg.DisableSharing()
            except Exception:
                pass
            try:
                if private_cfg.SharingEnabled:
                    private_cfg.DisableSharing()
            except Exception:
                pass

            public_cfg.EnableSharing(0)   # 0 = public / internet source
            private_cfg.EnableSharing(1)  # 1 = private / hotspot network
        finally:
            pythoncom.CoUninitialize()

    def _disable_ics(self, private_name: str | None = None):
        try:
            import pythoncom
            import win32com.client
            pythoncom.CoInitialize()
            try:
                manager = win32com.client.Dispatch("HNetCfg.HNetShare")
                for connection in manager.EnumEveryConnection:
                    props = manager.NetConnectionProps(connection)
                    if private_name is None or str(props.Name).casefold() == private_name.casefold():
                        cfg = manager.INetSharingConfigurationForINetConnection(connection)
                        if cfg.SharingEnabled:
                            cfg.DisableSharing()
            finally:
                pythoncom.CoUninitialize()
        except Exception:
            # Stopping the radio network should still be attempted even if ICS
            # cleanup reports a COM error.
            pass

    def start(self, ssid: str, password: str) -> HotspotResult:
        ssid = ssid.strip()
        if not 1 <= len(ssid) <= 32:
            return HotspotResult(False, "Network name must contain 1 to 32 characters.")
        if len(password) < 8 or len(password) > 63:
            return HotspotResult(False, "Wi-Fi password must contain 8 to 63 characters.")

        try:
            self._check_windows_admin()
            if not self._hosted_network_supported():
                return HotspotResult(
                    False,
                    "Your Wi-Fi driver reports that legacy Hosted Network is not supported. "
                    "We must use the packaged Windows tethering API build instead; this "
                    "portable engine cannot start a hotspot on this driver."
                )

            configured = _run([
                "netsh.exe", "wlan", "set", "hostednetwork",
                "mode=allow", f"ssid={ssid}", f"key={password}", "keyUsage=persistent",
            ])
            if configured.returncode != 0 or "successfully" not in configured.stdout.lower():
                return HotspotResult(False, configured.stdout.strip() or configured.stderr.strip() or "Windows rejected hotspot configuration.")

            started = _run(["netsh.exe", "wlan", "start", "hostednetwork"])
            if started.returncode != 0 or "successfully" not in started.stdout.lower():
                return HotspotResult(False, started.stdout.strip() or started.stderr.strip() or "Windows could not start the hotspot.")

            adapter = None
            for _ in range(12):
                time.sleep(1)
                adapter = self._find_hosted_adapter()
                if adapter:
                    break
            if not adapter:
                return HotspotResult(
                    False,
                    "Windows started the hosted network, but its virtual Wi-Fi adapter was not found. "
                    "The network may be visible, but internet sharing has not been configured."
                )

            upstream = self._find_upstream_adapter()
            self._configure_ics(str(upstream["Name"]), str(adapter["Name"]))
            time.sleep(2)
            status = self.status()
            return HotspotResult(
                True,
                f"Hotspot started and internet sharing configured: {ssid}",
                status.client_count if status.success else 0,
            )
        except Exception as exc:
            return HotspotResult(False, f"{type(exc).__name__}: {exc}")

    def stop(self) -> HotspotResult:
        try:
            self._check_windows_admin()
            adapter = self._find_hosted_adapter()
            if adapter:
                self._disable_ics(str(adapter["Name"]))
            stopped = _run(["netsh.exe", "wlan", "stop", "hostednetwork"])
            if stopped.returncode != 0 and "not started" not in stopped.stdout.lower():
                return HotspotResult(False, stopped.stdout.strip() or stopped.stderr.strip() or "Windows could not stop the hotspot.")
            return HotspotResult(True, "Hotspot stopped.")
        except Exception as exc:
            return HotspotResult(False, f"{type(exc).__name__}: {exc}")

    def status(self) -> HotspotResult:
        try:
            if platform.system() != "Windows":
                return HotspotResult(False, "WiFiResell hotspot control requires Windows 10/11.")
            result = _run(["netsh.exe", "wlan", "show", "hostednetwork"])
            output = result.stdout
            state = "Started" if re.search(r"Status\s*:\s*Started", output, re.I) else "Not started"
            count_match = re.search(r"Number of clients\s*:\s*(\d+)", output, re.I)
            count = int(count_match.group(1)) if count_match else 0
            return HotspotResult(True, f"Hosted Network: {state}", count)
        except Exception as exc:
            return HotspotResult(False, f"{type(exc).__name__}: {exc}")
