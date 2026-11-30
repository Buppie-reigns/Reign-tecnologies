"""Windows hotspot control for WiFiResell using the supported Windows tethering API.

This controls Windows' Wi-Fi tethering service directly from WiFiResell; it does
not automate the Settings window and does not depend on MyPublicWiFi.
"""
from __future__ import annotations

import asyncio
import platform
from dataclasses import dataclass


@dataclass
class HotspotResult:
    success: bool
    message: str
    client_count: int | None = None


class WindowsHotspotEngine:
    def __init__(self) -> None:
        self._manager = None

    @staticmethod
    def _load_api():
        if platform.system() != "Windows":
            raise RuntimeError("WiFiResell hotspot control only runs on Windows 10/11.")
        try:
            from winrt.windows.networking.connectivity import NetworkInformation
            from winrt.windows.networking.networkoperators import (
                NetworkOperatorTetheringManager,
                NetworkOperatorTetheringAccessPointConfiguration,
            )
        except ImportError as exc:
            raise RuntimeError(
                "Windows networking components are not installed. "
                "Install the packages in requirements.txt and run the packaged app."
            ) from exc
        return (
            NetworkInformation,
            NetworkOperatorTetheringManager,
            NetworkOperatorTetheringAccessPointConfiguration,
        )

    def _get_manager(self):
        if self._manager is not None:
            return self._manager
        NetworkInformation, Manager, _ = self._load_api()
        profile = NetworkInformation.get_internet_connection_profile()
        if profile is None:
            raise RuntimeError(
                "Windows cannot find an active internet connection. "
                "Connect this laptop to the Wi-Fi that supplies your internet, then retry."
            )
        self._manager = Manager.create_from_connection_profile(profile)
        return self._manager

    async def start(self, ssid: str, password: str) -> HotspotResult:
        ssid = ssid.strip()
        if not 1 <= len(ssid) <= 32:
            return HotspotResult(False, "Network name must contain 1 to 32 characters.")
        if len(password) < 8:
            return HotspotResult(False, "Wi-Fi password must contain at least 8 characters.")
        if len(password) > 63:
            return HotspotResult(False, "Wi-Fi password must not exceed 63 characters.")

        try:
            _, _, Config = self._load_api()
            manager = self._get_manager()
            config = Config()
            config.ssid = ssid
            config.passphrase = password

            configured = await manager.configure_access_point_async(config)
            # The API operation returns a status result; fail clearly if Windows
            # refuses the configuration rather than claiming the hotspot started.
            config_status = str(getattr(configured, "status", configured))
            if "success" not in config_status.lower():
                return HotspotResult(False, f"Windows rejected hotspot settings: {config_status}")

            result = await manager.start_tethering_async()
            status = str(result.status)
            if "success" not in status.lower():
                extra = getattr(result, "additional_error_message", "")
                detail = f" {extra}" if extra else ""
                return HotspotResult(False, f"Windows could not start the hotspot: {status}.{detail}")

            return HotspotResult(
                True,
                f"Hotspot started: {ssid}",
                int(manager.client_count),
            )
        except Exception as exc:
            return HotspotResult(False, self._friendly_error(exc))

    async def stop(self) -> HotspotResult:
        try:
            manager = self._get_manager()
            result = await manager.stop_tethering_async()
            status = str(getattr(result, "status", result))
            if "success" not in status.lower():
                return HotspotResult(False, f"Windows could not stop the hotspot: {status}")
            return HotspotResult(True, "Hotspot stopped.")
        except Exception as exc:
            return HotspotResult(False, self._friendly_error(exc))

    async def status(self) -> HotspotResult:
        try:
            manager = self._get_manager()
            state = str(manager.tethering_operational_state)
            count = int(manager.client_count)
            return HotspotResult(True, f"Windows hotspot state: {state}", count)
        except Exception as exc:
            return HotspotResult(False, self._friendly_error(exc))

    @staticmethod
    def _friendly_error(exc: Exception) -> str:
        message = str(exc)
        lowered = message.lower()
        if "capability" in lowered or "access is denied" in lowered or "0x80070005" in lowered:
            return (
                "Windows denied hotspot control. WiFiResell must be installed as a "
                "Windows MSIX package with the wiFiControl device capability declared. "
                "The source code includes that package manifest."
            )
        if "profile" in lowered or "connection" in lowered:
            return (
                "Could not use the current internet connection. Check that the laptop "
                "is connected to the source Wi-Fi and try again. Details: " + message
            )
        return f"{type(exc).__name__}: {message}"


def run_async(coro):
    """Run one WinRT async operation from the Qt UI thread."""
    return asyncio.run(coro)
