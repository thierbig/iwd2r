"""0x620390 CUIControlButtonCharGenMemorizedArcaneSpellSelection::SetSpell, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 29 of the 30
basic blocks of the original.
draw-4 drives the load-fail arm: the exe guards ONLY the icon block
with `pRes != NULL` (je 0x6204bf at 0x62046d) -- GetGenericName and
SetToolTipStrRef run even when the spell failed to load.  Ours had
SetToolTipStrRef inside the guard (fixed in src; before the fix the
exe called GetGenericName/SetToolTipStrRef and ours called neither).
No set counts 0x62050C, but it provably EXECUTES on every success run
(the CDimm::ReleaseResObject call record lives in it): it is entered
mid-TB by fall-through from the not-taken je 0x6204fd, whose
condition is the request-token slot [esp+0x34] -- written non-zero by
the stub side (pinning GetResObject#0/#1, CRes::Request#0 and
CSpell::Demand#0 rets to 0 all leave CancelRequest running).
"""
import world

CASE = world.case(0x620390, 459, 'CUIControlButtonCharGenMemorizedArcaneSpellSelection', 'CUIControlButtonCharGenMemorizedArcaneSpellSelection::SetSpell')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 0, 'set': {'GetResObject#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
