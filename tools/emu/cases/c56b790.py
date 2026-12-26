"""0x56B790 IcewindCGameEffectFeatPowerAttack::ApplyEffect(this, CGameSprite*).

Without the feat nothing.  The chosen rank sets one of five states; a rank turns
the rival feat off, with feedback for both - the rank is an argument of the
message that turns this feat on (0x56B8C6).  Rank 0 ends the effect.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x56B790, 'IcewindCGameEffectFeatPowerAttack')
build = t.builder(CASE)

SETS = {
    f'{n}-feat{h}-rank{r}': {**s, 'ret': {'HasFeat': h, 'FeatRank': r}}
    for h, r in ((0, 1), (1, 0), (1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, -1))
    for n, s in t.grid(flags=(0,), amounts=(5,), durations=(1,), state=('clear', 'full')).items()
}
