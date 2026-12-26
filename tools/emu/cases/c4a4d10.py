"""0x4A4D10 CGameEffect::DisplayStringRef(this, CGameSprite*).

The string, when effect texts are on and neither a game nor an area is loading.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4A4D10, 'CGameEffect', name='DisplayStringRef',
              sig='QAEXPAVCGameSprite@@I@Z', returns='void', args=1)
build = t.builder(CASE)

SETS = {
    f'opt{o:x}-game{g}-area{a}-ref{r}': {'eff': {}, 'spr': {('base', 0x26, 1): 7}, 'args': [('str', r)],
                                       'game': {'text_level': o, 'in_load_game': g, 'in_load_area': a}}
    for o in (8, 0xF7, 0xFF) for g in (0, 1, 2) for a in (0, 1, 2) for r in (14668, -1)
}
