"""0x4C0990 CGameEffectList::RemoveAllEffectsIgnoreMoreThenPermanent, see
list_rows.py.

Effects are (caster level, flags); the roll is compared with the level
difference, `keep` is the place in the list that stays.
"""
import list_rows as r

CASE = r.case(0x4C0990, 'CGameEffectList::RemoveAllEffectsIgnoreMoreThenPermanent')
build = r.build_remove

FOUR = ((1, 1), (10, 0), (20, 3), (30, 2))
SETS = {
    'empty': {'effects': ()},
    'all': {'effects': FOUR},
    'keep-first': {'effects': FOUR, 'keep': 0},
    'keep-last': {'effects': FOUR, 'keep': 3},
    'dispellable': {'effects': FOUR, 'dispellable': 1},
    'levels': {'effects': FOUR, 'levels': 1, 'roll': 50, 'dispel': 10},
    'levels-equal': {'effects': ((10, 0), (9, 0), (11, 0)), 'levels': 1, 'roll': 50, 'dispel': 10},
    'levels-low-caster': {'effects': ((0, 0), (1, 0), (2, 0)), 'levels': 1, 'roll': 0, 'dispel': 12},
    'levels-high-roll': {'effects': FOUR, 'levels': 1, 'roll': 255, 'dispel': 1},
    'levels-and-dispellable': {'effects': FOUR, 'levels': 1, 'dispellable': 1, 'roll': 60, 'dispel': 5, 'keep': 1},
}
