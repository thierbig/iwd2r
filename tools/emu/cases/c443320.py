"""0x443320 CGameSpriteGroupedSpellList::CGameSpriteGroupedSpellList, see list_rows.py.

Nine empty lists and the highest level.
"""
import list_rows as r

CASE = r.case(0x443320, 'CGameSpriteGroupedSpellList::CGameSpriteGroupedSpellList')
build = r.build_spells

SETS = {'nine': {'lists': 9}}
