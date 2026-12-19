"""0x79D050 CVidInf::FXLock.

Differential check for the FX-surface lock (thiscall, CRect& rFXRect
@S+4, DWORD dwFlags @S+8, returns BOOL).  exe shape (0x79d050-0x79d0f2):

  * *rFXRect (4 dwords) -> [this+0x160] m_rLockedRect @0x79d05a-73 --
  BEFORE the 3d test, so the copy happens on every arm.
  * g_pChitin (0x8cf6d8) -> [chitin+0x91c] m_bIs3dAccelerated set ->
  return TRUE @0x79d08d (no assert, no dwSize write, no call).
  * clear path: [this+0x118] lpSurface NON-NULL -> UTIL_ASSERT "lp
  surface already locked": push 0 / 0x8ba5e8 / 0x8ba324 / 0x1ee1
  (line 7905) + call CUtil::UtilAssert 0x780c00 @0x79d0ab (je 0x79d0b3
  skips it when lpSurface == NULL).
  * then the ARG-SLOT PUN, @0x79d0b3-0x79d0c1: dwFlags read from
  [esp+0x10]; lea edx,[esp+0xc] = the ADDRESS of arg1's stack slot
  (esp = esp0-8 after the prologue pushes); push ecx, push edx,
  virtual call [vtbl+0xc4] = the REAL BOOL GetFXSurface(INT&, DWORD)
  0x79c5f0 (slot +0xc4 on BOTH sides -- this case plants it in a fake
  vtable and every neighbour slot is a tripwire).  GetFXSurface writes
  the chosen surface index (or -1) INTO that stack slot, overwriting
  arg1; a FALSE return pops through to ret 8 with no dwSize write and
  no LockSurface call.
  * on TRUE @0x79d0d0-0x79d0e5: [this+0xf4] m_SurfaceDesc.dwSize =
  0x6c @0x79d0da, then mov eax,[esp+0x14] @0x79d0e0 -- the SAME slot
  re-read (esp = esp0-0x10 after the two LockSurface pushes) as
  LockSurface's nIndex -- thiscall CVidMode::LockSurface(nIndex,
  &m_SurfaceDesc, rFXRect) 0x799fa0 @0x79d0e5; neg/sbb/neg BOOL-ize;
  ret 8.

  ours (src/CVidInf.cpp FXLock): identical order -- copy -> 3d ->
  assert (same polarity) -> INT nSurface; if (!GetFXSurface(nSurface,
  dwFlags)) return FALSE -> dwSize = sizeof(DDSURFACEDESC) ->
  !!LockSurface(nSurface, &m_SurfaceDesc, rFXRect).  ours uses a named
  local where the exe puns the arg1 slot; the pun's semantics
  (GetFXSurface's out-write feeds LockSurface's nIndex) are pinned by
  the LockSurface stub's RECORDED ARGS: the recorded first arg must be
  the same index on both sides.

  The REAL GetFXSurface runs on both sides; the assert arm is driven
  noreturn/masked per the c799fa0 assert-fire pattern (UtilAssert
  arg_masks [0,0,0,None]); LockSurface is stubbed with recorded args
  + a 'rets' knob (terminal value decides the BOOL).
"""

import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CVidInf::FXLock',
    'short': 'c79d050',
    'exe': 0x79D050,
    'ours': 'CVidInf::FXLock',
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'ls_orig': 0x799FA0,
        'ls_ours': ('map',
                    '?LockSurface@CVidMode@@QAEHIPAUDDSURFACEDESC@@'
                    'ABVCRect@@@Z'),
        'gfx_orig': 0x79C5F0,
        'gfx_ours': ('map', '?GetFXSurface@CVidInf@@UAEHAAHI@Z'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u32',
}

FAKELP = 0x51510010    # non-NULL m_SurfaceDesc.lpSurface sentinel
FAKE2 = 0x51510020     # pSurfaces[2]
FAKE3 = 0x51510030     # pSurfaces[3]
TRIPWIRE = 0x51510040  # every fake-vtable slot except +0xc4

# keys: d3d / mirror (chitin booleans), flags (dwFlags arg), lp
# (m_SurfaceDesc.lpSurface -- NON-NULL fires the assert), s2/s3
# (pSurfaces[2]/[3] -- both NULL makes GetFXSurface return FALSE),
# rets (LockSurface return sequence).
SETS = {
    # normal: no mirror, pSurfaces[2] live -> GetFXSurface -> 2 ->
    # LockSurface(2) DD_OK -> TRUE.
    'fxlock-ok':   dict(d3d=0, mirror=0, flags=0, lp=0, rets=(0,)),
    # LockSurface returns DDERR -> FALSE; same call/write stream.
    'fxlock-fail': dict(d3d=0, mirror=0, flags=0, lp=0,
                        rets=(0x887601C2,)),
    # both pSurfaces[2]/[3] NULL -> the REAL GetFXSurface returns
    # FALSE (index -1) -> FXLock FALSE: NO dwSize write, NO
    # LockSurface call.
    'getfx-false': dict(d3d=0, mirror=0, flags=0, lp=0, s2=0, s3=0,
                        rets=(0,)),
    # mirror + flags 0x30 -> GetFXSurface picks pSurfaces[3] ->
    # LockSurface(3).
    'fxlock-s3':   dict(d3d=0, mirror=1, flags=0x30, lp=0, rets=(0,)),
    # flags 0x100: bit 0x30 clear -> back to pSurfaces[2].
    'flags-edge':  dict(d3d=0, mirror=1, flags=0x100, lp=0, rets=(0,)),
    # 3d arm: TRUE right after the m_rLockedRect copy -- no assert
    # (even with lpSurface non-NULL), no dwSize write, no call.
    'threed':      dict(d3d=1, mirror=0, flags=0, lp=FAKELP,
                        rets=(0,)),
    # lpSurface non-NULL: both sides terminate AT the UtilAssert call
    # (noreturn stubs, masked args -> EQUAL; see the c799fa0 case).
    'assert-fire': dict(d3d=0, mirror=0, flags=0, lp=FAKELP,
                        rets=(0,)),
}


def _nested(pdb, path):
    # CVidMode members (m_SurfaceDesc, m_nSurfaces, pSurfaces) live on
    # the primary base at 0; ours' PDB may file them under CVidInf or
    # under CVidMode (absolute offsets either way).
    try:
        return layout.nested_offset(pdb, 'CVidInf', path)
    except KeyError:
        return layout.nested_offset(pdb, 'CVidMode', path)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)
    # CChitin stand-in: m_bIs3dAccelerated and m_bUseMirrorFX (exe
    # +0x91c / +0x178); g_pChitin points here.
    chitin = blk_alloc(0x1000)
    rect = blk_alloc(0x10)
    psurf = blk_alloc(16)
    # fake CVidInf vtable: 0x100 bytes of tripwire slots with the REAL
    # GetFXSurface planted at +0xc4 (the slot both sides dispatch).
    fvt = blk_alloc(0x100)
    # dwFlags travels as a 'val' arg.
    flagscell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                [('rFXRect', rect, 4, 'ref'),       # CRect&
                 ('dwFlags', flagscell, 4, 'val')])
    for k, v in ((0x00, 0x10), (0x04, 0x20), (0x08, 0x30),
                 (0x0C, 0x40)):
        m.uc.mem_write(rect + k, pack('<I', v))

    if side == 'orig':
        o = {'d3d': 0x91C, 'mirror': 0x178, 'lpsurface': 0x118,
             'desc': 0xF4, 'locked': 0x160, 'nsurf': 0x9C,
             'psurf': 0xA0}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets(pdb, 'CVidInf')
        o = {
            'd3d': layout.nested_offset(pdb, 'CChitin',
                                        ('cVideo', 'm_bIs3dAccelerated')),
            'mirror': layout.nested_offset(pdb, 'CChitin',
                                           ('m_bUseMirrorFX',)),
            'lpsurface': _nested(pdb, ('m_SurfaceDesc', 'lpSurface')),
            'desc': oo['m_SurfaceDesc'][0],
            'locked': oo['m_rLockedRect'][0],
            'nsurf': _nested(pdb, ('m_nSurfaces',)),
            'psurf': _nested(pdb, ('pSurfaces',)),
        }

    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + o['d3d'], pack('<I', inp.get('d3d', 0)))
    m.uc.mem_write(chitin + o['mirror'],
                   pack('<I', inp.get('mirror', 0)))
    m.uc.mem_write(vm + o['lpsurface'], pack('<I', inp.get('lp', 0)))
    m.uc.mem_write(vm + o['nsurf'], pack('<I', 4))
    m.uc.mem_write(vm + o['psurf'], pack('<I', psurf))
    # The REAL GetFXSurface reads pSurfaces[2] at [edx+8] and
    # pSurfaces[3] at [edx+0xc] (0x79c6a4 / 0x79c6b2); slots [0]/[1]
    # stay zero.
    m.uc.mem_write(psurf, pack('<4I', 0, 0,
                               inp.get('s2', FAKE2),
                               inp.get('s3', FAKE3)))
    m.uc.mem_write(vm + 0, pack('<I', fvt))
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(fvt + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(fvt + 0xC4, pack('<I', addrs['gfx_' + side]))
    m.uc.mem_write(flagscell, pack('<I', inp.get('flags', 0)))

    # LockSurface: thiscall 3 stack args (nIndex, &m_SurfaceDesc,
    # &rFXRect), callee pops 0xC (exe ret 0xc at 0x799fa0's epilogue);
    # 'rets' drives the call-stream sequence, the terminal value
    # decides the BOOL.
    m.add_stub({
        'name': 'CVidMode::LockSurface', 'kind': 'func',
        'addr': addrs['ls_' + side], 'conv': 'thiscall', 'nargs': 3,
        'pop': 0xC, 'arg_masks': [None, None, None],
        'rets': list(inp['rets']),
        'default': {'ret': 0},
    })
    # UtilAssert: noreturn on BOTH sides; per-side literals masked
    # (line / file / cond), the NULL text arg exact.
    m.add_stub({
        'name': 'CUtil::UtilAssert', 'kind': 'func',
        'addr': addrs['ua_' + side], 'conv': 'cdecl', 'nargs': 4,
        'pop': 0, 'arg_masks': [0, 0, 0, None], 'noreturn': True,
    })
    # tripwire: any fake-vtable dispatch other than +0xc4 lands here
    # (same guest address both sides, so the call streams still
    # compare EQUAL -- and scream in the recorded stream).
    m.add_stub({
        'name': 'vtable tripwire', 'kind': 'func', 'addr': TRIPWIRE,
        'conv': 'cdecl', 'nargs': 0, 'pop': 0, 'default': {'ret': 0},
    })
    return m
