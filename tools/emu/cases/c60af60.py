"""0x60AF60 CScreenCreateChar::ResetMemorizeDivineSpellsPanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 67 of the 109
basic blocks of the original.
"""
import world

CASE = world.case(0x60AF60, 1709, 'CScreenCreateChar', 'CScreenCreateChar::ResetMemorizeDivineSpellsPanel', real=('CGameSpriteGroupedSpellList::GetSpellsAtLevel', 'CGameSpriteSpells::GetSpellsAtLevel', 'CGameSpriteSpellList::Get', 'CGameSpriteSpells::Get'))

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 21},
    'draw-3': {'seed': 0, 'set': {'sub_7260B0#106.ret': 10}},
    # The clamp tail (0x60b4f4..0x60b53f) needs a NONEMPTY list from the
    # stubbed CGameSprite::GetSpellsAtLevel (0x724790, calls #0 at 0x60b4f4 and
    # #1 at 0x60b523): AddKnownDivineSpells (0x71E9F0) is stubbed and cannot
    # refill, so by default head==0 and the size arms never run.
    # size <= nMax -> second call -> head!=0 -> jne takes 0x60b533,
    # m_nExtraSpells = size.
    'clamp-size': {'seed': 1, 'set': {'GetSpellsAtLevel#0.ret.m_List.count': 2,
                                      'GetSpellsAtLevel#1.ret.m_List.count': 2,
                                      'GetMaxKnownSpells#0.ret': 5}},
    # size > nMax -> jb at 0x60b50a takes 0x60b53b, m_nExtraSpells stays nMax.
    'clamp-keep': {'seed': 21, 'set': {'GetSpellsAtLevel#0.ret.m_List.count': 2,
                                       'GetSpellsAtLevel#1.ret.m_List.count': 2,
                                       'GetMaxKnownSpells#0.ret': 1}},
    # size <= nMax but the SECOND call returns empty -> 0x60b52f zeroes esi,
    # m_nExtraSpells = 0.
    'clamp-empty': {'seed': 0, 'set': {'GetSpellsAtLevel#0.ret.m_List.count': 2,
                                       'GetSpellsAtLevel#1.ret.m_List.count': 0,
                                       'GetMaxKnownSpells#0.ret': 5}},
    # Button loop: GetControl#0 (first of esi 2..13) returning NULL fires the
    # UTIL_ASSERT(pControl != NULL) arm at 0x60b55a (ours line 2724).
    'button-null': {'seed': 1, 'set': {'GetControl#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
