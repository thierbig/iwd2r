"""0x61D120 CUIControlButtonCharGenAppearancePortrait::Render, in a made-up world (tools/emu/world.py).

7 sets: the 6 search draws plus res-null, which pins all three CDimm::
GetResObject stub rets to 0 so pRes stays NULL through both silhouette
fallbacks (portrait 'default', 'NOPORTLG' x2) and the pRes == NULL arm
0x61d2b7 je 0x61d3a3 runs -- the FALSE return with the CVidBitmap dtor
(~CVidBitmap then returns 0x0 both sides). They reach 40 of the 41 basic
blocks; 0x61d385 is the dead add esp,0x10 behind the noreturn UtilAssert
0x780c00 (the assert block 0x61d370 itself IS reached: 7 sets land in
EQUAL(assert) via RenderDirect returning 0), structurally dark.
"""
import world

CASE = world.case(0x61D120, 691, 'CUIControlButtonCharGenAppearancePortrait', 'CUIControlButtonCharGenAppearancePortrait::Render')

SETS = {
    'draw-0': {'seed': 5, 'set': {'GetResObject#0.ret': 0}},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 513},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 8},
    'res-null': {'seed': 5, 'set': {'GetResObject#0.ret': 0, 'GetResObject#1.ret': 0, 'GetResObject#2.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
