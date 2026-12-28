"""0x5F6E00 CUIControlButtonCharacterFeatsPlusMinus::~CUIControlButtonCharacterFeatsPlusMinus, in a made-up world (tools/emu/world.py).

4 sets; they reach all 8 basic blocks of the original.
0x5F6E54 is the je 0x5f6e54 target behind the m_pText (CString* at
this+0x13a) null-check; with m_pText non-null the block only runs as
mid-TB fallthrough (never counts). text-null pins it NULL so the je is
taken: both sides then skip the delete and agree call-for-call.
"""
import world

CASE = world.case(0x5F6E00, 151, 'CUIControlButtonCharacterFeatsPlusMinus', 'CUIControlButtonCharacterFeatsPlusMinus::~CUIControlButtonCharacterFeatsPlusMinus')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'text-null': {'seed': 0, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
