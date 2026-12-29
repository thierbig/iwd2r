"""0x61B290 CUIControlButtonCharGenKnownArcaneSpellSelection::SetSpell, in a made-up world (tools/emu/world.py).

5 sets.  draw-0..3 are the search's seeds; draw-4 (added by hand)
drives the load-fail arm: the exe guards ONLY the icon block with
`pRes != NULL` (je 0x61B3BF at 0x61B36D) -- GetGenericName and
SetToolTipStrRef run even when the spell failed to load.  Ours had
SetToolTipStrRef inside the guard (fixed in src e56780005; before
the fix the exe called GetGenericName/SetToolTipStrRef and ours
called neither, DIFF calls 6/4).
No set counts 0x61B40C, but it provably EXECUTES on every success
run (the CDimm::ReleaseResObject call record lives in it): it is
entered mid-TB by fall-through from the not-taken je 0x61B3FD,
whose condition is the bLoading slot [esp+0x34] -- written 1 by
SetResRef(TRUE, TRUE) on both sides and never cleared before the
inlined ~CResHelper (pinning GetResObject#0/#1, CRes::Request#0 and
CSpell::Demand#0 rets to 0 all leave CancelRequest running).
"""
import world

CASE = world.case(0x61B290, 459, 'CUIControlButtonCharGenKnownArcaneSpellSelection', 'CUIControlButtonCharGenKnownArcaneSpellSelection::SetSpell')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 0, 'set': {'GetResObject#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
