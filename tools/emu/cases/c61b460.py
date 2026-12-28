"""0x61B460 CUIControlButtonCharGenKnownArcaneSpellSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module (deny-retry added here); they
reach 36 of the 37 basic blocks of the original.

deny-retry pins GetDeny#0.ret = 4 (SHARED) then GetDeny#1.ret = 0
(SUCCESS) so the retry do/while (ours' `while (rc == SHARED || rc ==
DENIED)`, exe je-loopback at 61b4a4/61b4ac back to 61b496) actually
loops -- 61b496 is the loop head TB start, unreachable when the first
GetDeny already returns SUCCESS.

61b718 (ReleaseResObject tail of the inlined ~CResHelper cleanup) is a
fallthrough-only leader: it is the je target of the bLoading == 0 check
at 61b705, but SetResRef(m_spellResRef, TRUE, TRUE) leaves bLoading = 1
and nothing before the dtor clears it, so that je is never taken and
61b718 never starts a counted TB. The --one trace proves the fallthrough
runs both sides (CancelRequest 0x77e370 then ReleaseResObject 0x787ce0
in sequence after ReleaseDeny).
"""
import world

CASE = world.case(0x61B460, 738, 'CUIControlButtonCharGenKnownArcaneSpellSelection', 'CUIControlButtonCharGenKnownArcaneSpellSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 16},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 1, 'set': {
        'Request#0.ret': 1654,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 9,
        'this.m_bSelected': 0,
    }},
    'draw-3': {'seed': 1, 'set': {'GetDeny#0.ret': 0}},
    'deny-retry': {'seed': 1, 'set': {'GetDeny#0.ret': 4, 'GetDeny#1.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
