"""0x5C78F0 CInfGame::GetWorldMap, in a made-up world (tools/emu/world.py).

6 sets: three found by the search in that module, three hand sets that pin
the argument to drive the other-world arm 5c797d..5c7983 (the 9000
boundary: "AR9123" -> &m_cOtherWorldMap this+0x44f8, "AR9000" -> same
(inclusive, jl 5c797b is FALSE at exactly 9000), "AR8999" ->
&m_cWorldMap) -- the plain random draws never produced a string whose
tail parses to >= 9000, so they top out at 12/14 (5c797d runs mid-TB off
the not-taken jl 5c797b and never fires the block counter; 5c798b only
counts when the >= 9000 path takes the jmp 5c7983).  Gate: search.sh --
--start case (the plain-run and default search corpora skip the case's
own sets).
"""
import world

CASE = world.case(0x5C78F0, 206, 'CInfGame', 'CInfGame::GetWorldMap', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 4},
    # Other-world arm 5c797d..5c7983 (missed by the random draws): the
    # argument's first three characters are non-zero and
    # atol(Mid(2)) >= 9000 (exe compares eax,0x2328 with jl at 5c797b).
    'other-arm': {'seed': 0, 'set': {'arg0': b'AR9123'}},
    'other-boundary': {'seed': 2, 'set': {'arg0': b'AR9000'}},
    'below-boundary': {'seed': 4, 'set': {'arg0': b'AR8999'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
