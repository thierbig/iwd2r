"""0x7BF6C0 CVidPalette::GetLight(rgbLight&, pAffect, dwFlags).

Gamma gate then a 2x2 arm matrix -- the GetAdd shape without the 3d
read.  exe: the INLINED CChitin::GetCurrentVideoMode walk at
0x7bf6c9-0x7bf6de ([chitin+0x3C4] pActiveEngine, NULL-guard,
[+4] CWarp::pVidMode, byte [+0xA9] m_nGammaCorrection -- NOT +0xA8 and
NO m_bIs3dAccelerated read), dwFlags&0x200000 test at 0x7bf6e4; arms:
  set + gamma!=0 -> channel = byte[affect+8/9] + gamma + 8
      (lea edx,[edx+eax+8] at 0x7bf70f, full 32-bit dword stores, NO
      byte truncation), B from dword[affect+8]>>0x10, TRUE
      (0x7bf6f8..0x7bf741);
  set + gamma==0 -> channel + 8, TRUE (0x7bf744..0x7bf780);
  clear + gamma!=0 -> uniform gamma+8 (and eax,0xff; lea eax,[ecx+8]
      at 0x7bf78b), TRUE (0x7bf787..);
  clear + gamma==0 -> {8,8,8}, FALSE.
The entry push ecx (0x7bf6c0) is a 4-byte spill for the gamma byte
(written at 0x7bf6ea, read back at 0x7bf6fc), so args sit one slot
higher on the traced stack: ret 0xC, standard thiscall.

Ours (src/CVidPalette.cpp:806) matches arm-for-arm.  No stubs: both
sides walk the same fixture chain (g_pChitin cell -> chitin ->
pActiveEngine -> engine -> pVidMode); ours makes a real
GetCurrentVideoMode call where the exe inlined it.  rgbLight is seeded
garbage to require full overwrite; vm+0xA8 (brightness) and affect+4
(add color) are seeded with distinct garbage GetLight must not read,
and chitin+0x91C (3d flag) is driven nonzero to prove it unread.
"""

import struct

CASE = {
    'name': 'CVidPalette::GetLight',
    'short': 'GetLight: gamma gate + 0x200000 arm matrix, no 3d read',
    'exe': 0x7BF6C0,
    'ours': ('map', '?GetLight@CVidPalette@@QAEHAAUCVIDPALETTE_COLOR@@PAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidPalette',
    'this_size': 0x24,           # not dereferenced
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'u32',
    'extra': {
        # g_pChitin storage cell (exe .data literal / ours build-map symbol)
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    chitin = blk_alloc(0x1000)
    eng = blk_alloc(0x40)
    vm = blk_alloc(0x100)
    rgbv = blk_alloc(0x10)
    aff = blk_alloc(0x20)
    fblk = blk_alloc(4)
    this = blk_alloc(0x24)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('rgbLight', rgbv, 4, 'ref'), ('pAffect', aff, 4, 'ref'),
                 ('dwFlags', fblk, 4, 'val')])
    m.set_arg('dwFlags', 0, struct.pack('<I', inp['flags']))
    m.uc.mem_write(chitin, b'\x99' * 0x1000)
    m.uc.mem_write(chitin + 0x91C, struct.pack('<I', inp['is3d']))
    # pre-writes: chitin->pActiveEngine->pVidMode chain (not write-tracked)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + 0x3C4, struct.pack('<I', eng))
    m.uc.mem_write(eng, b'\x77' * 0x40)
    m.uc.mem_write(eng + 4, struct.pack('<I', vm))
    # CVidMode: gamma at +0xA9; brightness +0xA8 left as unread garbage
    m.uc.mem_write(vm, b'\x66' * 0x100)
    m.uc.mem_write(vm + 0xA8, b'\x42')
    m.uc.mem_write(vm + 0xA9, struct.pack('<B', inp['gamma']))
    m.uc.mem_write(rgbv, b'\x99' * 12)
    # CVIDIMG_PALETTEAFFECT: rgbLightColor at +8 (R/G/B), add color +4 unread
    m.uc.mem_write(aff, b'\x55' * 0x20)
    m.uc.mem_write(aff + 4, struct.pack('<I', 0xAABBCCDD))
    m.uc.mem_write(aff + 8, struct.pack('<I', inp['light']))
    return m


SETS = {
    # 0x200000 set + gamma nonzero -> channel + gamma + 8, dword sums
    'set-gamma-mul': dict(flags=0x00200000, is3d=0, gamma=0x33, light=0x00123456),
    # 0x200000 set + gamma 0 -> channel + 8
    'set-nogamma': dict(flags=0x00200000, is3d=0, gamma=0x00, light=0x00123456),
    # clear + gamma nonzero -> uniform gamma + 8
    'clear-gamma': dict(flags=0x00000000, is3d=0, gamma=0x33, light=0x00123456),
    # clear + gamma 0 -> {8,8,8}, FALSE
    'clear-nogamma': dict(flags=0x00000000, is3d=0, gamma=0x00, light=0x00123456),
    # max gamma + max channels: 0xFF+0xFF+8 dword sums, no byte truncation
    'set-gamma-max': dict(flags=0x00200001, is3d=0, gamma=0xFF, light=0x00FFFFFF),
    # 3d flag + flag8 noise driven but GetLight reads neither
    'is3d-unread': dict(flags=0x00200008, is3d=1, gamma=0x55, light=0x0000007E),
}
