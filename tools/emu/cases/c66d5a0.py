"""0x66D5A0 CUIControlButtonSpellbookSpell::SetSpell, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 27 of the 28
basic blocks of the original.
0x66D708 (CDimm::ReleaseResObject, the inlined ~CResHelper release arm)
executes on every successful draw -- --one shows orig calling
CRes::CancelRequest then CDimm::ReleaseResObject -- but never counts:
the je at 0x66D6F9 (bLoading == 0) never turns, because SetResRef(TRUE,
TRUE) leaves bLoading = 1 whenever its guard passes and nothing between
there and the dtor clears it, so control always falls through
0x66D6FB into 0x66D708 mid-TB.  The taken arm (skip CancelRequest)
serves other CResHelper call sites; dead here on both sides alike.
"""
import world

CASE = world.case(0x66D5A0, 439, 'CUIControlButtonSpellbookSpell', 'CUIControlButtonSpellbookSpell::SetSpell')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
