"""0x5AF770 CInfGame::RenderPortrait: draws one character's portrait.

From the listing 0x5af770..0x5af7ea.  A place past the party's size draws
nothing.  Otherwise the sprite is taken with the rendering thread's number
(1), again and again while it is held by others (answers 4 and 5, 0x5af79d);
only a missing sprite leaves the portrait out.
"""
import accessor
import engine_rows
from engine_rows import ids

CASE = engine_rows.case(
    'CInfGame::RenderPortrait', 0x5AF770,
    '?RenderPortrait@CInfGame@@QAEXIABVCPoint@@ABVCSize@@HHHABVCRect@@H@Z',
    objects={'this': 'CInfGame', 'sprite': 'CGameSprite', 'at': None, 'size': None, 'clip': None},
    size={'at': 8, 'size': 8, 'clip': 16},
    fields={**engine_rows.portraits(), 'array': ('this', 0x372C, ('m_cObjectArray',), 0),
            'party': ('this', 0x3846, ('m_nCharacters',), 2)},
    args=[(n, 'val') for n in ('id', 'where', 'how-big', 'pressed', 'reorder', 'marker', 'clipping',
                               'double')],
    callees=['GetShare', 'ReleaseShare',
             ('RenderPortrait', 'render', 'thiscall',
              ['addr', 'addr', 'u32', 'u32', 'u32', 'addr', 'u32'])],
    extra={'render': 0x704D40,
           'render_ours': ('map', '?RenderPortrait@CGameSprite@@QAEXABVCPoint@@ABVCSize@@HHHABVCRect@@H@Z')})
build = accessor.builder(CASE)


def ask(place, share=0, party=3):
    return {**ids('portrait', 100, 101, 102, 103, 104, 105), 'party': party, 'id': place, 'where': '&at',
            'how-big': '&size', 'pressed': 1, 'reorder': 2, 'marker': 3, 'clipping': '&clip', 'double': 4,
            'ret': {'GetShare': share}, 'out': {'GetShare': '&sprite'}}


SETS = {
    'first': ask(0),
    'third': ask(2),
    'past-the-party': ask(3),
    'sixth-of-six': ask(5, party=6),
    'held-once': ask(1, [4, 0]),
    'held-twice': ask(1, [5, 4, 0]),
    'gone': ask(1, 2),
    'held-then-gone': ask(1, [4, 1]),
    'empty-party': ask(0, party=0),
}
