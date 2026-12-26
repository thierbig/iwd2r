"""0x4B8580 CGameEffectDestroyWeapon::ApplyEffect(this, CGameSprite*).

The first item with the resref goes; a selected one leaves the fist selected
(0x4B8603), and the best melee weapon is taken up when a weapon slot was hit.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B8580, 'CGameEffectDestroyWeapon')


def tune(m, inp, addrs):
    """One item in the slot: its vtable and, at +0xC, its resref."""
    import struct
    if inp['slot'] is not None:
        m.uc.mem_write(m.source + 0xC, b'WAX01'.ljust(8, b'\0'))
        m.uc.mem_write(m.pobj + 0x4AD8 + 4 * inp['slot'], struct.pack('<I', m.source))


build = t.builder(CASE, tune)

SETS = t.control({
    f'slot{i}-weapon{w}-{r.decode()}-session{q}': {'eff': dict(m_done=7), 'spr': {}, 'res': r, 'slot': i,
                                                  'sraw': {0x4BA4: (1, w)}, 'game': {'session': q}}
    for i in (None, 0, 9, 10, 41, 42, 43, 49, 50) for w in (43, 10, 42) for r in (b'WAX01', b'WAX02') for q in (0, 1)
})
