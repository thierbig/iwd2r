"""0x7C5330 CVidCell::FXRender3d -- the 7-arg whole-frame FX draw
(ChVidImage3d.cpp; ours src/CVidCell.cpp:4406, read side by side
2026-12-28: same statement for statement).

exe (ret 0x1C, 7 stack args: nRefPtX, nRefPtY, &rFXRect, &rClip,
bDemanded BYTE, dwFlags, bAlphaValues):
prologue zeroes pt ([esp+0x1c]/[esp+0x20]); m_pFrame NULL -> virtual
GetFrame(**bDemanded**) -- 0x7C5353 `mov ecx,[esp+0x60]` (arg5) push +
`call dword ptr [eax+0x18]` (vtable slot 0x18); ret 0 -> epilogue FALSE
with NO Release and NO store (0x7C536A).  x/y = refPt - center
(FRAMEENTRY words w@0 h@2 cx@4 cy@6, word reads; y spilled to the
arg1 slot 0x7C539A and reloaded 0x7C541D).  size = {min(w, FX_WIDTH
[0x85DE54]), min(h, FX_HEIGHT [0x85DE50])} once (0x7C5394-0x7C53CA).

dwFlags & 0x40 -> pt = (x,y), r = SetRect(max(x, rClip.left) [0x7C5408
`jle`], max(y, rClip.top) [0x7C53FC `jg`], min(x+size.cx, rClip.right)
[0x7C53F5 `jl`], min(y+size.cy, rClip.bottom) [0x7C53EA `jl`]) -- all
four compares SIGNED, all against rClip (arg4, [esp+0x5c]); else r =
SetRect(pt, pt+size) (0x7C5423).  Both exe arms end in USER32!SetRect
[0x8474CC] stdcall pop 0x14 vs ours FULLY INLINED (compat CRect::SetRect
-> inline ::SetRect) -> one-sided stub, inline_ok, action
**write_args** stores args[1:5] through the rect pointer.  Then
r.NormalizeRect() -- exe OUT-OF-LINED to 0x802641 vs ours calling the
compat body (compat/mfc_geometry.h:149).  NO STUB for it: both bodies
are leaf (swap left/right when left > right, then top/bottom), so both
run for real and Blt8To32 receives the NORMALIZED r.  (Until 2026-12-28
it was a do-nothing stub on both sides and the note claimed a swap that
never happened: the rect this function builds was never compared.)

GL setup identical to 0x7C4E20: glEnable(TEX_2D), the =2 store to
cVideo.field_13E, glBindTexture(TEX_2D,2), glTexParameterf(MAG/MIN_
FILTER, NEAREST), glPixelStorei(UNPACK_ALIGNMENT,1), glTexEnvf(TEX_ENV,
TEX_ENV_MODE, MODULATE) -- each followed by CheckResults3d(0) with the
engine-null guard (exe inlines [g_pChitin+0x3C4] -> [engine+4]; ours
GetCurrentVideoMode out-of-line -> ours-only inline_ok stub ret =
planted VM).  NO tile loop and NO FXClear -- one Blt8To32 per call
(whole-frame FX draw).

lPitch = field_13A ? BYTES_PER_TEXEL [0x85E838] << 9 (4*512) :
BYTES_PER_TEXEL * rFXRect.Width() (exe `sub [esi+8],[esi]` with
esi = arg3, 0x7C5570-0x7C5594).  Blt8To32 THISCALL 7 stack args BOTH
sides (ours ?Blt8To32@CVidCell@@QAEHPAIHABVCPoint@@ABVCRect@@I1H@Z):
(texImageData*, lPitch, &pt, &r, dwFlags, &CPoint(0,0) temp,
bAlphaValues) -- arg7 = arg8 slot reads [esp+0x68] pre-push.  The
stack-local refs are per-side addresses -> the pointer token is masked
and the dwords BEHIND it are the claim (arg_dwords, indices aligned to
the raw args with `this` = 0): 3 = &pt, 4 = &r (normalized), 6 = the
(0,0) temp.  lPitch/dwFlags/bAlphaValues compared, ret IS bResult (flip
-> fail path 0x7C55CA: `mov al,[esp+0x60]` = bDemanded, `if
(!bDemanded) pRes=[this+0xA8] ->Release()` -- GATED here unlike
0x7C4E20's FIXME fail path, then m_pFrame = 0, ret FALSE, no
glColor4f/RenderTexture).

Success tail: glColor4f(1,1,1,1) + CR3; (dwFlags & 0x40) != 0 SKIPS
RenderTexture (exe 0x7C563B `jne 0x7C5680`); else SetRect(&temp,
0,0,size.cx,size.cy) (same one-sided stub) + RenderTexture(x, y,
&temp /*CRect(0,0,size.cx,size.cy), its 4 dwords compared*/, rFXRect.
Size().cx, .cy (exe `sub` Width/Height pushes = CSize BY VALUE), &rClip
(planted block, compared), dwFlags) -- static cdecl 7 dwords both sides
(?RenderTexture@CVidCell@@SAXHHABVCRect@@VCSize@@0I@Z).  Then the same
gated `if (!bDemanded) Release` (0x7C5680, byte test), m_pFrame = NULL,
return bResult.  No UtilAssert anywhere in this body.

Fixture: fake vtable (this+0, slot 0x18 = GetFrame, ours declares it
/* 0018 */ virtual, same slot), frame {w,h,cx,cy} words + nOffset 0,
res block at this+0xA8, chitin {engine@0x3C4, field_13A@0x924,
field_13E=0@0x928}, engine[4]=VM, rFXRect (0,0,300,200) so the
field_13A-clear arm yields lPitch 1200 != the 2048 shift arm, rClip
(0,0,16,16) -- both rects are set inputs.  Ours offsets asserted via
layout.  Sets (27): fxr-main, fxr-mins, fxr-pitch, fxr-flag40, fxr-fail,
fxr-fail-dem, fxr-gfdem, fxr-noframe0, fxr-cx; round 2 -- fxr-clip-big
(all four clamps keep x/y), fxr-clip-all (all four take rClip), fxr-clip-
inv / fxr-clip-inv2 (rClip inverted -> the real swap), fxr-signeg
(negative x/y: signed compare), fxr-clip-eq (the jle/jl edges), fxr-ovf
(x+size.cx wraps past INT_MAX), fxr-flag41, fxr-flag80 (a bit that is
not 0x40), fxr-alpha1, fxr-fail40, fxr-mins40, fxr-empty (0x0 frame),
fxr-cx40, fxr-rfx-neg (negative Width -> lPitch -1200, CSize
(-300,-200)), fxr-rfx-narrow, fxr-dem256 (bDemanded slot 0x100: the
byte test releases, GetFrame gets the whole slot on both sides),
fxr-noeng (engine NULL: the exe's guard 0x7C5623 `je` passes this=0 to
all six CheckResults3d calls).

Not tested here: the GL slots, Blt8To32 and RenderTexture bodies (their
own cases); ours' GetCurrentVideoMode is a stub (fxr-noeng only proves
the -- possibly NULL -- result is the CR3 receiver on both sides).
"""

import struct
from pathlib import Path

EXE_RUN = 0x7C5330
EXE_SETRECT = 0x8474CC        # USER32!SetRect IAT slot
EXE_CR3 = 0x7BEA80            # CVidMode::CheckResults3d
EXE_NORM = 0x802641           # CRect::NormalizeRect (runs for real)
EXE_BLT = 0x7CFDF0            # CVidCell::Blt8To32 (7-arg overload)
EXE_RT = 0x7C4240             # CVidCell::RenderTexture
EXE_REL = 0x77F820            # CResCell::Release
EXE_GL = {                    # runtime GL fn-ptr slots (wglGetProcAddress)
    'ge': 0x907634,           # glEnable
    'gbt': 0x907528,          # glBindTexture
    'gtf': 0x9079CC,          # glTexParameterf
    'gps': 0x907820,          # glPixelStorei
    'gte': 0x90799C,          # glTexEnvf
    'gc4f': 0x9075A8,         # glColor4f
}

GL_SPEC = (                   # (key, stub name, nargs)
    ('ge', 'glEnable', 1),
    ('gbt', 'glBindTexture', 2),
    ('gtf', 'glTexParameterf', 3),
    ('gps', 'glPixelStorei', 2),
    ('gte', 'glTexEnvf', 3),
    ('gc4f', 'glColor4f', 4),
)

CASE = {
    'name': 'CVidCell::FXRender3d',
    'short': 'VidCell::FXRender3d7',
    'exe': EXE_RUN,
    'ours': ('map', '?FXRender3d@CVidCell@@QAEHHHABVCRect@@0EIH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0xE0,        # covers m_pFrame 0xD0
    'members': ('m_pFrame',),
    'field_mapped': False,
    'extra': {
        'cr3_ours': ('map', '?CheckResults3d@CVidMode@@QAEHH@Z'),
        'gvm_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'blt_ours': ('map',
            '?Blt8To32@CVidCell@@QAEHPAIHABVCPoint@@ABVCRect@@I1H@Z'),
        'rt_ours': ('map',
            '?RenderTexture@CVidCell@@SAXHHABVCRect@@VCSize@@0I@Z'),
        'rel_ours': ('map', '?Release@CResCell@@QAEHXZ'),
        'ge_ours': ('map', '?glEnable@CVideo3d@@2P6GXI@ZA'),
        'gbt_ours': ('map', '?glBindTexture@CVideo3d@@2P6GXII@ZA'),
        'gtf_ours': ('map', '?glTexParameterf@CVideo3d@@2P6GXIIM@ZA'),
        'gps_ours': ('map', '?glPixelStorei@CVideo3d@@2P6GXIH@ZA'),
        'gte_ours': ('map', '?glTexEnvf@CVideo3d@@2P6GXIIM@ZA'),
        'gc4f_ours': ('map', '?glColor4f@CVideo3d@@2P6GXMMMM@ZA'),
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u8',          # BOOL
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)
    p = struct.pack
    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        co = layout.our_offsets(pdb, 'CVidCell')
        for nm, x in (('m_pFrame', 0xD0), ('pRes', 0xA8)):
            assert co[nm][0] == x, (nm, hex(co[nm][0]))
        assert layout.nested_offset(
            pdb, 'CChitin', ('cVideo', 'field_13A')) == 0x924
        assert layout.nested_offset(
            pdb, 'CChitin', ('cVideo', 'field_13E')) == 0x928

    this = blk_alloc(CASE['this_size'])
    vtbl = blk_alloc(0x20)
    frame = blk_alloc(0x10)   # FRAMEENTRY: w,h,cx,cy words + nOffset
    res = blk_alloc(0x90)     # the CResCell at helper offset 0xA8
    chitin = blk_alloc(0x940)
    engine = blk_alloc(0x10)
    vm = blk_alloc(0x40)
    rfxblk = blk_alloc(0x10)  # const CRect& rFXRect (arg3)
    clipblk = blk_alloc(0x10)  # const CRect& rClip (arg4)
    vals = blk_alloc(0x14)    # the scalar stack args

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nrefx', vals, 4, 'val'),
                 ('nrefy', vals + 4, 4, 'val'),
                 ('rfx', rfxblk, 0x10, 'ref'),
                 ('rclip', clipblk, 0x10, 'ref'),
                 ('dem', vals + 8, 4, 'val'),
                 ('flags', vals + 0xC, 4, 'val'),
                 ('alpha', vals + 0x10, 4, 'val')])

    # ---- this + frame + res ----
    m.uc.mem_write(this + 0x00, p('<I', vtbl))
    m.uc.mem_write(this + 0xA8, p('<I', res))
    m.uc.mem_write(this + 0xD0, p('<I', frame if inp['has_frame'] else 0))
    m.uc.mem_write(frame, p('<HHhhI', inp['w'], inp['h'],
                            inp['cx'], inp['cy'], 0))
    # ---- chitin: engine, field_13A, field_13E ----
    m.uc.mem_write(chitin + 0x3C4, p('<I', 0 if inp['noeng'] else engine))
    m.uc.mem_write(chitin + 0x924, p('<I', inp['pitch3d']))
    m.uc.mem_write(chitin + 0x928, p('<I', 0))  # the =2 store is compared
    m.uc.mem_write(engine + 4, p('<I', vm))
    m.uc.mem_write(rfxblk, p('<iiii', *inp['rfx']))
    m.uc.mem_write(clipblk, p('<iiii', *inp['clip']))
    m.uc.mem_write(vals, p('<iiiiI', inp['x'], inp['y'], inp['dem'],
                           inp['flags'], inp['alpha']))
    if side == 'orig':
        m.uc.mem_write(0x8CF6D8, p('<I', chitin))
    else:
        m.uc.mem_write(addrs['gchitin_ours'], p('<I', chitin))

    ours = side == 'ours'
    # 1. GetFrame through the (fake) CVidCell vtable, slot 0x18, both
    #    sides -- full arg compare: the recorded bDemanded IS the
    #    forwarding proof.  store_this plants the frame (the exe reads
    #    m_pFrame right after and would crash on NULL).
    gf = {'name': 'CVidCell::GetFrame', 'kind': 'iat', 'addr': vtbl + 0x18,
          'conv': 'thiscall', 'nargs': 1, 'pop': 4,
          'default': {'ret': 0}}
    if inp['gf'] is not None:
        gf['rets'] = [inp['gf']]
    if inp['gf']:
        gf['action'] = 'store_this'
        gf['stores'] = [(0xD0, 4, frame)]
    m.add_stub(gf)

    # 2. SetRect (x2 call sites: the r build in BOTH flags arms + the
    #    CRect(0,0,size.cx,size.cy) temp) -- exe USER32 IAT stdcall;
    #    ours inlines the 4 stores -> one-sided stub, inline_ok,
    #    action write_args stores args[1:5] through the rect pointer.
    m.add_stub({'name': 'SetRect', 'kind': 'iat', 'addr': EXE_SETRECT,
                'conv': 'stdcall', 'nargs': 5, 'pop': 20,
                'action': 'write_args', 'inline_ok': True,
                'default': {'ret': 1}})
    # 3. NormalizeRect -- NO stub: exe 0x802641 and ours' compat body
    #    (compat/mfc_geometry.h:149) are both leaf (two compares + two
    #    swaps), so both run for real and Blt8To32 receives the NORMALIZED
    #    r (its dwords are compared through arg_dwords below).
    # 4. GL slots -- stdcall both sides (callee pops; exe sites have no
    #    `add esp`, ours' slots are __stdcall* fn-ptrs).
    for key, nm, nargs in GL_SPEC:
        m.add_stub({'name': nm, 'kind': 'iat',
                    'addr': EXE_GL[key] if not ours else addrs[key + '_ours'],
                    'conv': 'stdcall', 'nargs': nargs, 'pop': 4 * nargs,
                    'default': {'ret': 0}})
    # 5. CheckResults3d -- DIRECT both sides, receiver = planted VM.
    m.add_stub({'name': 'CVidMode::CheckResults3d', 'kind': 'code',
                'addr': EXE_CR3 if not ours else addrs['cr3_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    if ours:
        # exe inlines GetCurrentVideoMode ([g+0x3C4] -> [engine+4])
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gvm_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    # what ours' real callee returns (src/CChitin.cpp:2505:
                    # NULL engine -> NULL), so the CR3 receiver compares
                    'default': {'ret': 0 if inp['noeng'] else vm}})
    # 6. Blt8To32 -- 7 stack args BOTH sides; the stack-local refs
    #    (&pt/&r/&CPoint(0,0)) are per-side addresses -> masked;
    #    lPitch/dwFlags/bAlphaValues compared; ret IS bResult (flip in
    #    fxr-fail).
    m.add_stub({'name': 'CVidCell::Blt8To32', 'kind': 'code',
                'addr': EXE_BLT if not ours else addrs['blt_ours'],
                'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                'arg_masks': [0, 0, None, 0, 0, None, 0, None],
                # &pt, &r (after the real NormalizeRect) and the
                # CPoint(0,0) temp are each side's own stack slot: the
                # dwords BEHIND the pointers are the claim
                'arg_dwords': {3: [0, 4], 4: [0, 4, 8, 12], 6: [0, 4]},
                'default': {'ret': 1}, 'rets': [inp['blt']]})
    # 7. RenderTexture -- static cdecl 7 dwords both sides; p3 (&the
    #    CRect(0,0,size) temp) is each side's own stack local (masked);
    #    p6 (&rClip) is the planted ref block and IS compared.
    m.add_stub({'name': 'CVidCell::RenderTexture', 'kind': 'code',
                'addr': EXE_RT if not ours else addrs['rt_ours'],
                'conv': 'cdecl', 'nargs': 7, 'pop': 0,
                'arg_masks': [None, None, 0, None, None, None, None],
                'arg_dwords': {2: [0, 4, 8, 12]},   # the (0,0,size) rect
                'default': {'ret': 0}})
    # 8. CResCell::Release -- direct call both sides, gated on
    #    !bDemanded at BOTH exits here (0x7C55CA fail, 0x7C5680 tail).
    m.add_stub({'name': 'CResCell::Release', 'kind': 'code',
                'addr': EXE_REL if not ours else addrs['rel_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 1}})
    return m


def _s(**kw):
    base = dict(x=100, y=50, dem=0, flags=0, alpha=0, pitch3d=0,
                w=256, h=256, cx=8, cy=8, has_frame=True, gf=None, blt=1,
                rfx=(0, 0, 300, 200), clip=(0, 0, 16, 16), noeng=False)
    base.update(kw)
    return base


SET_LIST = (
    # 256x256 frame -> size (256,256); lPitch = 4*rFXRect.Width() =
    # 1200 (field_13A clear); RenderTexture fires with CSize
    # (300,200) = rFXRect.Size(); dem 0 -> tail Release; ret 1
    ('fxr-main', _s()),
    # 600x550 -> size clamped to FX_WIDTH/FX_HEIGHT (512,512)
    ('fxr-mins', _s(w=600, h=550)),
    # field_13A set -> lPitch = 4<<9 = 2048 DESPITE rFXRect width 300
    # (the arm-selection proof)
    ('fxr-pitch', _s(pitch3d=1)),
    # (dwFlags & 0x40): pt = (x,y), r clamped against rClip (0,0,16,16)
    # -> (92,42,16,16), the REAL NormalizeRect swaps to (16,16,92,42)
    # (compared: Blt8To32 &r dwords); NO RenderTexture
    ('fxr-flag40', _s(flags=0x40)),
    # STUB-RET FLIP: Blt8To32 FALSE -> fail path: GATED Release (dem 0
    # -> fires), m_pFrame = NULL, ret 0, no glColor4f/RenderTexture
    ('fxr-fail', _s(blt=0)),
    # same flip with bDemanded 1 -> Release must NOT fire
    ('fxr-fail-dem', _s(blt=0, dem=1)),
    # THE FORWARDING: m_pFrame NULL -> GetFrame(bDemanded=1) (recorded
    # arg), stores the frame, full flow, dem 1 -> no tail Release
    ('fxr-gfdem', _s(has_frame=False, gf=1, dem=1)),
    # GetFrame FALSE -> early return FALSE, NO Release, no store, no GL
    ('fxr-noframe0', _s(has_frame=False, gf=0)),
    # negative center offsets flow into RenderTexture x/y args
    ('fxr-cx', _s(cx=-30, cy=-40)),

    # ---- round 2: the rect the exe builds, dword by dword ----
    # 0x40 arm, every clamp keeps ITS OWN side (x,y,x+size,y+size all
    # inside rClip): r = (92,42,348,298), no swap
    ('fxr-clip-big', _s(flags=0x40, clip=(-1000, -1000, 5000, 5000))),
    # 0x40 arm, every clamp takes rClip's side -> r == rClip, pt (5,6)
    ('fxr-clip-all', _s(flags=0x40, x=5, y=6, clip=(10, 20, 30, 40))),
    # rClip inverted BOTH ways (16,16,0,0): left/top keep x/y (92,42),
    # right/bottom take 0 -> real NormalizeRect swaps both pairs
    ('fxr-clip-inv', _s(flags=0x40, clip=(16, 16, 0, 0))),
    # rClip inverted top/bottom only (0,40,16,10): (92,42,16,10) ->
    # (16,10,92,42)
    ('fxr-clip-inv2', _s(flags=0x40, clip=(0, 40, 16, 10))),
    # SIGNED clamps: x=-100 (cx 200), y=-200 (cy 250) are BELOW rClip's
    # left/top 0 -> left/top = 0 (an unsigned compare would keep
    # 0xffffff9c); pt = (-100,-200)
    ('fxr-signeg', _s(flags=0x40, cx=200, cy=250)),
    # the boundaries: x == rClip.left, y == rClip.top, x+size.cx ==
    # rClip.right, y+size.cy == rClip.bottom (jle / jl edges)
    ('fxr-clip-eq', _s(flags=0x40, clip=(92, 42, 348, 298))),
    # x + size.cx wraps past INT_MAX (0x7ffffff0+256 = 0x800000f0): the
    # signed min keeps the wrapped value, so right < left -> swap
    ('fxr-ovf', _s(flags=0x40, x=0x7FFFFFF0, clip=(0, 0, 0x7FFFFFFF,
                                                  0x7FFFFFFF))),
    # 0x40 plus other bits: still the 0x40 arm, still NO RenderTexture
    ('fxr-flag41', _s(flags=0x41)),
    # a bit that is NOT 0x40: the plain arm, RenderTexture gets 0x80
    ('fxr-flag80', _s(flags=0x80)),
    # bAlphaValues TRUE travels as Blt8To32 arg 7 (0x40 arm)
    ('fxr-alpha1', _s(flags=0x40, alpha=1)),
    # 0x40 + Blt8To32 FALSE: fail path, gated Release fires (dem 0)
    ('fxr-fail40', _s(flags=0x40, blt=0)),
    # FX-clamped size (512,512) inside the 0x40 arm
    ('fxr-mins40', _s(flags=0x40, w=600, h=550)),
    # a 0x0 frame: size (0,0), r and the RenderTexture rect degenerate
    ('fxr-empty', _s(w=0, h=0)),
    # negative center with the 0x40 arm: pt (130,90), clamped by rClip
    ('fxr-cx40', _s(flags=0x40, cx=-30, cy=-40)),
    # rFXRect inverted: Width()/Height() NEGATIVE -> lPitch -1200 and
    # CSize (-300,-200) to RenderTexture
    ('fxr-rfx-neg', _s(rfx=(300, 200, 0, 0))),
    # rFXRect 4x2: lPitch 16, CSize (4,2)
    ('fxr-rfx-narrow', _s(rfx=(10, 20, 14, 22))),
    # bDemanded slot 0x100: low byte 0 -> GetFrame(0) (byte-wide arg),
    # the tail `test al,al` (0x7C5680) releases
    ('fxr-dem256', _s(has_frame=False, gf=1, dem=0x100)),
    # engine NULL: exe `test eax,eax; je` -> this=0 for all six CR3 calls
    ('fxr-noeng', _s(noeng=True)),
)

SETS = dict(SET_LIST)
