"""0x684F90 CUIControlButtonStoreCloseBag::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 19
basic blocks of the original.
0x684FAA: the pStore-NULL assert, fired by 'assert-nostore' (chitin.m_pEngineStore: 0;
both sides record the bare assert: exe UtilAssert arg 0x3592, ours 0x2183, emu drops args).
0x684FF7: the inlined SetTopGroupItem count assert needs m_lGroupItems count < 0;
negative list-count plants crash both sides (UC_ERR_READ_UNMAPPED), so it stays out.
0x684FBF / 0x68500C: dead add esp,0x10 tails behind the noreturn UtilAssert 0x780C00.
0x68502D: dead — walk 1 zeroes every node's [data+0xC] before walk 2 re-reads the
same cell, so its `if` folds to the already-taken arm.
"""
import world

CASE = world.case(0x684F90, 256, 'CUIControlButtonStoreCloseBag', 'CUIControlButtonStoreCloseBag::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'assert-nostore': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
