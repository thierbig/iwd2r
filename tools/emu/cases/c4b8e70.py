"""0x4B8E70 CGameEffectReplaceItem::ApplyEffect(this, CGameSprite*).

The new item takes the slot of the amount; the old one is unequipped and
deleted; a limited effect adds a Destroy Item for the time that is left.  The
Destroy Item's resref is not compared: the original leaves it unset.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B8E70, 'CGameEffectReplaceItem')


def tune(m, inp, addrs):
    """The slot's old item, an object with a vtable of its own."""
    import struct
    if inp['old']:
        m.uc.mem_write(m.pobj + 0x4AD8 + 4 * inp['eff']['m_effectAmount'], struct.pack('<I', m.source))


build = t.builder(CASE, tune)

SETS = {
    f'{n}-old{o}': {**s, 'old': o}
    for o in (0, 1) for n, s in t.grid(amounts=(5, 9), durations=(0, 1, 3), state=('clear',)).items()
}
