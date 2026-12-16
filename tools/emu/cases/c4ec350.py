"""0x4EC350 CtrlAltDelete_EnableCheatKeys(INT nEnable) -- cdecl free function.

exe 0x4EC350 (docs/evidence/4EC350.md): `mov eax,[0x8CF6DC]` (g_pBaldurChitin),
`mov eax,[eax+0x1C88]` (GetScreenWorld inlined -- the screen engine pointer),
`mov ecx,[esp+4]` (arg INT nEnable), `mov [eax+0x156],ecx`
(CScreenWorld::m_bCheatKeysEnabled), `ret 4`.  ecx is scratch, no call.
ours (src/CtrlAltDelete.cpp:144) does the identical global->screen->flag walk
but through a real CBaldurChitin::GetScreenWorld() call
(src/CBaldurChitin.cpp:2524, `return m_pEngineWorld;`) at its own PDB member
offsets -- the seam is reconciled per side by planting each side's screen
pointer so the flag write lands on the same emulated address (pad = exe
0x156 - ours m_bCheatKeysEnabled offset).  Sets drive 0/1 and a multi-bit
value to pin the plain 32-bit store (no masking, no branch) on both sides.
Returns 'void' -- `ret 4`, EAX ignored.
"""

import struct

CASE = {
    'name': 'CtrlAltDelete_EnableCheatKeys',
    'short': 'EnableCheatKeys',
    'exe': 0x4EC350,
    'ours': '?CtrlAltDelete_EnableCheatKeys@@YAXH@Z',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    chitin = blk_alloc(0x2000)
    screen = blk_alloc(0x200)
    if side == 'orig':
        screen_load, flag_off = 0x1C88, 0x156
        pad = 0
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        sw = layout.our_offsets(pdb, 'CScreenWorld')
        screen_load = ch['m_pEngineWorld'][0]
        flag_off = sw['m_bCheatKeysEnabled'][0]
        pad = 0x156 - flag_off
    # cdecl takes no this, but Machine zeroes a this block unconditionally
    # (c43d590 precedent): give it a small dummy blob.
    this = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', this, 4,
                [('nEnable', blk_alloc(4), 4, 'val')])
    m.set_arg('nEnable', 0, struct.pack('<I', inp['n']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + screen_load, struct.pack('<I', screen + pad))
    return m


SETS = {
    'set1-enable': dict(n=1),
    'set2-disable': dict(n=0),
    'set3-multibit': dict(n=0x13579BDF),
}
