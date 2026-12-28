"""0x40FFA0 CAIScriptFile::ParseConditionalString, in a made-up world (tools/emu/world.py).

5 sets; they reach 26 of the 27 basic blocks of the original (0x410018
is the failed-new arm -- new never fails in the emu).  'mixed' pins
arg0 to a string with NO newline, so Find('\\n') returns -1 and the
loop takes the else arm (sLine = sData; sData = "") for its single
iteration -- 0x41005a/0x410063/0x410071, the blocks the plain draws
never enter.  'nl' is its complement: arg0 'AA\\nBB' HAS a newline, so
the first round takes the ReadTo arm (0x410078/0x41008a/0x410099/
0x4100ab) and the second round ('BB', no newline) takes the else arm.
All sets pin m_curCondition 0: the exe re-checks it at 0x40ffd7 AFTER
Clear() (0x40fcd0 NULLs it at 0x40fd92), so that delete arm is dead in
the original -- but the case's one-sided inline-ok Clear stub does not
normalize the member, and unpinned seeds make the exe fire it on
garbage while ours deletes inside its inlined Clear (seen as drawn-seed
DIFFs whose call sequences and changed-writes are otherwise identical).
"""
import world

CASE = world.case(0x40FFA0, 377, 'CAIScriptFile', 'CAIScriptFile::ParseConditionalString', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_curCondition': 0}},
    'draw-1': {'seed': 2, 'set': {'this.m_curCondition': 0}},
    'draw-2': {'seed': 3, 'set': {'this.m_curCondition': 0}},
    'mixed': {'seed': 0, 'set': {'this.m_curCondition': 0, 'arg0': b'ZZZZZZ'}},
    'nl': {'seed': 0, 'set': {'this.m_curCondition': 0, 'arg0': b'AA\nBB'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
