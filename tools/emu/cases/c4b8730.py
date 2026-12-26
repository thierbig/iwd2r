"""0x4B8730 CGameEffect::sub_4B8730(this, CGameSprite*).

An item leaves its slot for good; the owner of a creature in control tells the
others; a weapon in use is replaced by the best one.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B8730, 'CGameEffect', name='sub_4B8730',
              sig='SAXPAVCGameSprite@@H@Z', returns='void', convention='cdecl', args=1)


def tune(m, inp, addrs):
    """The item in slot 12."""
    import struct
    if inp['item']:
        m.uc.mem_write(m.pobj + 0x4AD8 + 4 * 12, struct.pack('<I', m.source))


build = t.builder(CASE, tune)

SETS = t.control({
    f'item{i}-weapon{w}-session{q}': {'eff': {}, 'spr': {}, 'item': i, 'args': [('slot', 12)], 'sraw': {0x4BA4: (1, w)},
                                      'game': {'session': q}}
    for i in (0, 1) for w in (12, 10) for q in (0, 1)
})
