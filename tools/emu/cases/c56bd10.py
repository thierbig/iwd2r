"""0x56BD10 IcewindCGameEffectFeatRapidShot::ApplyEffect(this, CGameSprite*).

Without the feat nothing; a rank sets its state, rank 0 ends the effect, with feedback.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x56BD10, 'IcewindCGameEffectFeatRapidShot')
build = t.builder(CASE)

SETS = {
    f'{n}-feat{h}-rank{r}': {**s, 'ret': {'HasFeat': h, 'FeatRank': r}}
    for h, r in ((0, 1), (1, 0), (1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, -1))
    for n, s in t.grid(flags=(0,), amounts=(5,), durations=(1,), state=('clear', 'full')).items()
}
