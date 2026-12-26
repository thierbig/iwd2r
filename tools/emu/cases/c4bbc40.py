"""0x4BBC40 CGameEffectDisplayString::ApplyEffect(this, CGameSprite*).

The string in the amount, unless it is -1 or effect texts are off.  Unlike the
common helper (0x4A5120) it does not ask whether a game or an area is loading.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BBC40, 'CGameEffectDisplayString')
build = t.builder(CASE)

SETS = {
    f'{n}-opt{o:x}-game{g}-area{a}': {**s, 'game': {'text_level': o, 'in_load_game': g, 'in_load_area': a}}
    for o, g, a in ((8, 0, 0), (0xF7, 0, 0), (8, 1, 0), (8, 0, 1), (0xFF, 1, 1))
    for n, s in t.grid(flags=(0,), amounts=(14668, -1), durations=(1,), secondary=(1,), state=('clear',)).items()
}
