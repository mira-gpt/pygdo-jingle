from __future__ import annotations

from pathlib import Path

from gdo.base.Application import Application
from gdo.base.GDO_Module import GDO_Module
from gdo.base.GDO import GDO
from gdo.base.GDT import GDT
from gdo.jingle.Hotkeys import Hotkeys, SLOTS

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gdo.ui.GDT_Page import GDT_Page


class module_jingle(GDO_Module):

    def gdo_dependencies(self) -> list:
        return ['audio']

    def gdo_classes(self) -> list[type[GDO]]:
        return []

    async def gdo_install(self):
        directory = Path(Application.files_path('jingles/'))
        for slot in SLOTS:
            (directory / f'F{slot}').mkdir(parents=True, exist_ok=True)

    def gdo_user_config(self) -> list[GDT]:
        return []

    def gdo_user_settings(self) -> list[GDT]:
        return []

    def gdo_init(self):
        self.hotkeys = Hotkeys()

    def gdo_subscribe_events(self):
        Application.EVENTS.subscribe_once('bot_joined_server', self.warm_hotkeys)

    async def warm_hotkeys(self, _user):
        self.hotkeys.warm(Path(Application.files_path('jingles/')))

    def gdo_load_scripts(self, page: 'GDT_Page'):
        self.add_js('js/pygdo-jingle.js')
        self.add_css('css/pygdo-jingle.css')
