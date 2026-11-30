#!/usr/bin/env python3
"""Read-only Windows network diagnostics for WiFiResell.

This tool does not start a hotspot, change adapter settings, expose saved Wi-Fi
passwords, or modify Windows networking. It collects the information needed
to choose a compatible hotspot-sharing implementation.
"""
from __future__ import annotations

import ctypes
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def run_command(args: list[str], timeout: int = 20) -> dict:
    try:
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return {
            "returncode": result.returncode,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
        }
    except FileNotFoundError:
        return {"error": f"Command not found: {args[0]}"}
    except subprocess.TimeoutExpired:
        return {"error": f"Command timed out: {' '.join(args)}"}
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}


def is_admin() -> bool:
    if platform.system() != "Windows":
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def collect() -> dict:
    if platform.system() != "Windows":
        return {
            "error": "WiFiResell network diagnostics must be run on Windows 10/11.",
            "platform": platform.platform(),
        }

    powershell = [
        "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-Command",
        "$ErrorActionPreference='SilentlyContinue'; "
        "$adapters=Get-NetAdapter -IncludeHidden | "
        "Select-Object Name,InterfaceDescription,Status,MacAddress,LinkSpeed, "
        "InterfaceIndex,Virtual; "
        "$sharing=Get-Service SharedAccess | "
        "Select-Object Name,Status,StartType; "
        "[pscustomobject]@{Adapters=$adapters;InternetConnectionSharing=$sharing} "
        "| ConvertTo-Json -Depth 4",
    ]

    report = {
        "application": "WiFiResell Network Diagnostics",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "windows": platform.platform(),
        "administrator": is_admin(),
        "safety": "Read-only. No network settings were changed.",
        "netsh_wlan_drivers": run_command(
            ["netsh.exe", "wlan", "show", "drivers"]
        ),
        "netsh_wlan_interfaces": run_command(
            ["netsh.exe", "wlan", "show", "interfaces"]
        ),
        "adapter_and_sharing_service": run_command(powershell),
    }
    return report


def main() -> None:
    report = collect()
    output = Path(__file__).resolve().parent / "network_diagnostics_report.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print()
    print(f"Report saved to: {output}")
    print("Review the report before sharing it. It includes adapter names and MAC addresses.")


if __name__ == "__main__":
    main()
