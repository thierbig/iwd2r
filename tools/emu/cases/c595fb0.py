"""0x595FB0 CInfButtonArray::sub_595FB0, in a made-up world (tools/emu/world.py).

5 sets; they reach 12 of the 13 basic blocks of the original.
null-list pins arg0 to 0 so the pButtonList != NULL assert at
0x595FBE fires both sides (exe line 7162, ours its own id,
EQUAL(assert)). null-data walks a 2-node list with FindIndex(0) whose
second node's data slot is NULL: the je at 0x595FFC is taken so the
0x596015 block runs and the loop then exhausts into the 0x596019
epilogue (return 0). The CObList::FindIndex at 0x7FB6C0 runs REAL exe
code against the planted list (ours inlines the walk, so both sides
traverse the same planted nodes).
0x595FD4 stays unreached: dead add esp,0x10 behind the noreturn
UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x595FB0, 129, 'CInfButtonArray', 'CInfButtonArray::sub_595FB0')

SETS = {
    'draw-0': {'seed': 1, 'set': {'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList'}},
    'draw-1': {'seed': 2, 'set': {'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList'}},
    'draw-2': {'seed': 3, 'set': {'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList'}},
    'null-list': {'seed': 0, 'set': {'arg0': 0}},
    'null-data': {'seed': 0, 'set': {
        'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList',
        'bl.count': 2,
        'this.field_197A': 0,
        'bl.n1.data': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
