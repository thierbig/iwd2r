"""0x663860 CScreenSinglePlayer::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 39 of the 44
basic blocks of the original.
arg0-3 (`arg0: 3`, the exe range check at 0x66387E/0x663884 is
arg0 < 0 || arg0 >= 3) fires the assertion at 0x663889 (push 0xb1a).
The rest: dead `add esp,0x10` tail 0x66389F and the unreachable
region 0x6639D1-0x663A1C -- 0x6639D1 has no jump source anywhere in
0x663860-0x663A58 (the ladder arm is dead), so the DismissPopup loop
0x6639E2/0x6639E9, 0x6639F3 and 0x663A1C are unreachable too.
"""
import world

CASE = world.case(0x663860, 507, 'CScreenSinglePlayer', 'CScreenSinglePlayer::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 4, 'set': {'arg0': 0}},
    'draw-1': {'seed': 1, 'set': {'arg0': 0, 'this.m_nErrorState': 3}},
    'draw-2': {'seed': 9, 'set': {'arg0': 1}},
    'draw-3': {'seed': 1, 'set': {'arg0': 0}},
    'draw-4': {'seed': 20, 'set': {'arg0': 1}},
    'draw-5': {'seed': 0, 'set': {'arg0': 0, 'this.m_nErrorState': 2}},
    'draw-6': {'seed': 443, 'set': {'this.m_nErrorState': 3, 'arg0': 1}},
    'draw-7': {'seed': 23, 'set': {'arg0': 0}},
    'draw-8': {'seed': 27, 'set': {'arg0': 0}},
    'arg0-3': {'seed': 4, 'set': {'arg0': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
