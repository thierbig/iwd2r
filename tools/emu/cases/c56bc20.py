"""0x56BC20 IcewindCGameEffectFeatHamstring::ApplyEffect(this, CGameSprite*).

Without the feat nothing; a rank sets its state and turns Arterial Strike off, with feedback.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x56BC20, 'IcewindCGameEffectFeatHamstring')
build = t.builder(CASE)

SETS = {
    f'{n}-feat{h}-rank{r}': {**s, 'ret': {'HasFeat': h, 'FeatRank': r}}
    for h, r in ((0, 1), (1, 0), (1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, -1))
    for n, s in t.grid(flags=(0,), amounts=(5,), durations=(1,), state=('clear', 'full')).items()
}
