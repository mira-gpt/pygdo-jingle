from pathlib import Path

from gdo.base.Application import Application
from gdo.base.Method import Method
from gdo.base.Trans import t
from gdo.jingle.Hotkeys import SLOTS, jingle_files


class status(Method):
    def gdo_user_permission(self):
        return 'owner'

    def gdo_execute(self):
        directory = Path(Application.files_path('jingles/'))
        slots = []
        try:
            for slot in SLOTS:
                files = jingle_files(directory, slot)
                if not files:
                    label = t('msg_jingle_unassigned')
                elif len(files) > 1:
                    label = t('msg_jingle_ambiguous')
                else:
                    label = files[0].name
                slots.append(f'F{slot}: {label}')
        except OSError:
            return self.err('err_jingle_catalog')
        return self.reply('msg_jingle_slots', (', '.join(slots),))
