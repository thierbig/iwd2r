"""0x56B680 IcewindCGameEffectLowerResistance::ApplyEffect(this, CGameSprite*).

Text 16967; once: a spell state and twice the caster level off the magic resistance, held to 0..50.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x56B680, 'IcewindCGameEffectLowerResistance')
RES = 0x2A              # m_nResistMagic in the derived stats
build = t.builder(CASE)

SETS = {
    f'{n}-lev{v}-res{r}': {**s, 'eff': {**s['eff'], 'm_casterLevel': v}, 'spr': {**s['spr'], ('derived', RES, 2): r}}
    for v in (0, 5, 30, 200) for r in (0, 15, 50, 90) for n, s in t.grid(amounts=(5,), durations=(1,)).items()
}
