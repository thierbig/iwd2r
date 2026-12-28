"""0x6723B0 CScreenStore::OnMouseMove, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 26 of the 26
basic blocks of the original.

draw-2/draw-3/draw-4 (default fixture: panel 2 inactive, panel 4 active)
drive the mouse-over arm that the 2026-12-28 case missed: exe bounds-checks
control 23 inlined at 0x67245a..0x67247e with SIGNED jl/jg and CLOSED edges
(x == ctrl.x + w stays), then calls GetControl(0x18) at 0x672480 and stores
it to [this+0xfa] at 0x67248d; ours spells it pControl->IsOver(...) whose
inline (src/CUIControlBase.h:56) uses >=/<= on the same four fields -
arm-for-arm the same. draw-1 flips panel 2 active for the 11/12 scrollbar
arm (exe probes GetControl(0xb), stores to [this+0x14da] AND [this+0xfa]).
The double GetPanel/GetControl calls are real (exe 0x6723c4+0x6723d7,
0x672421+0x672434). All 26 blocks reached on both sides; nothing untested.
"""
import world

CASE = world.case(0x6723B0, 275, 'CScreenStore', 'CScreenStore::OnMouseMove')

SETS = {
    'draw-0': {'seed': 663, 'fix': {}},
    'draw-1': {'seed': 0, 'set': {'this+0x30.GetPanel(0x2).m_bActive': 1}, 'fix': {}},
    'draw-2': {'seed': 0, 'fix': {}},
    'draw-3': {'seed': 140, 'fix': {}},
    'draw-4': {'seed': 564, 'fix': {}},
    'draw-5': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-6': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x4).m_bActive': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
