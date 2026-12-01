from gdo.base.Method import Method
from gdo.core.GDT_String import GDT_String
from gdo.core.GDT_UInt import GDT_UInt


class bind(Method):
    def gdo_user_permission(self):
        return 'owner'

    def gdo_parameters(self):
        return [GDT_UInt('slot').min(5).max(12).not_null().positional(),
                GDT_String('key').ascii().maxlen(64).positional()]

    def gdo_execute(self):
        slot = self.param_value('slot')
        return self.reply('msg_jingle_folder_binding', (slot,))
