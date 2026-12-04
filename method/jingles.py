from pathlib import Path

from gdo.base.Application import Application
from gdo.base.IPC import IPC
from gdo.base.Method import Method
from gdo.base.Trans import t
from gdo.jingle.Hotkeys import SLOTS, jingle_files


class jingles(Method):
    @classmethod
    def gdo_trigger(cls):
        return 'jingles'

    def gdo_user_permission(self):
        return 'owner'

    def gdo_execute(self):
        directory = Path(Application.files_path('jingles/'))
        assigned = []
        try:
            for slot in SLOTS:
                files = jingle_files(directory, slot)
                if files:
                    label = files[0].name if len(files) == 1 else t('msg_jingle_ambiguous')
                    assigned.append(f"N_{slot.removeprefix('NUM_')}) {label}")
        except OSError:
            return self.err('err_jingle_catalog')
        if Application.db().is_in_transaction():
            Application.defer_after_commit(IPC.send_to_dog, 'jingle.ipc_reload', [])
        else:
            IPC.send_to_dog('jingle.ipc_reload', [])
        return self.reply('msg_jingle_reload', (' | '.join(assigned) or t('msg_jingle_catalog_empty'),))
