"""0x4BE1D0 CGameEffectResistanceToPoison::ApplyEffect(this, CGameSprite*).

Flags 0 raises the resistance to the amount, 1 adds; held to 0..100.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BE1D0, 'CGameEffectResistanceToPoison')
RES = 0xBA           # m_nResistPoison in the derived stats
build = t.builder(CASE)

SETS = {
    f'{n}-now{v}': {**s, 'spr': {**s['spr'], ('derived', RES, 2): v}}
    for v in (0, 50, 99, 100, 120, -10)
    for n, s in t.grid(flags=(0, 1, 2), amounts=(5, 101, 300, -20, -200), durations=(1,), secondary=(1,), state=('clear',)).items()
}
