"""0x65F140 CUIControlScrollBarSaveGames::OnPageDown, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 14 of the 20
basic blocks of the original.
engine-null fires 0x65F153 (assert 0xd34, m_pEngineSave NULL);
pgame-null fires 0x65F218 (assert 0xca6, pGame NULL) — it needs the
scroll pins too, else top==newTop early-exits to 0x65F248.
The 6 missed are dead: 0x65F168/0x65F1D7/0x65F206/0x65F22E tails
behind noreturn assert 0x780C00; 0x65F1C2 re-checks the same
[chitin+0x1C7C] that passed non-null at 0x65F151 with nothing
writing between; 0x65F1F1 re-checks it again after UpdateScrollBar,
which does not null it.
"""
import world

CASE = world.case(0x65F140, 269, 'CUIControlScrollBarSaveGames', 'CUIControlScrollBarSaveGames::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 317},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'engine-null': {'seed': 0, 'set': {'chitin.m_pEngineSave': 0}},
    'pgame-null': {'seed': 0, 'set': {
        'arg0': 8,
        'chitin.m_pEngineSave.m_nTopGameSlot': 0,
        'chitin.m_pEngineSave.m_nNumGameSlots': 20,
        'chitin.m_pObjectGame': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
