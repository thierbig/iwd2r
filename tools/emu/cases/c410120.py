"""0x410120 CAIScriptFile::ParseResponseString, in a made-up world (tools/emu/world.py).

5 sets (3 draws plus two steered ones); they reach 29 of the 30 basic
blocks of the original.  with-newline pins an sData holding a newline so
the jge at 0x4101e7 jumps into the CAIUtil::ReadTo arm (0x410207..0x41023a)
no draw ever takes; fresh-cur pins m_curResponseSet/m_curResponse to NULL
(Clear() 0x40fcd0 is stubbed, so the drawn objects stay) so the je at
0x410168 enters the NewResponse(100) block 0x41018e by jump instead of
fall-through, which is what the block hook needs to see.  The one missed
block, 0x4101ae, is the operator-new-returns-NULL arm of the response
allocation (world.NEVER_NULL pins new# only, and this new is not one).
"""
import world

CASE = world.case(0x410120, 392, 'CAIScriptFile', 'CAIScriptFile::ParseResponseString')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    # sData holding a newline: Find('\n') >= 0 -> sLine =
    # CAIUtil::ReadTo(sData, "\n", TRUE) (0x410207..0x41023a), the arm
    # every draw's newline-less string skips.
    'with-newline': {'seed': 4, 'set': {'arg0': b'RESPONSE #1\nEND'}},
    # Nothing allocated yet: the je at 0x410168 (and 0x41017c) jumps into
    # 0x41018e, which the draws only ever enter by fall-through after the
    # old-response cleanup.
    'fresh-cur': {'seed': 4, 'set': {'this.m_curResponseSet': 0,
                                     'this.m_curResponse': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
