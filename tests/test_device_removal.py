"""Tests for removing client and mesh devices from the device registry."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from tests.module_loader import load_cudy_module


const = load_cudy_module("const")
device_info = load_cudy_module("device_info")

INIT_PATH = Path(__file__).resolve().parents[1] / "custom_components" / "cudy_router" / "__init__.py"
ENTRY_ID = "entry123"
CLIENT_MAC = "AA:BB:CC:DD:EE:01"
MESH_MAC = "11:22:33:44:55:66"


def _entry(**options) -> SimpleNamespace:
    return SimpleNamespace(entry_id=ENTRY_ID, options=options)


def _client_identifiers(mac: str = CLIENT_MAC) -> set[tuple[str, str]]:
    normalized = mac.replace(":", "").lower()
    return {(const.DOMAIN, f"{ENTRY_ID}-device-{normalized}")}


def _mesh_identifiers(mac: str = MESH_MAC) -> set[tuple[str, str]]:
    return {(const.DOMAIN, f"{ENTRY_ID}-mesh-{mac}")}


def _data(clients=(), mesh=()) -> dict:
    return {
        const.MODULE_DEVICES: {const.SECTION_DEVICE_LIST: [{"mac": mac} for mac in clients]},
        const.MODULE_MESH: {const.SECTION_MESH_DEVICES: {mac: {"name": mac} for mac in mesh}},
    }


def test_router_device_is_never_removable() -> None:
    assert device_info.device_removal_allowed(_entry(), _data(), {(const.DOMAIN, ENTRY_ID)}) is False


def test_disconnected_client_is_removable() -> None:
    assert device_info.device_removal_allowed(_entry(), _data(), _client_identifiers()) is True


def test_connected_client_is_not_removable() -> None:
    assert (
        device_info.device_removal_allowed(_entry(), _data(clients=[CLIENT_MAC.lower()]), _client_identifiers())
        is False
    )


def test_client_selected_as_tracker_is_not_removable() -> None:
    entry = _entry(**{const.OPTIONS_TRACKED_DEVICE_MACS: [CLIENT_MAC.replace(":", "").lower()]})

    assert device_info.device_removal_allowed(entry, _data(), _client_identifiers()) is False


def test_client_selected_in_device_list_by_mac_is_not_removable() -> None:
    entry = _entry(**{const.OPTIONS_DEVICELIST: [CLIENT_MAC]})

    assert device_info.device_removal_allowed(entry, _data(), _client_identifiers()) is False


def test_client_selected_in_device_list_by_hostname_is_not_removable() -> None:
    entry = _entry(**{const.OPTIONS_DEVICELIST: "Xiaomi Gateway"})

    assert (
        device_info.device_removal_allowed(entry, _data(), _client_identifiers(), ("xiaomi gateway", None))
        is False
    )
    assert device_info.device_removal_allowed(entry, _data(), _client_identifiers(), ("Laptop", None)) is True


def test_mesh_node_is_removable_only_once_gone_from_the_router() -> None:
    assert device_info.device_removal_allowed(_entry(), _data(mesh=[MESH_MAC]), _mesh_identifiers()) is False
    assert device_info.device_removal_allowed(_entry(), _data(), _mesh_identifiers()) is True


def test_removal_is_allowed_when_router_data_is_unavailable() -> None:
    assert device_info.device_removal_allowed(_entry(), None, _client_identifiers()) is True


def test_devices_of_another_entry_or_domain_do_not_block_removal() -> None:
    identifiers = {("other_domain", ENTRY_ID), (const.DOMAIN, "other-entry-device-aabbccddee01")}

    assert device_info.device_removal_allowed(_entry(), _data(clients=[CLIENT_MAC]), identifiers) is True


def test_integration_exposes_device_removal_hook() -> None:
    source = INIT_PATH.read_text(encoding="utf-8")

    assert "async def async_remove_config_entry_device(" in source
    assert "device_removal_allowed(" in source
