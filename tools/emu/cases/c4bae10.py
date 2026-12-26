"""0x4BAE10 CGameEffectNon_CumulativeDrawUponHolyMight::ApplyEffect(this, CGameSprite*).

Strength, constitution and dexterity take the amount through the best-bonus rule,
once: text 14125, spell state, icon 59, colour glow.  m_done is 0 on entry.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BAE10, 'CGameEffectNon_CumulativeDrawUponHolyMight')
build = t.builder(CASE)

SETS = {
    f'{n}-best{b}': {**s, 'spr': {**s['spr'], ('derived', 0x128, 4): b, ('derived', 0x12C, 4): 3 - b,
                                  ('derived', 0x130, 4): b + 2}}
    for b in (0, 3, -2) for n, s in t.grid(flags=(0,), amounts=(1, 4, -5), durations=(1,), eff=dict(m_done=0)).items()
}
