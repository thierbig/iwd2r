"""0x4A4B00 CGameEffect::GetItemEffect(this, CGameSprite*).

The effect written back as an item effect: the duration type takes the two flags,
the dice are the levels unless the effect uses dice.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4A4B00, 'CGameEffect', name='GetItemEffect', sig='QAEPAUItem_effect_st@@XZ', sprite=False)
build = t.builder(CASE)

SETS = {
    f'flags{f}-dice{u}': {'eff': dict(m_effectAmount=5, m_dwFlags=9, m_durationType=0x1000, m_duration=77, m_special=3,
                                      m_spellLevel=4, m_effectID=0x10019),
                          'spr': {}, 'res': b'SPWI712', 'ret': {'UsesDice': u},
                          'raw': {0x10: (4, 0x102), 0x28: (2, 0x164), 0x2A: (2, 0x203), 0x34: (4, 6), 0x38: (4, 8),
                                  0x3C: (4, 16), 0x40: (4, -3), 0x50: (4, 7), 0x54: (4, 11), 0x9C: (4, f)}}
    for f in (0, 1, 2, 3, 7) for u in (0, 1)
}
