"""0x60E2D0 CScreenCreateChar::UpdateAppearancePanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module plus one planted here; they
reach 17 of the 18 basic blocks of the original. portrait-null pins the
PURE lookup arg0.GetControl(0x1) to 0 so the pPortrait != NULL assert
0x60E2FF fires both sides (exe push 0x105c = 4188 matches ours'
comment; plain seeds keep it non-NULL so the assert leader was
fallthrough-only, never a TB start). 0x60E314 is the dead add esp,0x10
behind the noreturn UtilAssert 0x780C00 - structurally dark.
Side-by-side clean: the exe inlines SetPortrait as the +0x666 CResRef
compare 0x78AAF0 / assign 0x78AC30 / InvalidateRect virtual [edx+0x50],
matching ours' SetPortrait body, plus the unconditional second
InvalidateRect virtual call at 0x60E39C that ours' FIXME'd line makes;
 GetCurrentPortrait 0x6104B0 -> CString ops 0x7FCE63/0x78A970/0x7FCC1A
and IsDoneButtonClickable 0x615B70 -> SetEnabled 0x4D57C0 match.
"""
import world

CASE = world.case(0x60E2D0, 261, 'CScreenCreateChar', 'CScreenCreateChar::UpdateAppearancePanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'portrait-null': {'seed': 0, 'set': {
        'arg0.GetControl(0x1)': 0,
    }},
}

def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
