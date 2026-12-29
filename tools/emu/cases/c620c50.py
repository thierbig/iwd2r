"""0x620C50 CUIControlButtonCharGenMemorizedDivineSpellSelection::SetSpell, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 28 of the 29
basic blocks of the original.
draw-4 drives the load-fail arm: the exe guards ONLY the icon block
with `pRes != NULL` (je 0x620d7f at 0x620d2d) -- GetGenericName and
SetToolTipStrRef run even when the spell failed to load.  Ours had
SetToolTipStrRef inside the guard (fixed in src; before the fix the
exe called GetGenericName/SetToolTipStrRef and ours called neither).
Unlike the arcane twin there is NO else-arm for an empty resRef
(0x620de6 is just the sIconResRef destructor tail); ours matches.
The missed block 0x620dcc (CDimm::ReleaseResObject head) provably
EXECUTES on every success run (the call record lives in it) but never
counts: it is entered mid-TB by fall-through from the not-taken
je 0x620dbd, whose condition is the request-token slot [esp+0x34] --
written non-zero by the stub side (the same constant the arcane twin
shows; pinning the stub rets to 0 leaves CancelRequest running).
"""
import world

CASE = world.case(0x620C50, 444, 'CUIControlButtonCharGenMemorizedDivineSpellSelection', 'CUIControlButtonCharGenMemorizedDivineSpellSelection::SetSpell')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 0, 'set': {'GetResObject#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
