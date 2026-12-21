import os
import shutil
import subprocess
import sys
from textwrap import dedent

import pytest

from clangor_visualis_machina.menubar import install_menubar_shortcut


def test_packaged_shortcut_is_independent_of_checkout_variants(tmp_path):
    launcher = tmp_path / "bin" / "cvm"
    app_data = tmp_path / "data"
    desktop = install_menubar_shortcut(
        data_home=app_data,
        executable=launcher,
        root=tmp_path / "missing",
        platform="linux",
        refresh=False,
    )
    assert f"Exec={launcher} menubar tray\n" in desktop.read_text()
    assert "Terminal=false" in desktop.read_text()
    assert len(list((app_data / "icons").rglob("*.png"))) == 3


@pytest.mark.skipif(
    shutil.which("dbus-run-session") is None, reason="needs a private D-Bus session"
)
def test_status_notifier_registers_pixels_and_quits():
    script = dedent("""
        import asyncio
        from dbus_next.aio import MessageBus
        from dbus_next.constants import PropertyAccess
        from dbus_next.service import ServiceInterface, dbus_property, method
        from clangor_visualis_machina.menubar import tray

        class Watcher(ServiceInterface):
            def __init__(self):
                super().__init__("org.kde.StatusNotifierWatcher")
                self.registered = asyncio.Event()
                self.items = []

            @method()
            def RegisterStatusNotifierItem(self, service: "s"):
                self.items = [service + tray._ITEM_PATH]
                self.registered.set()

            @dbus_property(access=PropertyAccess.READ)
            def RegisteredStatusNotifierItems(self) -> "as":
                return self.items

            @dbus_property(access=PropertyAccess.READ)
            def IsStatusNotifierHostRegistered(self) -> "b":
                return True

        async def exercise():
            bus = await MessageBus().connect()
            watcher = Watcher()
            bus.export(tray._WATCHER_PATH, watcher)
            await bus.request_name(tray._WATCHER)
            task = asyncio.create_task(tray.run())
            await asyncio.wait_for(watcher.registered.wait(), 2)
            assert "active StatusNotifier host" in await tray.status()
            introspection = await bus.introspect(tray._NAME, tray._ITEM_PATH)
            obj = bus.get_proxy_object(tray._NAME, tray._ITEM_PATH, introspection)
            item = obj.get_interface("org.kde.StatusNotifierItem")
            assert await item.get_icon_name() == "clangor-visualis-machina-menubar-piano"
            for w, h, data in await item.get_icon_pixmap():
                assert len(data) == w * h * 4 and w in (18, 36, 54)
                assert any(data[::4])
            await bus.release_name(tray._WATCHER)
            bus.unexport(tray._WATCHER_PATH)
            replacement = Watcher()
            bus.export(tray._WATCHER_PATH, replacement)
            await bus.request_name(tray._WATCHER)
            await asyncio.wait_for(replacement.registered.wait(), 2)
            assert "active StatusNotifier host" in await tray.status()
            await item.call_secondary_activate(0, 0)
            await asyncio.wait_for(task, 2)
            bus.disconnect()

        asyncio.run(exercise())
    """)
    subprocess.run(
        ["dbus-run-session", "--", sys.executable, "-c", script],
        env=os.environ.copy(),
        check=True,
        timeout=12,
    )
