"""0x552590 CVisibilityMap::IsCharacterIdOnMap(LONG charId) -> BOOL.

exe (annotate.py /tmp/task203w86/552590.txt): plain 6-slot scan over the
dword array at this+0x40 -- loop counter is a SHORT in ax (movsx esi, ax
@0x552597 indexes the array, `cmp ax,6 / jl` @0x5525a1), full 32-bit
`cmp [ecx+esi*4+0x40], edx` @0x55259a against the arg; first hit returns
1 (@0x5525ad), exhausted loop returns 0 (@0x5525a7).  Ours
src/CVisibility.cpp:540 is the same SHORT loop over m_aCharacterIds[6]
(static_assert pins +0x40 in both images).  No callees, no stubs; the
compared lanes are the BOOL return plus the untouched this block.

Sets cover both arms (early hit / full exhaustion) and the compare
width: a slot-5 hit, an all-INVALID_INDEX miss, -1 matching the planted
INVALID_INDEX slots, and a 0x00010002 match that fails under any
narrower (byte/word) comparison.
"""
import struct

CASE = {
    'name': 'CVisibilityMap::IsCharacterIdOnMap',
    'short': 'VisMap::IsCharacterIdOnMap 6-slot id scan',
    'exe': 0x552590,
    'ours': 'CVisibilityMap::IsCharacterIdOnMap',
    'convention': 'thiscall',
    'this_class': 'CVisibilityMap',
    'this_size': 0x60,
    'members': ('m_aCharacterIds',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('charId', arg, 4, 'val')])
    m.uc.mem_write(arg, struct.pack('<i', inp['arg']))
    for i, v in enumerate(inp['ids']):
        m.set_this(ctx['off'][side]['m_aCharacterIds'] + 4 * i,
                   struct.pack('<i', v))
    return m


INV = -1          # CGameObjectArray::INVALID_INDEX == exe global [0x851878]
I6 = [INV] * 6

SETS = {
    # early exit arm: slot 0 matches
    'hit-first':   dict(ids=[7] + I6[1:], arg=7),
    # full scan arm: only the last slot matches
    'hit-last':    dict(ids=I6[:5] + [9], arg=9),
    # exhausted arm: nothing matches
    'miss':        dict(ids=I6, arg=5),
    # signed compare: -1 hits the planted INVALID_INDEX slots
    'hit-neg':     dict(ids=I6, arg=INV),
    # 32-bit compare pinned: byte- or word-comparing code returns 0 here
    'hit-wide':    dict(ids=[0x00010002] + I6[1:], arg=0x00010002),
}
