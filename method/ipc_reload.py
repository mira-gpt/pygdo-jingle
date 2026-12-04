from pathlib import Path

from gdo.base.Application import Application
from gdo.base.Method import Method
from gdo.core.GDT_UserType import GDT_UserType


class ipc_reload(Method):
    @classmethod
    def gdo_trigger(cls):
        return ''

    def gdo_user_type(self):
        return GDT_UserType.SYSTEM

    async def gdo_execute(self):
        if Application.IS_DOG:
            hotkeys = self.gdo_module().hotkeys
            await hotkeys.clear_cache()
            hotkeys.warm(Path(Application.files_path('jingles/')))
        return self.empty()
