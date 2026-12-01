from gdo.base.Application import Application
from gdo.base.IPC import IPC
from gdo.base.Method import Method
from gdo.core.GDT_UInt import GDT_UInt


class toggle(Method):
    def gdo_user_permission(self):
        return 'owner'

    def gdo_parameters(self):
        return [GDT_UInt('slot').min(5).max(12).not_null().positional()]

    def gdo_execute(self):
        slot = self.param_value('slot')
        key = self.gdo_module().get_config_val(f'jingle_f{slot}') or ''
        args = ('jingle.ipc_toggle', [str(slot), key or '-'])
        if Application.db().is_in_transaction():
            Application.defer_after_commit(IPC.send_to_dog, *args)
        else:
            IPC.send_to_dog(*args)
        return self.reply('msg_jingle_toggle', (slot,))
