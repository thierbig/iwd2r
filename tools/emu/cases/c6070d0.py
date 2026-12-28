"""0x6070D0 CScreenCreateChar::EngineInitialized, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 58 of the 60
basic blocks of the original.

0x607195 / 0x6071A6-as-TB-start are the guard-false entry path of the
AddPanel loop and are PROVABLY DEAD: the pre-test at 0x607190 (cmp
bl,4 / jb body) runs right after xor bl,bl at 0x60718C, so bl is 0 at
entry and the jb is always taken; 0x6071A6 only becomes a TB start via
that path's jmp (in normal flow it is mid-TB fallthrough from the lea
0x60719F). VC6 emitted the pre-test else-path that duplicates the body
with a NULL panel pointer; no input can steer bl.

Side-by-side clean: fInit(this, CResRef("GUICG") ctor 0x78A990,
field_4A28) 0x4D3B80; pt branches - field_4A28 -> shr /2 then sub
DEFAULT (0x8BA31C/0x8BA31E vs 0x85DE3C/0x85DE3E), else cdq/sar signed
(SCREENWIDTH - DEFAULT)/2 - both match ours' two formulas; ShiftPanels
0x4D46F0; AddPanel 0x4D3DE0 loop over m_aBorderPanels (stride 0x1C at
g_pBaldurChitin+0x49B4); [ebp+0xFA] = NULL scroll bar; then the
SetActive(FALSE) sequence over panels 1,2,4,53,3,5,6,7,16,17,8,12,11,
13,14,15,18,19,20,21,51,52,54,55 (GetPanel 0x4D4000 / SetActive
0x4D3980) - ours' order matches exactly.
"""
import world

CASE = world.case(0x6070D0, 682, 'CScreenCreateChar', 'CScreenCreateChar::EngineInitialized')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
