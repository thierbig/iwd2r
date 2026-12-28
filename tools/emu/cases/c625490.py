"""0x625490 CScreenInventory::EngineGameInit, in a made-up world (tools/emu/world.py).

8 sets: the 4 search sets plus 4 steered null sets; they reach 47 of the
53 basic blocks of the original, all EQUAL.
Assertions 0x6256A2 (GetPanel(0x2) NULL, line 0x278), 0x6256CE
(GetControl(0x10000038) NULL, 0x27C), 0x62570C (GetControl(0x10000039) NULL,
0x280) and 0x625748 (GetControl(0x1000003A) NULL, 0x284) are now reached
(EQUAL(assert)).
Missed 0x6256B7, 0x6256E3, 0x625721, 0x62575D are the add-esp,0x10
continuations right behind noreturn UtilAssert 0x780C00 calls, dead by
construction.  Missed 0x62555B/0x62556C are the >=4 head of the 4-round
AddPanel loop (side 0, 1, 2, 3): the counter byte is xor'ed to 0 before the
head (0x6254CB, 0x62554E) and the loop tail only re-enters the head when it
is <4 (0x62557D jb 0x625554), so the NULL-arg AddPanel call there is
structurally unreachable.
Every set runs the four rounds: AddPanel is called with &chitin+0x49B4,
+0x49D0, +0x49EC and +0x4A08, on both sides.
"""
import world

CASE = world.case(0x625490, 806, 'CScreenInventory', 'CScreenInventory::EngineGameInit')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1, 'set': {'this.m_pTempItem': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'panel2-null': {'seed': 5, 'set': {
        'this+0x30.GetPanel(0x2)': 0,
    }},
    'ground-null': {'seed': 5, 'set': {
        'this+0x30.GetPanel(0x2).GetControl(0x10000038)': 0,
    }},
    'hover-null': {'seed': 5, 'set': {
        'this+0x30.GetPanel(0x2).GetControl(0x10000039)': 0,
    }},
    'sel-null': {'seed': 5, 'set': {
        'this+0x30.GetPanel(0x2).GetControl(0x1000003a)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
