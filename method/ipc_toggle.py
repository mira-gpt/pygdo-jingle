from pathlib import Path

from gdo.base.Application import Application
from gdo.base.Logger import Logger
from gdo.base.Method import Method
from gdo.core.GDT_UserType import GDT_UserType
from gdo.jingle.GDT_JingleSlot import GDT_JingleSlot


class ipc_toggle(Method):
    @classmethod
    def gdo_trigger(cls):
        return ''

    def gdo_user_type(self):
        return GDT_UserType.SYSTEM

    def gdo_parameters(self):
        return [GDT_JingleSlot()]

    async def gdo_execute(self):
        if Application.IS_DOG:
            slot = self.param_value('slot')
            try:
                await self.gdo_module().hotkeys.toggle(
                    slot, Path(Application.files_path('jingles/')))
            except (OSError, ValueError) as error:
                Logger.warning(f'{slot} jingle: {error}')
        return self.empty()
