from gdo.core.GDT_Enum import GDT_Enum
from gdo.jingle.Hotkeys import SLOTS


class GDT_JingleSlot(GDT_Enum):
    def __init__(self):
        super().__init__('slot')
        self.choices({slot.removeprefix('NUM_'): slot for slot in SLOTS}).not_null().positional()

    def to_value(self, val: str | None) -> str | None:
        if val is None:
            return None
        return self.init_choices().get(val.upper().removeprefix('NUM_'))
