"""Expose the packaged piano-camera icon as a freedesktop StatusNotifierItem."""

# D-Bus signatures are annotations interpreted by dbus-next.
# ruff: noqa: F821

import asyncio
import os
import shutil
import subprocess
from io import BytesIO

from dbus_next import Message
from dbus_next.aio import MessageBus
from dbus_next.constants import MessageType, NameFlag, PropertyAccess, RequestNameReply
from dbus_next.errors import DBusError
from dbus_next.service import ServiceInterface, dbus_property, method
from PIL import Image

from . import MENUBAR_ICON_NAME, MENUBAR_SIZES, menubar_asset_bytes

_NAME = "org.clangorvisualismachina.StatusNotifierItem"
_ITEM_PATH = "/StatusNotifierItem"
_WATCHER = "org.kde.StatusNotifierWatcher"
_WATCHER_PATH = "/StatusNotifierWatcher"
_PROPERTIES = "org.freedesktop.DBus.Properties"
_ICON_FILES = (
    "PianoCameraMenubar.png",
    "PianoCameraMenubar@2x.png",
    "PianoCameraMenubar@3x.png",
)


class TrayError(RuntimeError):
    """The icon cannot register with the current desktop session."""


def _pixmaps() -> list[list]:
    """Encode packaged PNGs as the network-order ARGB pixels expected by SNI hosts."""
    result = []
    for size, filename in zip(MENUBAR_SIZES, _ICON_FILES, strict=True):
        with Image.open(BytesIO(menubar_asset_bytes(filename))) as source:
            red, green, blue, alpha = source.convert("RGBA").split()
            argb = Image.merge("RGBA", (alpha, red, green, blue)).tobytes()
        result.append([size, size, argb])
    return result


def _launch() -> None:
    from clangor_visualis_machina.icons import _cvm_executable

    executable = str(_cvm_executable(executable=None))
    for program, args in (
        ("xdg-terminal-exec", ()),
        ("foot", ("-e",)),
        ("ghostty", ("-e",)),
        ("alacritty", ("-e",)),
        ("x-terminal-emulator", ("-e",)),
        ("kitty", ()),
    ):
        if terminal := shutil.which(program):
            subprocess.Popen([terminal, *args, executable], start_new_session=True)
            return
    raise DBusError("org.freedesktop.DBus.Error.Failed", "No supported terminal launcher found")


class Item(ServiceInterface):
    """A tray entry that opens the terminal library and supports secondary-click quit."""

    def __init__(self, stopped: asyncio.Event):
        super().__init__("org.kde.StatusNotifierItem")
        self.stopped = stopped
        self.pixmaps = _pixmaps()

    @dbus_property(access=PropertyAccess.READ)
    def Id(self) -> "s":  # noqa: N802
        """Return the application identifier."""
        return MENUBAR_ICON_NAME

    @dbus_property(access=PropertyAccess.READ)
    def Category(self) -> "s":  # noqa: N802
        """Classify this tray companion as an application status item."""
        return "ApplicationStatus"

    @dbus_property(access=PropertyAccess.READ)
    def Title(self) -> "s":  # noqa: N802
        """Expose an accessible title for the tray host."""
        return "ClangorVisualisMachina"

    @dbus_property(access=PropertyAccess.READ)
    def Status(self) -> "s":  # noqa: N802
        """Tell the host to display the item."""
        return "Active"

    @dbus_property(access=PropertyAccess.READ)
    def IconName(self) -> "s":  # noqa: N802
        """Prefer the installed hicolor icon."""
        return MENUBAR_ICON_NAME

    @dbus_property(access=PropertyAccess.READ)
    def IconPixmap(self) -> "a(iiay)":  # noqa: N802
        """Supply exact packaged pixels to hosts without the installed theme."""
        return self.pixmaps

    @dbus_property(access=PropertyAccess.READ)
    def ItemIsMenu(self) -> "b":  # noqa: N802
        """A primary click opens the library directly."""
        return False

    @method()
    def Activate(self, x: "i", y: "i"):  # noqa: N802
        """Launch CVM in a terminal."""
        _launch()

    @method()
    def SecondaryActivate(self, x: "i", y: "i"):  # noqa: N802
        """Stop the companion and remove the item from the bar."""
        self.stopped.set()


async def _call(bus: MessageBus, message: Message) -> list:
    reply = await bus.call(message)
    if reply is None or reply.message_type == MessageType.ERROR:
        explanation = reply.body[0] if reply and reply.body else "no reply"
        raise TrayError(f"StatusNotifierWatcher unavailable: {explanation}")
    return reply.body


async def _watcher_property(bus: MessageBus, name: str):
    [value] = await _call(
        bus,
        Message(
            destination=_WATCHER,
            path=_WATCHER_PATH,
            interface=_PROPERTIES,
            member="Get",
            signature="ss",
            body=[_WATCHER, name],
        ),
    )
    return value.value


async def _run_watcher(bus: MessageBus, stopped: asyncio.Event) -> None:
    """Register again whenever the bar's watcher obtains a new bus owner."""
    name, path = "org.freedesktop.DBus", "/org/freedesktop/DBus"
    introspection = await bus.introspect(name, path)
    controller = bus.get_proxy_object(name, path, introspection).get_interface(name)
    changed = asyncio.Event()

    def owner_changed(service, previous, current):
        if service == _WATCHER and current:
            changed.set()

    controller.on_name_owner_changed(owner_changed)
    changed.set()

    async def wake_on_stop():
        await stopped.wait()
        changed.set()

    stopping = asyncio.create_task(wake_on_stop())
    try:
        while not stopped.is_set():
            await changed.wait()
            changed.clear()
            if stopped.is_set() or not await controller.call_name_has_owner(_WATCHER):
                continue
            try:
                await _call(
                    bus,
                    Message(
                        destination=_WATCHER,
                        path=_WATCHER_PATH,
                        interface=_WATCHER,
                        member="RegisterStatusNotifierItem",
                        signature="s",
                        body=[_NAME],
                    ),
                )
            except TrayError:
                # A bar may vanish between the owner lookup and registration.
                if await controller.call_name_has_owner(_WATCHER):
                    raise
    finally:
        stopping.cancel()
        controller.off_name_owner_changed(owner_changed)


async def run() -> None:
    """Register on the session bus and stay live until stopped."""
    if not os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        raise TrayError("start the tray companion inside a desktop session")
    bus = await MessageBus().connect()
    try:
        claim = await bus.request_name(_NAME, NameFlag.DO_NOT_QUEUE)
        if claim != RequestNameReply.PRIMARY_OWNER:
            raise TrayError("the CVM tray companion is already running")
        stopped = asyncio.Event()
        bus.export(_ITEM_PATH, Item(stopped))
        await _run_watcher(bus, stopped)
        await bus.release_name(_NAME)
    finally:
        bus.disconnect()


async def status() -> str:
    """Check that the watcher registered CVM and an active tray host exists."""
    if not os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        raise TrayError("no desktop session bus")
    bus = await MessageBus().connect()
    try:
        items = await _watcher_property(bus, "RegisteredStatusNotifierItems")
        if not any(item in {_NAME, _NAME + _ITEM_PATH} for item in items):
            raise TrayError("CVM's tray item is not registered; run cvm menubar tray")
        if not await _watcher_property(bus, "IsStatusNotifierHostRegistered"):
            raise TrayError("CVM is registered; enable a tray host in your desktop bar")
        return "CVM tray item registered with an active StatusNotifier host"
    finally:
        bus.disconnect()
