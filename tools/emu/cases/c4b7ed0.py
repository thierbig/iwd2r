"""0x4B7ED0 CGameEffectPortrait::ApplyEffect(this, CGameSprite*).

Flags 0 replaces the small portrait, 1 the large one.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B7ED0, 'CGameEffectPortrait')
build = t.builder(CASE)

SETS = {
    f'{n}-{r.decode()}': {**s, 'res': r}
    for r in (b'NONE', b'MALE1XYZ')
    for n, s in t.grid(flags=(0, 1, 2), amounts=(5,), durations=(1,), secondary=(1,), state=('clear',)).items()
}
