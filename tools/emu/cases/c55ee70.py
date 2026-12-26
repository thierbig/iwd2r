"""0x55EE70 IcewindCGameEffectSavingThrowChange::sub_55EE70(this, CGameSprite*).

Sets the three saves from the low byte of the amount, held to -40..40.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x55EE70, 'IcewindCGameEffectSavingThrowChange',
              name='sub_55EE70', sig='QAEXPAVCGameSprite@@@Z', returns='void')
build = t.builder(CASE)

SETS = {
    f'{n}-save{v}': {**s, 'spr': {**s['spr'], **{('base', 0x4A + i, 1): v + i for i in range(3)}}}
    for v in (0, 7, 39, -40, 120)
    for n, s in t.grid(flags=(0,), amounts=(5, 39, -20, 60, 300, 700), secondary=(1,), state=('clear',)).items()
}
