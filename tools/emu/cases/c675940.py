"""0x675940 CScreenStore::UpdateBuySpellPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 42 of the 87
basic blocks of the original.
No set reaches the assertions at 0x675A4F, 0x675A71, 0x675AC5, 0x675D32,
0x675D5A, 0x675D7F, 0x675DE3. No set reaches 0x675B3C (CResRef::CResRef),
0x675B55 (CResRef::operator=), 0x675B6C, 0x675B8A (CSpell::Demand), 0x675B98
(CScreenStore::CheckSpellUsable), 0x675BA8 (CUIControlButton::SetValid),
0x675BB2 (CSpell::GetGenericName), 0x675BBB (CBaldurEngine::FetchString),
0x675BC6, 0x675BE3, 0x675BF4, 0x675C0F, 0x675C16, 0x675C2A and 17 further
blocks.
"""
import world

CASE = world.case(0x675940, 1331, 'CScreenStore', 'CScreenStore::UpdateBuySpellPanel')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
