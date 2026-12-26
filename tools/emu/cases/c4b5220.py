"""0x4B5220 CGameEffectDamageMod::ApplyEffect(this, CGameSprite*).

Flags 0 adds to the damage bonus, held to -20..20; 1 to 10 add to one damage
type's modifier.  m_done is 0 on entry, as for every effect still in a list.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B5220, 'CGameEffectDamageMod')
BONUS = 0x86            # m_nDamageBonus in the derived stats
build = t.builder(CASE)

SETS = {
    f'{n}-now{v}': {**s, 'spr': {**s['spr'], ('derived', BONUS, 2): v}}
    for v in (0, 18, -18)
    for n, s in t.grid(flags=tuple(range(12)), amounts=(5, -20, 300), durations=(1,), secondary=(1,), state=('clear',),
                       eff=dict(m_done=0)).items()
}
