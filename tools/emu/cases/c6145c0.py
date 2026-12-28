"""0x6145C0 CUIControlButtonCharGenMenu::CUIControlButtonCharGenMenu, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 18 of the 19
basic blocks of the original.
'menu-id5' pins this.m_nID to 5 (strref 0x2ecf = 11983) so the jump-table
arm at 0x614652 runs; the exe table at 0x6146e0 is byte-decoded
[614636, 61463d, 614644, 614659, 61464b, 614652, 614660, 614667] =
strrefs 12135, 1048, 12136, 1049, 17088, 11983, 11961, 1047 -- exactly
ours' switch (non-sequential, verified against the raw exe bytes).
'menu-id8' pins this.m_nID to 8 so the `cmp eax,7 / ja` default falls to
the UTIL_ASSERT(FALSE) at 0x61466e (exe __LINE__ 0x1fa4 = 8100) -> EQUAL(assert).
0x614684 is the dead add esp,0x10 behind the noreturn UtilAssert 0x780C00,
structurally dark.
"""
import world

CASE = world.case(0x6145C0, 285, 'CUIControlButtonCharGenMenu', 'CUIControlButtonCharGenMenu::CUIControlButtonCharGenMenu')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 12},
    'draw-5': {'seed': 20},
    'draw-6': {'seed': 23},
    'draw-7': {'seed': 6, 'set': {'this.m_nID': 4}},
    'draw-8': {'seed': 5},
    'draw-9': {'seed': 7},
    'menu-id5': {'seed': 0, 'set': {'this.m_nID': 5}},
    'menu-id8': {'seed': 0, 'set': {'this.m_nID': 8}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
