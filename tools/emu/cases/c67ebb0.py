"""0x67EBB0 CUIControlButtonStoreBarDone::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 10 of the 11
basic blocks of the original.
draw-4 plants chitin.m_pEngineStore = 0 so the 0x67ebc1 block (the
pStore != NULL assert, id 0x2567 = InfScreenStore.cpp line 9575) runs
on both sides and ends EQUAL(assert).
No set reaches 0x67EBD6: it is only the add esp,0x10 continuation
behind the noreturn CUtil::UtilAssert 0x780c00, so nothing that falls
out of the assert can reach it.
"""
import world

CASE = world.case(0x67EBB0, 137, 'CUIControlButtonStoreBarDone', 'CUIControlButtonStoreBarDone::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 864},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 21, 'set': {
        'chitin.m_pEngineStore': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
