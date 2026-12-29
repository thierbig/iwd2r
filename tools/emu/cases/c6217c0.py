"""0x6217C0 CUIControlTextDisplayCharGenExportCharacters::OnItemSelected, in a made-up world (tools/emu/world.py).

4 sets reach 4 of the 5 basic blocks of the original. pcreate-null
plants chitin.m_pEngineCreateChar (chitin+0x1C64, src/CBaldurChitin.h) =
0 so the pCreateChar != NULL assert 0x6217d0 fires both sides (orig id
0x4033 = exe line 16435, ours 0x29d4 = our file line 10708 - the
noreturn verdict compares callee + calls before it, not the id).
The last block, 0x6217e5, is a dead add esp,0x10 behind the noreturn
UtilAssert 0x780c00: structurally dark.
"""
import world

CASE = world.case(0x6217C0, 56, 'CUIControlTextDisplayCharGenExportCharacters', 'CUIControlTextDisplayCharGenExportCharacters::OnItemSelected')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'pcreate-null': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
