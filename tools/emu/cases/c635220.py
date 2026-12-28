"""0x635220 CUIControlPortraitInventory::OnLButtonDoubleClick, in a made-up world (tools/emu/world.py).

6 sets: 4 found by the search in that module and 2 written by hand. The
search sets reach 5 of the 8 basic blocks of the original (0x635220, both
arms of the field_666 test, the return behind the OnLButtonClick call).

The original inlines CUIControlPortraitGeneral::OnLButtonDoubleClick
(0x779CF0; ours calls it, NOTE: Uninline), so a search set never has the
map for active engine. The hand sets make the map the active engine
(chitin.pActiveEngine is the map object) and reach the three blocks that
were never turned:

* map-selected: the map's selection (2) is below the party's size (5), so
  CBaldurEngine::GetSelectedCharacter (0x427930, runs for real on both
  sides) answers 2 and CScreenMap::OnPortraitLDblClick gets it (0x63525E).
* map-reset: the selection is past the party's end (no character): the
  getter resets the map's m_nSelectedCharacter (+0x28) to 0 before it
  answers, and the call gets 0.

Together the sets reach 8 of the 8 basic blocks.
"""
import world

CASE = world.case(0x635220, 76, 'CUIControlPortraitInventory', 'CUIControlPortraitInventory::OnLButtonDoubleClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 5},
    'map-selected': {'seed': 0, 'set': {
        'this.field_666': 0,
        'chitin.pActiveEngine': '&chitin.m_pEngineMap:CScreenMap',
        'chitin.m_pEngineMap.m_nSelectedCharacter': 2,
        'chitin.m_pObjectGame.m_nCharacters': 5,
    }},
    'map-reset': {'seed': 0, 'set': {
        'this.field_666': 0,
        'chitin.pActiveEngine': '&chitin.m_pEngineMap:CScreenMap',
        'chitin.m_pEngineMap.m_nSelectedCharacter': 2,
        'chitin.m_pObjectGame.m_nCharacters': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
