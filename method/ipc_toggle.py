from pathlib import Path

from gdo.base.Application import Application
from gdo.base.Logger import Logger
from gdo.base.Method import Method
from gdo.core.GDT_String import GDT_String
from gdo.core.GDT_UInt import GDT_UInt
from gdo.core.GDT_UserType import GDT_UserType


class ipc_toggle(Method):
    @classmethod
    def gdo_trigger(cls):
        return ''

    def gdo_user_type(self):
        return GDT_UserType.SYSTEM

    def gdo_parameters(self):
        return [GDT_UInt('slot').min(5).max(12).not_null().positional(),
                GDT_String('key').ascii().maxlen(64).not_null().positional()]

    async def gdo_execute(self):
        if Application.IS_DOG:
            slot, key = self.param_value('slot'), self.param_val('key')
            try:
                await self.gdo_module().hotkeys.toggle(
                    slot, Path(Application.files_path('jingles/')), None if key == '-' else key)
            except (OSError, ValueError) as error:
                Logger.warning(f'F{slot} jingle: {error}')
        return self.empty()
