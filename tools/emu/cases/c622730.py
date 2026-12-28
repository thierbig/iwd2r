"""0x622730 CUIControlButtonCharGenBiographyRevert::CUIControlButtonCharGenBiographyRevert, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module plus one planted here; they
reach 7 of the 8 basic blocks of the original. pcreate-null plants
chitin.m_pEngineCreateChar = 0 so the pCreateChar != NULL assert
0x622785 fires both sides (exe push 0x4220 = 16928 matches ours'
comment; plain seeds keep it non-NULL so the assert leader was
fallthrough-only, never a TB start). 0x62279B is the dead add esp,0x10
behind the noreturn UtilAssert 0x780C00 - structurally dark.
Side-by-side clean: CUIControlButton base ctor 0x4D47D0 with LBUTTON
(byte ds:0x84C920) + 0, vptr 0x854E60, [0x8CF6DC]+0x1C64 fetch,
FetchString 0x427B60(2240), SetText 0x4D58A0, temp ~CString 0x7FCC1A.
"""
import world

CASE = world.case(0x622730, 175, 'CUIControlButtonCharGenBiographyRevert', 'CUIControlButtonCharGenBiographyRevert::CUIControlButtonCharGenBiographyRevert')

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
