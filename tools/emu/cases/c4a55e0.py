"""0x4A55E0 CGameEffectBerserk::ApplyEffect(this, CGameSprite*).

Berserk with icon 4; flags 1 and 2 cannot be turned off and take up the best melee
weapon; 2 (blood rage) also gives eight immunities, +6 strength and +2
constitution at most, a faster walk and a red glow.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4A55E0, 'CGameEffectBerserk')
build = t.builder(CASE)

SETS = {
    f'{n}-best{b}-scale{v}': {**s, 'spr': {**s['spr'], ('bonus', 0x128, 4): b, ('bonus', 0x130, 4): b - 4,
                                          ('derived', 0x128, 4): 1, ('derived', 0x130, 4): -1},
                             'ret': {'GetMoveScale': v}}
    for b in (0, 5, 6, 9) for v in (0, 9) for n, s in t.grid(flags=(0, 1, 2, 3), amounts=(5,), durations=(1,)).items()
}
