"""0x6201E0 CUIControlButtonCharGenCancel::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module plus one planted here; they
reach 4 of the 5 basic blocks of the original. pcreate-null plants
chitin.m_pEngineCreateChar = 0 so the pCreateChar != NULL assert
0x6201F0 fires both sides (exe push 0x3D26 = 15654 matches ours'
comment; plain seeds keep it non-NULL so the assert leader was
fallthrough-only, never a TB start). 0x620205 is the dead add esp,0x10
behind the noreturn UtilAssert 0x780C00 - structurally dark.
Side-by-side clean: [0x8CF6DC]+0x1C64 fetch, assert, OnMainCancelButtonClick
0x6175A0, pop esi / ret 0x8.
"""
import world

CASE = world.case(0x6201E0, 51, 'CUIControlButtonCharGenCancel', 'CUIControlButtonCharGenCancel::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'pcreate-null': {'seed': 0, 'set': {
        'chitin.m_pEngineCreateChar': 0,
    }},
}

def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
