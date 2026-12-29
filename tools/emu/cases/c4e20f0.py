"""0x4E20F0 CUIControlTextDisplay::DisplayString, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 26 of the 27
basic blocks of the original.  The one miss 0x4e2116 (add esp,0x10
behind the noreturn UtilAssert 0x780c00 - the m_plstStrings NULL
assert, line 5643) never executes: UtilAssert does not return, so
the exe itself cannot reach it.
"""
import world

CASE = world.case(0x4E20F0, 512, 'CUIControlTextDisplay', 'CUIControlTextDisplay::DisplayString',
                  ('map', '?DisplayString@CUIControlTextDisplay@@QAEPAU__POSITION@@ABVCString@@0IIHEE@Z'))

SETS = {
    'draw-0': {'seed': 283, 'set': {'this.m_nScrollBarID': 0}},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 283, 'set': {'this.field_A6A': 1, 'ParseAndInsertStringAfter#0.ret': 0}},
    'draw-3': {'seed': 1, 'set': {'this.m_plstStrings': 0}},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
