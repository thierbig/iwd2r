"""0x5C9FD0 CSpellResRefList::Load, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; the 7 draws reach 27 of
the 36 basic blocks of the original.  The 9 missed blocks are all
structural or dead in the exe itself: 0x5ca015/0x5ca035/0x5ca05a/
0x5ca0e5 are tails behind noreturn UtilAssert 0x780c00; 0x5ca0ba/
0x5ca13e are loop-skips for height <= 0, dead behind assert 2
(height > 0); 0x5ca0c0/0x5ca0d0 are the operator-new[]-returns-NULL
arm and its assert 4 (m_new never yields NULL); 0x5ca119 is the
shared GetAt-inline bounds-assert fail block, provably dead after
assert 3's unsigned semantics (col in [0,width) unsigned with width
<= 32767 forces col nonneg signed, rows 0..height-1 are in range).
The search's 30 DIFF(assert) sets were a real src diff -- the exe
assert 3 compares nResRefColumn UNSIGNED while ours compared signed
-- fixed in bd1f8e15a; neg-col pins it.
"""
import world

CASE = world.case(0x5C9FD0, 394, 'CSpellResRefList', 'CSpellResRefList::Load', clean=True)

SETS = {
    'draw-0': {'seed': 7, 'set': {'arg1.0x0': 0}},
    'draw-1': {'seed': 0, 'set': {'arg1.0x0': 2}},
    'draw-2': {'seed': 2, 'set': {'arg1.0x0': 300}},
    'draw-3': {'seed': 4, 'set': {'arg1.0x0': 1}},
    'draw-4': {'seed': 1, 'set': {'arg1.0x0': 2, 'this.m_pList': 0}},
    'draw-5': {'seed': 1, 'set': {'arg1.0x0': 2}},
    'draw-6': {'seed': 13, 'set': {'arg1.0x0': 0}},
    # negative column: the exe's assert 3 is UNSIGNED (0x5ca040 cmp
    # DWORD [ecx],eax / 0x5ca042 jb pass) so -1 >= width fires it, while
    # ours' old signed compare let it through (DIFF(assert) before the
    # bd1f8e15a fix).
    'neg-col': {'seed': 2, 'set': {'arg0.m_nSizeX': 1, 'arg0.m_nSizeY': 1,
                                   'arg1.0x0': -1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
