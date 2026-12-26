"""0x4A3270 CGameEffect::CheckExpiration(this, CGameSprite*).

Duration types 6, 7, 8 and 0x1000 expire at m_duration, 0 asserts, the others never do.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4A3270, 'CGameEffect', name='CheckExpiration', sig='QAEHXZ', args=(), sprite=False)
build = t.builder(CASE)

SETS = {
    f'type{d:x}-now{g}': {'eff': dict(m_durationType=d, m_duration=9000), 'spr': {}, 'game': {'time': g}}
    for d in (*range(12), 0xFFF, 0x1000, 0x1001, 0xFFFFFFFF) for g in (0, 8999, 9000, 9001, 0xFFFFFFFF)
}
