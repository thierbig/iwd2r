"""0x5C79C0 CInfGame::sub_5C79C0, in a made-up world (tools/emu/world.py).

6 sets: three found by the search in that module, three hand sets that pin
the CString argument to drive the TRUE arm 5c7a52..5c7a84 (the 9000
boundary: "AR9123" -> TRUE, "AR9000" -> TRUE inclusive, "AR8999" -> FALSE)
-- the plain random draws never produced a string whose tail parses to
>= 9000, so they top out at 12/15. Gate: search.sh -- --start case (the
plain-run and default search corpora skip the case's own sets).
"""
import world

CASE = world.case(0x5C79C0, 249, 'CInfGame', 'CInfGame::sub_5C79C0', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 4},
    # TRUE arm 5c7a52..5c7a84 (missed by the random draws): the argument's
    # first three characters are non-zero and atol(Mid(2)) >= 9000.
    'true-arm': {'seed': 0, 'set': {'arg0': b'AR9123'}},
    'true-boundary': {'seed': 2, 'set': {'arg0': b'AR9000'}},
    'below-boundary': {'seed': 4, 'set': {'arg0': b'AR8999'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
