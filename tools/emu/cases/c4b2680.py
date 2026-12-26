"""0x4B2680 CGameEffectStun::sub_4B2680(this, CGameSprite*).

Power word stun: 4d4, 2d4 or 1d4 rounds for up to 50, 100, 150 hit points
(the rolls take the creature's luck), above that immune.  The stun itself is
made by IcewindMisc and gets flag 2, the source resref and the caster level.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B2680, 'CGameEffectStun', name='sub_4B2680', sig='QAEHPAVCGameSprite@@@Z')
build = t.builder(CASE)

SETS = {
    f'{n}-hp{h}-share{r}': {**s, 'res': b'SPWI712', 'spr': {**s['spr'], ('base', 0x1C, 2): h}, 'ret': {'GetShare': r}}
    for h in (1, 50, 51, 100, 101, 150, 151, -5) for r in (0, 1)
    for n, s in t.grid(flags=(2,), amounts=(5,), durations=(1,), secondary=(1,), state=('clear',)).items()
}
