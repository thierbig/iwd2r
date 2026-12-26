"""0x4B9010 CGameEffectDestroyItem::ApplyEffect(this, CGameSprite*).

The first item with the resref goes.  The buttons of a selected creature are not
part of this case (GetSelectedCharacter names another one).

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B9010, 'CGameEffectDestroyItem')


def tune(m, inp, addrs):
    """One item in the slot: its vtable and, at +0xC, its resref."""
    import struct
    if inp['slot'] is not None:
        m.uc.mem_write(m.source + 0xC, b'WAX01'.ljust(8, b'\0'))
        m.uc.mem_write(m.pobj + 0x4AD8 + 4 * inp['slot'], struct.pack('<I', m.source))


build = t.builder(CASE, tune)

SETS = {
    f'slot{i}-{r.decode()}': {'eff': dict(m_done=7), 'spr': {}, 'res': r, 'slot': i, 'ret': {'GetSelectedCharacter': 2}}
    for i in (None, 0, 14, 15, 16, 17, 18, 49, 50) for r in (b'WAX01', b'WAX02', b'')
}
