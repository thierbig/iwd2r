"""0x4ADD10 CGameEffectDEX::ApplyEffect(this, CGameSprite*).

As the other ability scores, and flags 3 is Cat's Grace: below 20 it adds the
amount (a fresh 1d4 when that is 0), up to 20, with text, icon 75 and its spell
state.  m_done is 0 on entry, as for every effect still in a list: the original
clears it again there (0x4ADFBD).

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4ADD10, 'CGameEffectDEX')
build = t.builder(CASE)

SETS = {
    **t.scores(base=0x261, best=0x12C, eff=dict(m_done=0)),
    **{f'{n}-dex{v}': {**s, 'spr': {**s['spr'], ('derived', 0x5A, 2): v}}
       for v in (12, 19, 20, -3) for n, s in t.grid(flags=(3,), amounts=(0, 2, 7), eff=dict(m_done=0)).items()},
}
