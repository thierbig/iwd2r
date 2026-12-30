"""0x63AF80 CScreenLoad::CScreenLoad, in a made-up world (tools/emu/world.py).

5 sets: the 3 of the search and 2 written by hand.  They reach 31 of the 31
basic blocks of the original: a constructor without an input, its one loop
(21 default CKeyInfo) always runs whole.
Read against the listing (second read): every store and call is ours, in the
same order: base, CKeyInfo x21, CTypedPtrArray, CPtrList(10), CVidFont x2,
vtable, 4 zeroed ints, SetVideoMode(0), the 21 keys (key, delay, rate per
entry equal to the pushes at 0x63B045-0x63B2C7), the 5 flags at 0x63B2DC.
CKeyInfo::CKeyInfo runs for real on both sides, so the keys built with 0
take their delay and rate from g_pChitin: the world's chitin has 0 and 10,
the 2 hand-written sets give it 50/30 and 255/1.
Not compared: the vtable pointer of m_aGameSlots (this+0x1d2, 0x63AFE2):
the world gives the vtables of MFC's array and list templates no name, so
the two builds' addresses are skipped.
Not tested: the bodies of CBaldurEngine::CBaldurEngine, CVidFont::CVidFont
and CWarp::SetVideoMode (recorded calls, both sides).
"""
import world

CASE = world.case(0x63AF80, 912, 'CScreenLoad', 'CScreenLoad::CScreenLoad', real=('CKeyInfo::CKeyInfo',), skip=('this+0x1d2', 'this+0x1d4'))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    'delay-50-speed-30': {'seed': 0, 'set': {'chitin.m_nKeyboardDelay': 50, 'chitin.m_nKeyboardSpeed': 30}},
    'delay-255-speed-1': {'seed': 0, 'set': {'chitin.m_nKeyboardDelay': 255, 'chitin.m_nKeyboardSpeed': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
