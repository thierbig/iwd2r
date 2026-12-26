"""0x55ED20 IcewindCGameEffectSavingThrowChange::ApplyEffect(this, CGameSprite*).

Flags 0 adds, 1 sets, 2 takes a percentage; the three bodies run for real.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x55ED20, 'IcewindCGameEffectSavingThrowChange')
build = t.builder(CASE)

SETS = {
    f'{n}-save{v}': {**s, 'spr': {**s['spr'], **{('base', 0x4A + i, 1): v + i for i in range(3)}}}
    for v in (0, 7, 39, -40, 120)
    for n, s in t.grid(flags=(0, 1, 2, 3), amounts=(5, -20, 300), secondary=(1,), state=('clear',)).items()
}
