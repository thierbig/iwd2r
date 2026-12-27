"""0x675E80 CScreenStore::UpdateRentRoomPanel, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 71 of the 80
basic blocks of the original.

The search found a real difference: the original passes the raw inn-flag
bit to SetEnabled (675fd5 `and edi,0x1`, 675fdc `and edi,0x2`, 675fe3
`and edi,0x4`, 675fea `and edi,0x8`, then 676048 `push edi` calls
SetEnabled 0x4d57c0), ours normalized it with `!= 0` first — fixed in
src (commit 3395bf1a8).

The 9 missed blocks are all unreachable here: 675f83, 67602e, 6760a9,
676105, 676252 and 67627d are the `add esp,0x10` tails after asserts
(UtilAssert 0x780C00 is noreturn, the machine ends at the call), and
675f83's own assert, 6760f0/67623c/676268 are the assert blocks the
sets never enter past a terminated run (m_dwRoomType 5, GetControl
NULL — the inlined GetRoomCost default assert at 675f7e `push 0x219a`
fires first and ends the run on both sides).
"""
import world

CASE = world.case(0x675E80, 1064, 'CScreenStore', 'CScreenStore::UpdateRentRoomPanel')

SETS = {
    'draw-0': {'seed': 0, 'fix': {}},
    'draw-1': {'seed': 2, 'fix': {}},
    'draw-2': {'seed': 6, 'fix': {}},
    'draw-3': {'seed': 40, 'fix': {}},
    'draw-4': {'seed': 1, 'fix': {}},
    'draw-5': {'seed': 3, 'fix': {}},
    'draw-6': {'seed': 0, 'set': {'this.m_pMainPanel.GetControl(0x5).m_nID': 0}, 'fix': {}},
    'draw-7': {'seed': 0, 'set': {'this.m_pMainPanel.GetControl(0x1).m_nID': 10}, 'fix': {}},
    'draw-8': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-9': {'seed': 2, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
