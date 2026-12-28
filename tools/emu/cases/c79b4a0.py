"""0x79B4A0 CVidInf::CreateSurfaces.

Differential check for the surface-array builder (thiscall, 1 stack arg
BOOLEAN bFullscreen, ret 4).  exe shape (0x79b4a0-0x79bde5; the body has
NO malloc/free/memset calls -- pSurfaces [this+0xa0] and m_pVRamSurfaces
[this+0x678] arrive allocated from the caller):

  * rep stosd zeroes the DDSURFACEDESC local; [this+0x14] (field_14)=FALSE;
    ddsd.dwSize=0x6c; fs caps VIDEOMEMORY|PRIMARY|FLIP|COMPLEX (0x4218) +
    dwBackBufferCount=1, windowed caps VIDEOMEMORY|PRIMARY (0x4200).
  * CreateSurface(&ddsd, &pSurfaces[FRONT], NULL) dd2 vt 0x18 (COM stdcall:
    slot0 dd2 / slot1 &ddsd / slot2 &out / slot3 NULL).  fail @0x79b550 ->
    field_14=TRUE, caps 0x218 (win 0x200) -> retry @0x79b58e (out
    &pSurfaces[FRONT]); double-fail @0x79b5aa -> pSurfaces[FRONT]=NULL,
    CString dtor 0x7fcc1a, return FALSE.
  * GetDisplayMode(&ddsd) dd2 vt 0x30 (slot1=&ddsd; fills ddsd+8 dwHeight /
    +0xc dwWidth); [gch+0x100]/[gch+0x104] = dwWidth/dwHeight @0x79b5de;
    SetRenderCount(2 fs&&!field_14 else 1) chitin vt 0xd8 (immediate push).
  * windowed arm: BACK CreateSurface @0x79b6b2 caps 0x4040, retry @0x79b6e0
    caps 0x840, double-fail -> CheckResults(0x799f40) + pSurfaces[BACK]=NULL
    + FALSE -- unreachable here (shared front CS fails first under the
    uniform cs_hr knob).  fs arm: GetAttachedSurface(&caps,&pSurfaces[BACK])
    surf vt 0x30 (slot2=&out stdcall); fail -> pSurfaces[BACK]=NULL + FALSE.
  * GetPixelFormat(&ddpf) surf vt 0x54 (slot1=&ddpf stdcall, ddpf local with
    dwSize=0x20); fail -> return FALSE.  ParsePixelFormat this vt 0x10c
    (stubbed -> m_dwGBitMask stays 0 -> all colorkey words 0).  SURFACE_4/5/
    2/3/6/7 CreateSurface + SetColorKey (surf vt 0x74) pairs under the 16bpp/
    softblit/mirror arms (bpp=32 -> VIDEOMEMORY caps, no mirror: m_bUseMirrorFX
    reads zero from the chitin block on both sides).
  * VRAM loops @0x79bc41: for m_nVRamSurfaces ([this+0x67c]) 0..word_8BA320
    (100) && < 780 && hr==OK -> CreateSurface(&ddsd, &m_pVRamSurfaces[i])
    through the [this+0x678] POINTER (fixture plants a 780-slot block);
    loop 2 runs to 780 when m_nVRamSurfaces==100 and bpp!=16 -- ~780 CS
    calls, all succeed under cs_hr=0.
  * CString("") temp (ctor 0x7fcc88) -> LoadFogOWarSurfaces this vt 0xe8
    (virtual, real body is row 0x79E550, stubbed) -> return TRUE.

ours (src/CVidInf.cpp:210, marker // 0x79B4A0): same statements in the
same order -- field_14 :216, caps :221/:225, FRONT CS :228/:237, fs retry
caps :232, double-fail :239, GetDisplayMode :244, screen w/h :246/:247,
SetRenderCount :249/:252, GetAttachedSurface :259, win BACK CS :270/:274,
CheckResults :276 (unreachable arm), GetPixelFormat :285, ParsePixelFormat
:290, SURFACE pairs :315-:434, VRAM loops :447/:454, LoadFogOWarSurfaces
:467, return TRUE :469.

Fixture notes:
- COM wrapper alignment (row-1 precedent): exe DDRAW methods are COM
  stdcall (object slot0), ours dispatch equivalent methods as thiscall
  (receiver ecx) -- per-side conv/nargs/pop, one shared hook per method.
  Vtable slots also differ per side: dd2 CS 0x18/0x28, GDM 0x30/0x1c;
  surf GAS 0x30/0x1c, GPF 0x54/0x28, SCK 0x74/0x20 (exe/ours).
  Stub 'writes' slots index stack args EXCLUDING the receiver, so the
  out-param slot is orig 2 / ours 1 for CreateSurface and
  GetAttachedSurface, orig 1 / ours 0 for GetDisplayMode and
  GetPixelFormat.
- pSurfaces / m_pVRamSurfaces are PLANTED (not malloc'd): [this+psurf]=
  psarr (9 slots, zeroed), [this+pvram]=vram (780 slots); the code's own
  stores and the CS 'writes' land inside those blocks.  Block addresses
  are allocation-order deterministic, so stub write values (the fake
  `surf` pointer) compare EQUAL across sides; stack-local pointers
  normalize to the machine's STACK* token.
- LoadFogOWarSurfaces: fake this-vtable slot 0xe8 both sides (ours'
  vtable is planted too).  CString ctor/dtor stubbed per side
  (exe real addresses 0x7fcc88 / 0x7fcc1a; ours map-resolved bodies
  ??0CString@@QAE@PBD@Z / ??1CString@@QAE@XZ -- all inline_ok, ret 0);
  ours' ddsd init may route through the CRT memset import (inline_ok).
- g_pChitin plant: exe global 0x8cf6d8 / ours ('map') static -- image
  writes stay RAW per side, so these sets land EQUAL(state).
- All offsets ours-side come from layout (never pinned): CVidInf
  m_nSurfaces/pSurfaces/m_pVRamSurfaces/m_nVRamSurfaces via our_offsets,
  cVideo m_pDirectDraw2 / m_nBpp via nested_offset.  Exe offsets are the
  frozen PDB values (nsurf 0x9c / psurf 0xa0 / pvram 0x678 / nvram 0x67c
  / dd2 0x930 / bpp word 0x7ea).
"""
from pathlib import Path
from struct import pack, unpack

import layout

TRIPWIRE = 0x51510010

CASE = {
    'name': 'CVidInf::CreateSurfaces',
    'short': 'c79b4a0',
    'exe': 0x79B4A0,
    'ours': 'CVidInf::CreateSurfaces',
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,      # vtable +0; members through m_nVRamSurfaces 0x67c
    'members': (),
    'field_mapped': False,   # exe offsets frozen; ours via layout
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'csctor_orig': 0x7FCC88,   # CString::CString(char const*)
        'csdtor_orig': 0x7FCC1A,   # CString::~CString
        'csctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'memset_ours': ('import', 'memset'),
    },
    'returns': 'u32',
    'vptr_norm': True,
}

# exe CVidInf / CChitin offsets (frozen PDB values)
_EXE_OFFS = {'nsurf': 0x9C, 'psurf': 0xA0, 'pvram': 0x678, 'nvram': 0x67C,
             'dd2': 0x930, 'bpp': 0x7EA}

_OFFS = {}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets(pdb, 'CVidInf')
        ncv = lambda path: layout.nested_offset(pdb, 'CChitin', path)
        off = {
            'nsurf': oo['m_nSurfaces'][0],
            'psurf': oo['pSurfaces'][0],
            'pvram': oo['m_pVRamSurfaces'][0],
            'nvram': oo['m_nVRamSurfaces'][0],
            'dd2': ncv(('cVideo', 'm_pDirectDraw2')),
            'bpp': ncv(('cVideo', 'm_nBpp')),
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


# hook guest addresses (STUB_PAGE + these) -- explicit so stub
# registration order never moves a target.
_HK_CS = 0x100    # IDirectDraw2::CreateSurface           dd2 vt 0x18
_HK_GDM = 0x110   # IDirectDraw2::GetDisplayMode          dd2 vt 0x30
_HK_SRC = 0x120   # CChitin::SetRenderCount               chitin vt 0xd8
_HK_GAS = 0x130   # IDirectDrawSurface::GetAttachedSurface surf vt 0x30
_HK_GPF = 0x140   # IDirectDrawSurface::GetPixelFormat    surf vt 0x54
_HK_SCK = 0x150   # IDirectDrawSurface::SetColorKey       surf vt 0x74
_HK_PPF = 0x160   # CVidInf::ParsePixelFormat (virtual)   this vt 0x10c
_HK_LFOW = 0x170  # CVidInf::LoadFogOWarSurfaces (virtual) this vt 0xe8

# 32-byte DDPIXELFORMAT GetPixelFormat plants: dwSize 0x20, DDPF_RGB,
# bpp 32, R/G/B masks 0xff0000/0xff00/0xff, alpha 0.
_DDPF = [(0x20, 4), (0x40, 4), (0, 4), (32, 4),
         (0xFF0000, 4), (0xFF00, 4), (0xFF, 4), (0, 4)]  # lint: ok -- DDPIXELFORMAT R/G/B masks, not addresses

GDM_W, GDM_H = 0x100, 0x40   # ddsd dwWidth (+0xc) / dwHeight (+8)

# arg_masks lists are [receiver(None), mask-per-stack-arg]; byte/word
# params mask at declared width, pointers stay None (locals normalize to
# the STACK* token, blocks to deterministic blk offsets).
SET_LIST = (
    # windowed: SetRenderCount(1) + win BACK CreateSurface chain.
    {'key': 'win-happy', 'bl': 0, 'cs_hr': 0, 'gas_hr': 0, 'gpf_hr': 0},
    # fullscreen: SetRenderCount(2) + fs GetAttachedSurface chain.
    {'key': 'fs-happy', 'bl': 1, 'cs_hr': 0, 'gas_hr': 0, 'gpf_hr': 0},
    # first CreateSurface fails -> field_14 = TRUE + caps 0x218 retry,
    # retry fails too -> pSurfaces[FRONT] = NULL + CString dtor + FALSE.
    # THE CONTROL-FLOW FLIP SET (prove reach with --verbose).
    {'key': 'fs-csfail', 'bl': 1, 'cs_hr': 0x88760000,
     'gas_hr': 0, 'gpf_hr': 0},
    # fs GetAttachedSurface fails -> pSurfaces[BACK] = NULL + dtor + FALSE.
    {'key': 'fs-gasfail', 'bl': 1, 'cs_hr': 0, 'gas_hr': 0x88760022,
     'gpf_hr': 0},
    # GetPixelFormat fails -> FALSE (no NULL store -- ours :286 matches).
    {'key': 'gpf-fail', 'bl': 1, 'cs_hr': 0, 'gas_hr': 0,
     'gpf_hr': 0x88760036},
    # DECIDING SET for the VRAM loop-1 caps arm (exe 0x79bbf4..0x79bc2d):
    # bpp 16 + m_bSoftBlt ONLY (chitin+0x7f5 = cVidBlitter+3).  The exe
    # reads the blt pair [0x7f5]/[0x7f3] here (0x79bc07/0x79bc11) -- the
    # same pair as the loop-2 gate (0x79bce8/0x79bcf6) -- and sets caps
    # 0x840 (SYSTEMMEMORY|OFFSCREENPLAIN) at 0x79bc1b.  Pre-fix ours read
    # the src-key pair (m_bSoftSrcKeyBlt||m_bSoftSrcKeyBltFast) -> caps
    # 0x40 -> stack DIFF at the ddsd dwCaps ([esp+0x8c]).  Everything else
    # (SURFACE_4/5/2/6 caps arms) reads the src-key pair on BOTH sides, so
    # only the VRAM caps dword diverges.  m_bSoftBlt=1 also skips loop 2
    # identically both sides (gate 0x79bce8 vs ours :457-459).
    {'key': 'fs16-blt-soft', 'bl': 1, 'cs_hr': 0, 'gas_hr': 0, 'gpf_hr': 0,
     'bpp': 16, 'soft_blt': 1},
    # Mirror direction: bpp 16 + m_bSoftSrcKeyBlt ONLY (chitin+0x7f4 =
    # cVidBlitter+2).  Exe VRAM caps stays 0x40 (blt pair reads 0);
    # SURFACE_4/5/2/6 arms take the SYSTEMMEMORY arm both sides.
    {'key': 'fs16-srckey-soft', 'bl': 1, 'cs_hr': 0, 'gas_hr': 0,
     'gpf_hr': 0, 'bpp': 16, 'soft_srckey': 1},
)

SETS = {s['key']: {k: v for k, v in s.items() if k != 'key'}
        for s in SET_LIST}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE

    BLK_PTR[0] = BLK_LO

    o = _build_offsets(side, pe)
    hr_ok = (inp['cs_hr'] == 0)
    gas_ok = (inp['gas_hr'] == 0)
    gpf_ok = (inp['gpf_hr'] == 0)

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1000)
    dd2 = blk_alloc(0x10)
    psarr = blk_alloc(0x24)   # 9 IDirectDrawSurface* slots, caller-allocated
    vram = blk_alloc(0x1000)  # 780 m_pVRamSurfaces slots, caller-allocated
    surf = blk_alloc(0x40)    # the one fake surface object
    blcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bFullscreen', blcell, 4, 'val')])
    m.uc.mem_write(blcell, pack('<I', inp['bl']))

    # cs_action echo slots: HEAP region (preseed_heap), so the recorded
    # caps writes replay into final_state and a wrong caps choice DIFFs
    # instead of hiding as EQUAL(state) behind an 'other'-region write.
    # ONE slot per CreateSurface call (cs_seen counter, same call order on
    # both sides): a single slot lets the LAST call's caps overwrite the
    # divergent loop-1 choice -- 0x79B4A0 fs16-srckey-soft ended EQUAL(state)
    # that way (loop-2 re-capped both sides 0x40 after loop-1 split
    # 0x40/0x840).
    echo = m.preseed_heap(4096, b'\0' * 4096, 1)
    cs_seen = [0]

    # caller-provided state: pSurfaces + m_pVRamSurfaces pointers, dd2,
    # bpp word (default 32: skips the 16bpp soft-blitter arms; everything
    # else zero, which also zeroes m_dwGBitMask ([this+0x1c], colorkey
    # source) and the soft-blt/mirror flags both sides test).
    m.uc.mem_write(this + o['psurf'], pack('<I', psarr))
    m.uc.mem_write(this + o['pvram'], pack('<I', vram))
    m.uc.mem_write(chitin + o['dd2'], pack('<I', dd2))
    m.uc.mem_write(chitin + o['bpp'], pack('<H', inp.get('bpp', 32)))
    if inp.get('soft_blt'):
        # chitin+0x7f5 = cVidBlitter+3 = m_bSoftBlt (cVidBlitter at
        # CVideo+8; +11 from m_nBpp holds both sides' own layout offsets).
        m.uc.mem_write(chitin + o['bpp'] + 11, pack('<B', inp['soft_blt']))
    if inp.get('soft_srckey'):
        # chitin+0x7f4 = cVidBlitter+2 = m_bSoftSrcKeyBlt.
        m.uc.mem_write(chitin + o['bpp'] + 10, pack('<B', inp['soft_srckey']))
    if side == 'orig':
        m.uc.mem_write(0x8CF6D8, pack('<I', chitin))
    else:
        m.uc.mem_write(addrs['gpchitin_ours'], pack('<I', chitin))

    # fake this-vtable: ParsePixelFormat 0x10c + LoadFogOWarSurfaces 0xe8.
    fvt = blk_alloc(0x140)
    for slot in range(0, 0x140, 4):
        m.uc.mem_write(fvt + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(fvt + 0x0E8, pack('<I', STUB_PAGE + _HK_LFOW))
    m.uc.mem_write(fvt + 0x10C, pack('<I', STUB_PAGE + _HK_PPF))
    m.uc.mem_write(this, pack('<I', fvt))

    # fake chitin-vtable: only SetRenderCount (0xd8) live.
    cvt = blk_alloc(0x100)
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(cvt + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(cvt + 0xD8, pack('<I', STUB_PAGE + _HK_SRC))
    m.uc.mem_write(chitin, pack('<I', cvt))

    # fake dd2-vtable: CreateSurface / GetDisplayMode.  Slot maps differ
    # per side (exe COM stdcall vtable vs ours' rebuilt vtable):
    #   CreateSurface  exe 0x18 / ours 0x28
    #   GetDisplayMode exe 0x30 / ours 0x1c
    dvt = blk_alloc(0x60)
    for slot in range(0, 0x60, 4):
        m.uc.mem_write(dvt + slot, pack('<I', TRIPWIRE))
    if side == 'orig':
        m.uc.mem_write(dvt + 0x18, pack('<I', STUB_PAGE + _HK_CS))
        m.uc.mem_write(dvt + 0x30, pack('<I', STUB_PAGE + _HK_GDM))
    else:
        m.uc.mem_write(dvt + 0x28, pack('<I', STUB_PAGE + _HK_CS))
        m.uc.mem_write(dvt + 0x1C, pack('<I', STUB_PAGE + _HK_GDM))
    m.uc.mem_write(dd2, pack('<I', dvt))

    # fake surface-vtable -- slot maps differ per side:
    #   GetAttachedSurface exe 0x30 / ours 0x1c
    #   GetPixelFormat     exe 0x54 / ours 0x28
    #   SetColorKey        exe 0x74 / ours 0x20
    svt = blk_alloc(0x100)
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(svt + slot, pack('<I', TRIPWIRE))
    if side == 'orig':
        m.uc.mem_write(svt + 0x30, pack('<I', STUB_PAGE + _HK_GAS))
        m.uc.mem_write(svt + 0x54, pack('<I', STUB_PAGE + _HK_GPF))
        m.uc.mem_write(svt + 0x74, pack('<I', STUB_PAGE + _HK_SCK))
    else:
        m.uc.mem_write(svt + 0x1C, pack('<I', STUB_PAGE + _HK_GAS))
        m.uc.mem_write(svt + 0x28, pack('<I', STUB_PAGE + _HK_GPF))
        m.uc.mem_write(svt + 0x20, pack('<I', STUB_PAGE + _HK_SCK))
    m.uc.mem_write(surf, pack('<I', svt))

    # out-param 'writes' slots index stack args EXCLUDING the receiver:
    # COM stdcall slot0 is the COM object, thiscall slot0 is the first
    # real argument -- hence the orig/ours split below.
    cs_out = 2 if side == 'orig' else 1
    gas_out = 2 if side == 'orig' else 1
    gdm_out = 1 if side == 'orig' else 0
    gpf_out = 1 if side == 'orig' else 0

    # IDirectDraw2::CreateSurface(dd2, &ddsd, &out, 0) / ours
    # CreateSurface(&ddsd, &out, 0): on success plants surf into the
    # caller's out slot (~790 calls in the happy sets via the VRAM
    # loops).  THE FLIPPED STUB (fs-csfail ret != 0).  The spec's
    # 'default' below documents the declarative contract; the ACTION
    # callable supersedes it and replicates it exactly (same ret, same
    # *out plant, rec = _rec_args so the call record shape is the plain
    # stub's) PLUS one additive echo (see cs_action).
    CS_SPEC = {
        'name': 'IDirectDraw2::CreateSurface', 'kind': 'func',
        'addr': STUB_PAGE + _HK_CS,
        'conv': 'stdcall' if side == 'orig' else 'thiscall',
        'nargs': 4 if side == 'orig' else 3,
        'pop': 16 if side == 'orig' else 12,
        'arg_masks': [None] * (5 if side == 'orig' else 4),
        'default': {'ret': inp['cs_hr'],
                    'writes': ([(cs_out, [(surf, 4)])] if hr_ok else [])},
    }

    def cs_action(mch, raw):
        # Declarative contract: ret = cs_hr; on success plant surf into
        # *out.  PLUS the ADDITIVE ECHO: the caps choice the body makes
        # lands in the caller's stack local ddsd.dwCaps (exe [esp+0x8c] =
        # ddsd+0x68) -- a stack write the non-strict comparison drops, so
        # a wrong member pair in the 16bpp VRAM caps arm (exe 0x79bc07/
        # 0x79bc11 read the BLT pair, ours read the SRC-KEY pair) read
        # EQUAL.  Echo the caller's ddsd dwCaps into the planted surf
        # slot echo[call#] (preseed_heap: a HEAP-region block, so
        # final_state replays the recorded write and a value difference is
        # a real DIFF; a blk_alloc block records as region 'other', which
        # final_state skips -- the choice then reads EQUAL(state) with the
        # diff buried in the verbose write-seq only).  raw[1] is &ddsd on
        # both sides
        # (exe stdcall raw = [dd2, &ddsd, &out, 0]; ours thiscall raw =
        # [this, &ddsd, &out]).
        # NOTE the out slot: the declarative 'writes' slots index STACK
        # args (receiver excluded) -- in raw the ours receiver shifts
        # everything by one, so &out is raw[cs_out] (exe) / raw[cs_out+1]
        # (ours).  Writing raw[cs_out] on ours would plant surf into the
        # caller's own ddsd.dwSize.
        if hr_ok:
            caps = unpack('<I', mch.uc.mem_read(raw[1] + 0x68, 4))[0]
            outp = raw[cs_out] if side == 'orig' else raw[cs_out + 1]
            slot = echo + 4 * (cs_seen[0] % 1024)
            cs_seen[0] += 1
            mch.uc.mem_write(slot, pack('<I', caps))
            mch._rec_write_bytes(slot, pack('<I', caps))
            mch.uc.mem_write(outp, pack('<I', surf))
            mch._rec_write_bytes(outp, pack('<I', surf))
        return inp['cs_hr'], mch._rec_args(CS_SPEC, raw)

    CS_SPEC['action'] = cs_action

    for stub in (
        CS_SPEC,
        # IDirectDraw2::GetDisplayMode(dd2, &ddsd): dwSize 0, dwHeight at
        # +8, dwWidth at +0xc of the descriptor.
        {'name': 'IDirectDraw2::GetDisplayMode', 'kind': 'func',
         'addr': STUB_PAGE + _HK_GDM,
         'conv': 'stdcall' if side == 'orig' else 'thiscall',
         'nargs': 2 if side == 'orig' else 1,
         'pop': 8 if side == 'orig' else 4,
         'arg_masks': [None] * (3 if side == 'orig' else 2),
         'default': {'ret': 0,
                     'writes': [(gdm_out, [(0, 4), (8, 4),
                                           (GDM_H, 4), (GDM_W, 4)])]}},
        # CChitin::SetRenderCount(BYTE): windowed 1 / fullscreen 2,
        # immediate pushes on both sides; masked at byte width.
        {'name': 'CChitin::SetRenderCount', 'kind': 'func',
         'addr': STUB_PAGE + _HK_SRC, 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFF], 'rets': [0]},
        # IDirectDrawSurface::GetAttachedSurface(FRONT, &caps, &out) /
        # ours GetAttachedSurface(&caps, &out): success plants surf into
        # pSurfaces[BACK].
        {'name': 'IDirectDrawSurface::GetAttachedSurface', 'kind': 'func',
         'addr': STUB_PAGE + _HK_GAS,
         'conv': 'stdcall' if side == 'orig' else 'thiscall',
         'nargs': 3 if side == 'orig' else 2,
         'pop': 12 if side == 'orig' else 8,
         'arg_masks': [None] * (4 if side == 'orig' else 3),
         'default': {'ret': inp['gas_hr'],
                     'writes': ([(gas_out, [(surf, 4)])] if gas_ok else [])}},
        # IDirectDrawSurface::GetPixelFormat(BACK, &ddpf) / ours
        # GetPixelFormat(&ddpf): fills the 8 dwords of the local ddpf.
        {'name': 'IDirectDrawSurface::GetPixelFormat', 'kind': 'func',
         'addr': STUB_PAGE + _HK_GPF,
         'conv': 'stdcall' if side == 'orig' else 'thiscall',
         'nargs': 2 if side == 'orig' else 1,
         'pop': 8 if side == 'orig' else 4,
         'arg_masks': [None] * (3 if side == 'orig' else 2),
         'default': {'ret': inp['gpf_hr'],
                     'writes': ([(gpf_out, _DDPF)] if gpf_ok else [])}},
        # IDirectDrawSurface::SetColorKey(recv, DDCKEY_SRCBLT, &key):
        # m_dwGBitMask planted 0 -> key values 0.
        {'name': 'IDirectDrawSurface::SetColorKey', 'kind': 'func',
         'addr': STUB_PAGE + _HK_SCK,
         'conv': 'stdcall' if side == 'orig' else 'thiscall',
         'nargs': 3 if side == 'orig' else 2,
         'pop': 12 if side == 'orig' else 8,
         'arg_masks': [None] * (4 if side == 'orig' else 3),
         'default': {'ret': 0}},
        # CVidInf::ParsePixelFormat(&ddpf) -- virtual, fake-vtable
        # dispatched on both sides, real body never runs.
        {'name': 'CVidInf::ParsePixelFormat', 'kind': 'func',
         'addr': STUB_PAGE + _HK_PPF, 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [None, None], 'rets': [0]},
        # CVidInf::LoadFogOWarSurfaces(CString) -- virtual (this vt 0xe8),
        # real body is row 0x79E550, out of scope here.  The by-value
        # CString temp arg diverges by compat layout (exe pushes the temp
        # object's stack address, ours pushes the compat CString's null
        # data ptr) -- width-0 mask records 0 on both sides.
        {'name': 'CVidInf::LoadFogOWarSurfaces', 'kind': 'func',
         'addr': STUB_PAGE + _HK_LFOW, 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [None, 0], 'rets': [0]},
    ):
        m.add_stub(stub)
    # catch-all for any unseeded fake-vtable slot: a stray dispatch
    # lands here (ret 0) instead of faulting on unmapped memory.
    m.add_stub({'name': 'TRIPWIRE (unseeded vtable slot)', 'kind': 'func',
                'addr': TRIPWIRE, 'conv': 'cdecl', 'nargs': 0,
                'pop': 0, 'default': {'ret': 0}})

    if side == 'orig':
        # exe-only real-address hooks: the CString("") temp ctor before
        # LoadFogOWarSurfaces and the dtor on every fail arm.  ours'
        # compat CString is header-inline (no calls), so inline_ok drops
        # these from the calls comparison.
        for stub in (
            {'name': 'CString::CString(char const*) (exe-only)', 'kind': 'code',
             'addr': addrs['csctor_orig'], 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [None], 'rets': [0],
             'inline_ok': True},
            {'name': 'CString::~CString (exe-only)', 'kind': 'code',
             'addr': addrs['csdtor_orig'], 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [None], 'rets': [0],
             'inline_ok': True},
        ):
            m.add_stub(stub)
    else:
        # ours calls an out-of-line CString ctor/dtor (through ILT thunks
        # 0x4161f8 / 0x42031f / 0x40c838, all jumping into the map-listed
        # bodies).  Stub the BODIES (map-resolved, never pinned): ret 0 is
        # fine -- the LFOW argument is the lea'd stack address, not the
        # ctor result -- and inline_ok drops them from the calls
        # comparison against the exe-only 0x7fcc88 / 0x7fcc1a stubs.
        for stub in (
            {'name': 'CString::CString(char const*) (ours)', 'kind': 'code',
             'addr': addrs['csctor_ours'], 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [None], 'rets': [0],
             'inline_ok': True},
            {'name': 'CString::~CString (ours)', 'kind': 'code',
             'addr': addrs['csdtor_ours'], 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [None], 'rets': [0],
             'inline_ok': True},
        ):
            m.add_stub(stub)
        # ours may also route its ddsd struct-init through the CRT memset
        # import (the exe inlines it as rep stos); cdecl, callee pops
        # nothing, inline_ok drops it from the calls comparison.
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'arg_masks': [None] * 3,
                    'ret': 0, 'inline_ok': True})

    return m
