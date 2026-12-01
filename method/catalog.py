from pathlib import Path

from gdo.base.Application import Application
from gdo.base.Method import Method
from gdo.core.GDT_UInt import GDT_UInt
from gdo.jingle.Hotkeys import SLOTS, jingle_files


class catalog(Method):
    PAGE_SIZE = 5

    def gdo_user_permission(self):
        return 'owner'

    def gdo_parameters(self):
        return [GDT_UInt('page').min(1).initial('1').positional()]

    def gdo_execute(self):
        page = self.param_value('page') or 1
        directory = Path(Application.files_path('jingles/'))
        keys = []
        try:
            for slot in SLOTS:
                files = jingle_files(directory, slot)
                if len(files) == 1:
                    keys.append(f'F{slot}: {files[0].name}')
        except OSError:
            return self.err('err_jingle_catalog')
        if not keys:
            return self.reply('msg_jingle_catalog_empty')

        total_pages = (len(keys) + self.PAGE_SIZE - 1) // self.PAGE_SIZE
        if page > total_pages:
            return self.err('err_jingle_catalog_page', (total_pages,))
        offset = (page - 1) * self.PAGE_SIZE
        return self.reply('msg_jingle_catalog_page', (page, total_pages, ', '.join(keys[offset:offset + self.PAGE_SIZE])))
