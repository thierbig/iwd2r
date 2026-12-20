"""0x7BF590 CVidPalette::GetAdd(rgbInv&, pAffect, nShiftBack&, dwFlags).

Brightness gate then a 2x2 arm matrix.  exe: bright chain at
0x7bf598-0x7bf5c0 -- dword[chitin+0x91C] (m_bIs3dAccelerated) nonzero
AND dwFlags&8 forces bright=0 (test dl,8 at 0x7bf5a6), otherwise the
INLINED CChitin::GetCurrentVideoMode walk [chitin+0x3C4] (pActiveEngine,
NULL-guarded at 0x7bf5b5) -> [+4] (CWarp::pVidMode) -> byte[+0xA8]
(m_nBrightnessCorrection); ours makes the same reads through the real
?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ (src/CChitin.cpp:2437,
pActiveEngine->pVidMode -- CWarp::pVidMode at +4 per src/CWarp.h:105).
Arms on dwFlags&0x40000 (test at 0x7bf5c6) x bright:
  set + bright!=0 -> rgbInv = (~bright)*(~add per channel), 32-bit imul
      wrap (imul edx,ecx at 0x7bf5f2), nShiftBack=0x10, TRUE
      (0x7bf5d6..0x7bf62d);
  set + bright==0 -> rgbInv = ~add per channel, nShiftBack=8, TRUE
      (0x7bf630..0x7bf674);
  clear + bright!=0 -> uniform ~bright, nShiftBack=8, TRUE
      (0x7bf67b..0x7bf69e);
  clear + bright==0 -> {1,1,1}, nShiftBack=0, FALSE -- eax stays 0 from
      xor eax,eax at 0x7bf596 and arm 4 never writes it
      (0x7bf6a1..0x7bf6bc).
Add-color channels: R=byte[affect+4], G=byte[affect+5],
B=dword[affect+4]>>0x10 (shr eax,0x10 at 0x7bf60d).

No stubs: both sides walk the same fixture chain (g_pChitin cell ->
chitin -> pActiveEngine -> engine -> pVidMode), so the only trace
difference is ours' real GetCurrentVideoMode call frame vs the exe's
inline -- state-equal by design.  rgbInv / nShiftBack are seeded
garbage so a partial overwrite shows; vm+0xA9 (gamma) and
affect+8 (light color) are seeded with distinct garbage they must not
read.
"""

import struct

CASE = {
    'name': 'CVidPalette::GetAdd',
    'short': 'GetAdd: 3d/flag8 bright gate + 0x40000 x bright arm matrix',
    'exe': 0x7BF590,
    'ours': ('map', '?GetAdd@CVidPalette@@QAEHAAUCVIDPALETTE_COLOR@@PAUCVIDIMG_PALETTEAFFECT@@AAHI@Z'),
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
    sback = blk_alloc(4)
    fblk = blk_alloc(4)
    this = blk_alloc(0x24)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('rgbInv', rgbv, 4, 'ref'), ('pAffect', aff, 4, 'ref'),
                 ('nShiftBack', sback, 4, 'ref'), ('dwFlags', fblk, 4, 'val')])
    m.set_arg('dwFlags', 0, struct.pack('<I', inp['flags']))
    # chitin: garbage fill, 3d flag + pActiveEngine
    m.uc.mem_write(chitin, b'\x99' * 0x1000)
    m.uc.mem_write(chitin + 0x91C, struct.pack('<I', inp['is3d']))
    # pre-writes: chitin->pActiveEngine->pVidMode chain (not write-tracked)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + 0x3C4, struct.pack('<I', eng))
    m.uc.mem_write(eng, b'\x77' * 0x40)
    m.uc.mem_write(eng + 4, struct.pack('<I', vm))
    # CVidMode: brightness at +0xA8, gamma +0xA9 left as unread garbage
    m.uc.mem_write(vm, b'\x66' * 0x100)
    m.uc.mem_write(vm + 0xA8, struct.pack('<B', inp['bright']))
    m.uc.mem_write(vm + 0xA9, b'\x42')
    # rgbInv / nShiftBack seeded garbage -- full overwrite required
    m.uc.mem_write(rgbv, b'\x99' * 12)
    m.uc.mem_write(sback, b'\x99' * 4)
    # CVIDIMG_PALETTEAFFECT: rgbAddColor at +4 (R/G/B), light color +8
    m.uc.mem_write(aff, b'\x55' * 0x20)
    m.uc.mem_write(aff + 4, struct.pack('<I', inp['add']))
    m.uc.mem_write(aff + 8, struct.pack('<I', 0xAABBCCDD))
    return m


SETS = {
    # 0x40000 set, bright nonzero -> per-channel (~bright)*(~add), shift 16
    'set-bright-mul': dict(flags=0x00040000, is3d=0, bright=0x33, add=0x00123456),
    # 3d + flag8 forces bright 0 despite vm+0xA8=0x77 -> ~add arm, shift 8
    'set-3d-zero-bright': dict(flags=0x00040008, is3d=1, bright=0x77, add=0x00123456),
    # clear + bright 0 -> {1,1,1}, shift 0, FALSE
    'clear-no-bright': dict(flags=0x00000000, is3d=0, bright=0x00, add=0x00123456),
    # clear + bright nonzero -> uniform ~bright, shift 8, TRUE
    'clear-uniform': dict(flags=0x00000010, is3d=0, bright=0x33, add=0x00123456),
    # bright 0xFF -> ~bright = 0 products wrap to 0, shift 16
    'set-bright-max': dict(flags=0x00040000, is3d=0, bright=0xFF, add=0x00FFFFFF),
    # 3d + flag8, no 0x40000, add 0 -> {1,1,1} FALSE despite vm bright
    'clear-3d-shortcircuit': dict(flags=0x00000008, is3d=1, bright=0x33, add=0x00000000),
}
