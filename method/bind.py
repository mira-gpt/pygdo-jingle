from pathlib import Path

from gdo.base.Application import Application
from gdo.base.Method import Method
from gdo.core.GDT_String import GDT_String
from gdo.core.GDT_UInt import GDT_UInt
from gdo.jingle.Hotkeys import jingle_path


class bind(Method):
    def gdo_user_permission(self):
        return 'owner'

    def gdo_parameters(self):
        return [GDT_UInt('slot').min(5).max(12).not_null().positional(),
                GDT_String('key').ascii().maxlen(64).positional()]

    async def gdo_execute(self):
        slot = self.param_value('slot')
        key = self.param_val('key') or ''
        if key:
            try:
                jingle_path(Path(Application.files_path('jingles/')), key)
            except (OSError, ValueError) as error:
                return self.err('err_jingle_hotkey', (str(error),))
        await self.gdo_module().save_config_val(f'jingle_f{slot}', key)
        return self.reply('msg_jingle_binding', (slot, key or '—'))
