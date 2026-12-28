"""0x7C4A90 CVidCell::Render3d -- draw the FX texture for this cell.

exe (listing /tmp/t209/7c4a90.txt, ret 0x20, 8 params): nNewTransVal =
255 or 255-nTransVal ([esp+0x48] arg7 slot); m_pFrame NULL ->
GetFrame(**bDemanded**) -- 0x7C4AC5 `mov ecx,[esp+0x4c]` (arg8) push +
`mov eax,[ebp]` + `call dword ptr [eax+0x18]` on the CVidCell vtable.
FIXED (this commit): ours passed the constant FALSE (src/CVidCell.cpp
GetFrame call in the m_pFrame==NULL arm); the sibling overload (0x7C4E20
/ src Render3d #2) forwards bDemanded, so the miss was ours-only.  The
case catches it through the GetFrame stub's RECORDED arg (arg_masks
absent -> full compare), so the pre-fix tree DIFFs and the fix flips it
to EQUAL (S6 = r3-getframe).

Then: dims assert (noreturn stub, VC6 falls through -- ours int3-pads),
x/y = refPt - center (FRAMEENTRY words w@0 h@2 cx@4 cy@6 -- exe reads
`word ptr`, ours' FRAMEENTRY is the same word-packed layout, asserted),
rFxRect = SetRect(&r,0,0,w,h): exe USER32 import [0x8474CC] stdcall
pop 0x14, ours CRect::CRect(0,0,w,h) thiscall pop 0x10 -- same name,
same 4 compared ints, dst (stack local) masked.  GL sequence through
.data fn-ptr slots on BOTH sides (exe 0x907xxx runtime slots, ours
CVideo3d::gl* static members) -- stdcall both (exe sites have no
`add esp`; ours' slot type is P6G* = __stdcall*): glEnable(TEx_2D),
glBindTexture(TEX_2D,2), glTexParameterf(MAG/MIN_FILTER, NEAREST),
glPixelStorei(UNPACK_ALIGNMENT,1), glTexEnvf(ENV,ENV_MODE,MODULATE),
glColor4f(1,1,1,1) -- floats compared as pushed bits (NEAREST=0x2600
int -> 9728.0f = 0x46180000 both sides).  7x CheckResults3d(0): exe
DIRECT call 0x7BEA80 receiver [engine+4] (engine=[g_pChitin+0x3C4]),
ours GetCurrentVideoMode() out-of-line (ours-only stub, inline_ok,
ret = the same planted VM) then CheckResults3d -- receivers are the
same VM block either way.  field_13E store 2 at [g_pChitin+0x928].
lPitch = field_13A ? 4<<9 (=4*FX_WIDTH) : 4*w.  FXClear(texData,
lPitch*h/4): exe stdcall pop 8 / ours static cdecl pop 0, texData
masked (exe literal 0x907B20 vs ours &texImageData global -- image
lanes), count compared.  Blt8To32 thiscall: exe 4 stack args pop 0x10,
ours 5 (defaulted `const SurfaceRange&`) pop 0x14 -- shape diff ->
inline_ok both sides (Task 208 precedent); ret drives bResult (ret
flip in r3-bltfail).  FillPoly: full compare minus the stack-local
&pt / stack-local &rFxRect / texData lanes; CPoint temp is 2 stores
inline on both sides (VC6/VC7 release).  RenderTexture(x, y, &rFxRect,
cx, cy, &rClip, dwFlags) static cdecl 7 dwords BOTH sides (identical
arg plumbing; &rFxRect masked, &rClip is the caller's planted ref
block and IS compared) under (dwFlags & 0x40)==0.  Tail: !bDemanded ->
CResCell::Release (DIRECT both: ours' CRes::Release is non-virtual,
src/CRes.h:39), m_pFrame = NULL, return bResult.

Fixture: fake vtable (this+0, slot 0x18 = GetFrame -- ours declares it
/* 0018 */ virtual, same slot), frame {64,64,8,8} words (+nOffset 0),
res block at this+0xA8, chitin {engine@0x3C4, field_13A@0x924,
field_13E=0@0x928}, engine[4]=VM.  Ours offsets asserted via layout.
Sets: r3-main, r3-nort, r3-pitch, r3-bltfail, r3-dims, r3-getframe,
r3-getframefail, r3-polys.

Second read (Task 259, listing vs src/CVidCell.cpp Render3d), every
store / call / branch ticked off with the stack slots named (esp3.py):
the 0x40 flag test is `test BYTE [arg6],0x40`; the loop takes signed
`jle` on nPolys with stride 0x18 = our sizeof(CVidPoly) (6 dwords);
the dims test is an unsigned `ja` on the WORD, ours compares the same
WORD nWidth / nHeight; for RenderTexture the original re-reads
m_pFrame and its w/h words (0x7C4D8E) after Blt8To32 / FillPoly, and
so does ours' build.  No difference, so five more sets decide what the
first eight left open: r3-polys2 (second round: FillPoly on
pClipPoly, then on pClipPoly + 0x18; negative centers), r3-polys0 and
r3-polysneg (pClipPoly set, nPolys 0 / -1: no FillPoly),
r3-bltfail-dem (Blt8To32 FALSE with bDemanded 1: no Release),
r3-reframe (Blt8To32 swaps m_pFrame to a 32x48 frame: RenderTexture
gets 32, 48 on both sides).
"""

import struct
from pathlib import Path

EXE_RUN = 0x7C4A90
EXE_SETRECT = 0x8474CC        # USER32!SetRect IAT slot
EXE_CR3 = 0x7BEA80            # CVidMode::CheckResults3d
EXE_FXCLEAR = 0x79D030        # CVidInf::FXClear
EXE_BLT = 0x7CFBC0            # CVidCell::Blt8To32
EXE_FILL = 0x7C13A0           # CVidPoly::FillPoly
EXE_RT = 0x7C4240             # CVidCell::RenderTexture
EXE_REL = 0x77F820            # CResCell::Release
EXE_UA = 0x780C00             # CUtil::UtilAssert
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
    'name': 'CVidCell::Render3d',
    'short': 'VidCell::Render3d',
    'exe': EXE_RUN,
    'ours': ('map', '?Render3d@CVidCell@@QAEHHHABVCRect@@PAVCVidPoly@@HIHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0xE0,        # covers m_pFrame 0xD0
    'members': ('m_pFrame',),
    'field_mapped': False,
    'extra': {
        'setrect_ours': ('map', '??0CRect@@QAE@HHHH@Z'),
        'cr3_ours': ('map', '?CheckResults3d@CVidMode@@QAEHH@Z'),
        'gvm_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'fxclear_ours': ('map', '?FXClear@CVidInf@@SAXPAXH@Z'),
        'blt_ours': ('map',
            '?Blt8To32@CVidCell@@QAEHPAIHIHABUSurfaceRange@1@@Z'),
        'fill_ours': ('map',
            '?FillPoly@CVidPoly@@QAEHPAGHABVCRect@@IIABVCPoint@@@Z'),
        'rt_ours': ('map',
            '?RenderTexture@CVidCell@@SAXHHABVCRect@@VCSize@@0I@Z'),
        'rel_ours': ('map', '?Release@CResCell@@QAEHXZ'),
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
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
        # FRAMEENTRY itself is not a PDB symbol (plain struct in
        # ChDataTypes.h); the word packing is exercised by every set --
        # x/y depend on the exe-read words at +0/+2/+4/+6.
        assert layout.nested_offset(
            pdb, 'CChitin', ('cVideo', 'field_13A')) == 0x924
        assert layout.nested_offset(
            pdb, 'CChitin', ('cVideo', 'field_13E')) == 0x928

    this = blk_alloc(CASE['this_size'])
    vtbl = blk_alloc(0x20)
    frame = blk_alloc(0x10)   # FRAMEENTRY: w,h,cx,cy words + nOffset
    frame2 = blk_alloc(0x10)  # the replacement frame (set r3-reframe)
    res = blk_alloc(0x90)     # the CResCell at helper offset 0xA8
    chitin = blk_alloc(0x940)
    engine = blk_alloc(0x10)
    vm = blk_alloc(0x40)
    clipblk = blk_alloc(0x10)  # the const CRect& arg
    polyblk = blk_alloc(0x18)  # one CVidPoly (stride 0x18)
    vals = blk_alloc(0x1C)     # the scalar stack args

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nrefx', vals, 4, 'val'),
                 ('nrefy', vals + 4, 4, 'val'),
                 ('rclip', clipblk, 0x10, 'ref'),
                 ('ppoly', vals + 8, 4, 'val'),
                 ('npolys', vals + 0xC, 4, 'val'),
                 ('flags', vals + 0x10, 4, 'val'),
                 ('trans', vals + 0x14, 4, 'val'),
                 ('dem', vals + 0x18, 4, 'val')])

    # ---- this + frame + res ----
    m.uc.mem_write(this + 0x00, p('<I', vtbl))
    m.uc.mem_write(this + 0xA8, p('<I', res))
    m.uc.mem_write(this + 0xD0, p('<I', frame if inp['has_frame'] else 0))
    m.uc.mem_write(frame, p('<HHhhI', inp['w'], inp['h'],
                            inp['cx'], inp['cy'], 0))
    m.uc.mem_write(frame2, p('<HHhhI', 32, 48, 3, 5, 0))
    # ---- chitin: engine, field_13A, field_13E ----
    m.uc.mem_write(chitin + 0x3C4, p('<I', engine))
    m.uc.mem_write(chitin + 0x924, p('<I', inp['pitch3d']))
    m.uc.mem_write(chitin + 0x928, p('<I', 0))  # the =2 store is compared
    m.uc.mem_write(engine + 4, p('<I', vm))
    m.uc.mem_write(clipblk, p('<iiii', 0, 0, 16, 16))
    poly = polyblk if inp['poly'] else 0
    m.uc.mem_write(vals, p('<iiIiIii', inp['x'], inp['y'], poly,
                           inp['npolys'], inp['flags'], inp['trans'],
                           inp['dem']))
    if side == 'orig':
        m.uc.mem_write(0x8CF6D8, p('<I', chitin))
    else:
        m.uc.mem_write(addrs['gchitin_ours'], p('<I', chitin))

    ours = side == 'ours'
    # 1. GetFrame through the (fake) CVidCell vtable, slot 0x18, both
    #    sides -- full arg compare: the recorded bDemanded IS the fix
    #    proof (pre-fix ours records 0, exe records arg8).
    gf = {'name': 'CVidCell::GetFrame', 'kind': 'iat', 'addr': vtbl + 0x18,
          'conv': 'thiscall', 'nargs': 1, 'pop': 4,
          'default': {'ret': 0}}
    if inp['gf'] is not None:
        gf['rets'] = [inp['gf']]
    if inp['gf']:
        gf['action'] = 'store_this'
        gf['stores'] = [(0xD0, 4, frame)]
    m.add_stub(gf)

    # 2. rFxRect = SetRect(&r,0,0,w,h): exe USER32 IAT stdcall vs ours
    #    CRect ctor thiscall; dst is a stack local -> masked.
    m.add_stub({'name': 'SetRect', 'kind': 'iat' if not ours else 'code',
                'addr': EXE_SETRECT if not ours else addrs['setrect_ours'],
                'conv': 'stdcall' if not ours else 'thiscall',
                'nargs': 5, 'pop': 20 if not ours else 16,
                'arg_masks': [0, None, None, None, None],
                # ours' VC7 inlines CRect::CRect (4 stores, no call)
                # -> exe's USER32 SetRect is one-sided; absorb it. The
                # w/h values still compare via x/y, FXClear's count and
                # RenderTexture/FillPoly args.
                'inline_ok': True,
                'default': {'ret': 1}})
    # 3. GL slots -- stdcall both sides (callee pops; exe sites have no
    #    `add esp`, ours' slots are __stdcall* fn-ptrs).
    for key, nm, nargs in GL_SPEC:
        m.add_stub({'name': nm, 'kind': 'iat',
                    'addr': EXE_GL[key] if not ours else addrs[key + '_ours'],
                    'conv': 'stdcall', 'nargs': nargs, 'pop': 4 * nargs,
                    'default': {'ret': 0}})
    # 4. CheckResults3d -- DIRECT both sides, receiver = planted VM.
    m.add_stub({'name': 'CVidMode::CheckResults3d', 'kind': 'code',
                'addr': EXE_CR3 if not ours else addrs['cr3_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    if ours:
        # exe inlines GetCurrentVideoMode ([g+0x3C4] -> [engine+4])
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gvm_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': vm}})
    # 5. FXClear -- exe stdcall pop 8 / ours static cdecl pop 0;
    #    texData is an image-lane pointer, count compared.
    m.add_stub({'name': 'CVidInf::FXClear', 'kind': 'code',
                'addr': EXE_FXCLEAR if not ours else addrs['fxclear_ours'],
                'conv': 'stdcall' if not ours else 'cdecl',
                'nargs': 2, 'pop': 8 if not ours else 0,
                'arg_masks': [0, None], 'default': {'ret': 0}})
    # 6. Blt8To32 -- 4 vs 5 stack args (ours' defaulted SurfaceRange&)
    #    -> inline_ok both; the ret IS compared via bResult, flip in
    #    r3-bltfail.
    blt = {'name': 'CVidCell::Blt8To32', 'kind': 'code',
           'addr': EXE_BLT if not ours else addrs['blt_ours'],
           'conv': 'thiscall', 'nargs': 4 if not ours else 5,
           'pop': 16 if not ours else 20, 'inline_ok': True,
           'default': {'ret': 1}, 'rets': [inp['blt']]}
    if inp['reframe']:
        # the callee swaps m_pFrame: exe re-reads [this+0xD0] + its w/h
        # words for RenderTexture (0x7C4D8E), ours must not use stale locals
        blt['action'] = 'store_this'
        blt['stores'] = [(0xD0, 4, frame2)]
    m.add_stub(blt)
    # 7. FillPoly -- mask texData + both stack-local refs; compare
    #    receiver, lPitch, color, 0.
    m.add_stub({'name': 'CVidPoly::FillPoly', 'kind': 'code',
                'addr': EXE_FILL if not ours else addrs['fill_ours'],
                'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                'arg_masks': [None, 0, None, 0, None, None, 0],
                'default': {'ret': 0}})
    # 8. RenderTexture -- static cdecl 7 dwords both sides; &rFxRect is
    #    each side's own stack local (masked), &rClip is the planted
    #    ref block and IS compared.
    m.add_stub({'name': 'CVidCell::RenderTexture', 'kind': 'code',
                'addr': EXE_RT if not ours else addrs['rt_ours'],
                'conv': 'cdecl', 'nargs': 7, 'pop': 0,
                'arg_masks': [None, None, 0, None, None, None, None],
                'default': {'ret': 0}})
    # 9. CResCell::Release -- direct call both sides.
    m.add_stub({'name': 'CResCell::Release', 'kind': 'code',
                'addr': EXE_REL if not ours else addrs['rel_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 1}})
    # 10. dims assert -- VC6 falls through, ours int3-pads: noreturn.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': EXE_UA if not ours else addrs['ua_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0},
                'noreturn': True})
    return m


def _s(**kw):
    base = dict(x=100, y=50, poly=False, npolys=0, flags=0, trans=-1,
                dem=1, pitch3d=1, w=64, h=64, cx=8, cy=8,
                has_frame=True, gf=None, blt=1, reframe=False)
    base.update(kw)
    return base


SET_LIST = (
    # m_pFrame preset, blt TRUE -> full GL flow + RenderTexture, ret 1
    ('r3-main', _s()),
    # (dwFlags & 0x40) skips RenderTexture, everything else runs
    ('r3-nort', _s(flags=0x40)),
    # field_13A clear -> lPitch = 4*w = 256 (exe `imul esi,edi` arm)
    ('r3-pitch', _s(pitch3d=0)),
    # STUB-RET FLIP: Blt8To32 FALSE + bDemanded 0 -> Release fires,
    # m_pFrame = NULL, ret 0, no FillPoly/glColor4f/RenderTexture
    ('r3-bltfail', _s(blt=0, dem=0)),
    # frame larger than the FX surface -> UtilAssert (noreturn EQUAL)
    ('r3-dims', _s(w=0x300, h=0x300)),
    # THE FIX: m_pFrame NULL -> GetFrame(arg8 bDemanded) succeeds and
    # stores the frame; pre-fix ours passed FALSE here (DIFFs)
    ('r3-getframe', _s(has_frame=False, gf=1)),
    # GetFrame FALSE -> early return, NO Release, no store
    ('r3-getframefail', _s(has_frame=False, gf=0, dem=0)),
    # pClipPoly + nPolys 1 -> one FillPoly with the compared args
    ('r3-polys', _s(poly=True, npolys=1)),
    # loop SECOND round: nPolys 2 -> FillPoly on pClipPoly and on
    # pClipPoly + 0x18 (sizeof CVidPoly both sides), centers negative
    # (movsx words) so x/y add; exit test after the 2nd call
    ('r3-polys2', _s(poly=True, npolys=2, cx=-8, cy=-300)),
    # pClipPoly set but nPolys 0 -> `jle` past the loop, no FillPoly,
    # glColor4f/RenderTexture still run
    ('r3-polys0', _s(poly=True, npolys=0)),
    # nPolys -1 (0x80000000 <= n <= 0xFFFFFFFF): SIGNED jle, no loop
    ('r3-polysneg', _s(poly=True, npolys=-1)),
    # Blt8To32 FALSE with bDemanded 1 -> fail tail WITHOUT Release
    ('r3-bltfail-dem', _s(blt=0, dem=1)),
    # Blt8To32 TRUE but it swaps m_pFrame (32x48): the RenderTexture
    # CSize comes from the CURRENT m_pFrame words (0x7C4D8E re-read),
    # not from values read before the call
    ('r3-reframe', _s(reframe=True)),
)

SETS = dict(SET_LIST)
