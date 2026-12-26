"""0x443350 CGameSpriteSpellList::CGameSpriteSpellList, see list_rows.py.

An empty spell list with its three counters at zero.
"""
import list_rows as r

CASE = r.case(0x443350, 'CGameSpriteSpellList::CGameSpriteSpellList')
build = r.build_spells

SETS = {'one': {'lists': 1}}
