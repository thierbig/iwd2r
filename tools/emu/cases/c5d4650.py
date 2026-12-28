"""0x5D4650 CScreenChapter::StartText, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 20 of the 23
basic blocks of the original.
'pgame-null' fires the pGame assertion at 0x5d466a (chitin's
m_pObjectGame planted to 0; ours takes the out-of-line GetObjectGame,
which reads the same member, and fires its UTIL_ASSERT at line 1406).
The three remaining misses are the add esp,0x10 tails just after the
three UtilAssert calls 0x780c00 (0x5d467f behind the pGame assert,
0x5d4725 behind m_pTextList==NULL line 1440, 0x5d475d behind
m_pTextList!=NULL line 1443): UtilAssert never returns, so no input
reaches them.
"""
import world

CASE = world.case(0x5D4650, 333, 'CScreenChapter', 'CScreenChapter::StartText')

SETS = {
    'draw-0': {'seed': 299, 'set': {'this.m_pTextList': 0, 'chitin.m_pObjectGame.m_nCharacters': 0}},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0, 'set': {'this.m_pTextList': 0}},
    'draw-3': {'seed': 299, 'set': {
        'this.m_pTextList': 0,
        'chitin.m_pObjectGame.m_nCharacters': 0,
        'GetChapterText#0.ret': 0,
    }},
    'draw-4': {'seed': 299, 'set': {
        'this.m_pTextList': 0,
        'GetShare#0.ret': 5,
        'chitin.m_pObjectGame.m_nCharacters': 0,
    }},
    'draw-5': {'seed': 299, 'set': {
        'this.m_pTextList': 0,
        'GetShare#0.ret': 5,
        'chitin.m_pObjectGame.m_nCharacters': 0,
        'GetChapterText#0.ret.0xc': 1,
    }},
    'pgame-null': {'seed': 3, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
