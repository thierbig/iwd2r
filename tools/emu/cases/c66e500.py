"""0x66E500 CUIControlButtonSpellbookSpellInfoIcon::SetSpell, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 24 of the 25
basic blocks of the original.
0x66E652 (CDimm::ReleaseResObject, the inlined ~CResHelper release arm)
executes on every successful draw -- --one shows orig calling
CRes::CancelRequest then CDimm::ReleaseResObject -- but never counts:
the je at 0x66E643 (bLoading == 0) never turns, because SetResRef(TRUE,
TRUE) leaves bLoading = 1 whenever its guard passes and nothing between
there and the dtor clears it, so control falls through 0x66E645 into
0x66E652 mid-TB (mirror of 0x66D5A0, where the block is a fallthrough
target instead of a je target).  The taken arm (skip CancelRequest)
serves other CResHelper call sites; dead here on both sides alike.
"""
import world

CASE = world.case(0x66E500, 401, 'CUIControlButtonSpellbookSpellInfoIcon', 'CUIControlButtonSpellbookSpellInfoIcon::SetSpell')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
