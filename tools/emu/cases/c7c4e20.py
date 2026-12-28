"""0x7C4E20 CVidCell::Render3d -- the 5-arg FX-tile draw (ChVidImage3d.cpp:918).

exe (listing /tmp/t209/7c4e20.txt, ret 0x14, 5 stack args): prologue
zeroes ptStart ([esp+0x1c]/[esp+0x20]); m_pFrame NULL -> virtual
GetFrame(**bDemanded**) -- 0x7C4E41 `mov ecx,[esp+0x5c]` (arg4) push +
`call dword ptr [eax+0x18]` (vtable slot 0x18); ret 0 -> epilogue FALSE
with NO Release and NO store (0x7C4E51).  x/y = refPt - center
(FRAMEENTRY words w@0 h@2 cx@4 cy@6, word reads), dwFlags & 0x40
pre-saved -> ptStart = (x,y).  GL setup through .data fn-ptr slots
stdcall both sides (exe sites have no `add esp`; ours P6G* = __stdcall*):
glEnable(TEX_2D), glBindTexture(TEX_2D,2), glTexParameterf(MAG/MIN_
FILTER, NEAREST), glPixelStorei(UNPACK_ALIGNMENT,1), glTexEnvf(TEX_ENV,
TEX_ENV_MODE, MODULATE) -- floats compared as pushed bits; each one
followed by CheckResults3d(0) on [engine+4] with the engine-null guard
(exe inlines [g_pChitin+0x3C4] -> [engine+4]; ours GetCurrentVideoMode
out-of-line -> ours-only inline_ok stub ret = planted VM).  The =2 store
to cVideo.field_13E lands between glEnable and glBindTexture on BOTH
sides (exe 0x7C4EC6, ours 4263).

FX tile loops (xOff in ebp += FX_WIDTH [0x85DE54], yOff in ebx +=
FX_HEIGHT [0x85DE50], frame w/h word-read): non-first tile ->
FXClear(FX_WIDTH*FX_HEIGHT, texImageData) (exe stdcall pop 8 / ours
static cdecl pop 0, texData masked image-lane, count compared);
rFrameClip = SetRect(0,0,min(w-xOff,FX_W),min(h-yOff,FX_H)): exe USER32
import [0x8474CC] stdcall pop 0x14 vs ours FULLY INLINED 4 stores
(compat CRect::SetRect -> inline ::SetRect, no call at all) -> one-sided
stub, inline_ok, action **write_args** stores args[1:5] through the
stack-local pointer so lPitch = 4*rFrameClip.Width() (field_13A clear
arm, exe `imul eax,edi` 0x7C5066) and RenderTexture's {edi,esi} =
rFrameClip.Size() carry the computed values.  lPitch = field_13A ?
BYTES_PER_TEXEL<<9 : BYTES_PER_TEXEL*Width ([0x85E838]=4 auto-mapped).
Blt8To32 THISCALL 7 stack args BOTH sides (ours
?Blt8To32@CVidCell@@QAEHPAIHABVCPoint@@ABVCRect@@I1H@Z, same 7-dword
shape, no inline_ok): (texImageData*, lPitch, &ptStart, &rFrameClip,
dwFlags, &ptSource, 0), this in ecx; the three stack-local refs read
'STACK*' on both sides and their CONTENTS are the claim (arg_dwords:
ptStart, the 4 longs of rFrameClip, ptSource), lPitch/dwFlags/0
compared, ret drives bResult (flip -> fail path 0x7C5190:
pRes=[esi+0xA8] Release DIRECT, m_pFrame=0, ret FALSE, NO
RenderTexture).  (dwFlags & 0x40)==0 ->
rFxRect SetRect (same one-sided stub) + glColor4f(1,1,1,1) + CR3 +
RenderTexture(x+xOff, y+yOff, &rFxRect, Width, Height, &rClip, dwFlags)
static cdecl 7 dwords both sides (&rFxRect 'STACK*', its 4 longs
compared through arg_dwords; &rClip is the planted ref block and IS
compared).  Tail: (flags & 0x40) -> glColor4f + CR3; m_pFrame = NULL;
!bDemanded (byte read [esp+0x5c]) -> CResCell::Release (DIRECT both:
ours CRes::Release non-virtual, src/CRes.h:39).  Return bResult.

Loop order (exe 0x7C4FD7/0x7C513D): outer yOffset in ebx, inner xOffset
in ebp.  task 259 CASE DEFECT: the stub's 'rets' list EXHAUSTS TO 0, and
the old case passed 'rets': [blt] -- so in every multi-tile set Blt8To32
failed on tile 2 (fail path, 1 RenderTexture): no later round, no
shifted clip/ptSource/RenderTexture argument had ever run, and the three
pointer arguments were only 'STACK*' tokens.  Now an int ret repeats,
'blt' may be a per-call list, and the sets below run 4 and 6 tiles.

Sets: r3-main, r3-4tile (4 tiles: clip 512x512, 88x512, 512x38, 88x38,
ptSource 0/512 either way, RenderTexture x/y shifted), r3-pitch (lPitch
2048 / 4*88), r3-40, r3-fail, r3-noframe, r3-noframe0, r3-demanded,
r3-cx; task 259: r3-fail-t2 / r3-fail-t4 (fail after 1 / 3 tiles),
r3-40-multi, r3-40-dem, r3-40-pitch (ptStart = negative x,y, lPitch
2048/352), r3-3row (6 tiles), r3-513, r3-thin, and the EMPTY frame
r3-h0 / r3-w0 / r3-w0h0-40: no round stores bResult, the exe reads its
uninitialized [esp+0x18] (UB, same source in ours); the emu stack is
zeroed, both take the assert arm 0x7C51E5 (UtilAssert args masked).

Fixture: fake vtable (this+0, slot 0x18 = GetFrame, ours declares it
/* 0018 */ virtual, same slot), frame {w,h,cx,cy} words + nOffset 0,
res block at this+0xA8, chitin {engine@0x3C4, field_13A@0x924,
field_13E=0@0x928}, engine[4]=VM.  Ours offsets asserted via layout.
Not tested: the callees are call records (Blt8To32, RenderTexture,
FXClear have their own cases); a frame wider/taller than 32767 px
(exe: signed `jl` on a zero-extended word).
"""

import struct
from pathlib import Path

EXE_RUN = 0x7C4E20
EXE_SETRECT = 0x8474CC        # USER32!SetRect IAT slot
EXE_CR3 = 0x7BEA80            # CVidMode::CheckResults3d
EXE_FXCLEAR = 0x79D030        # CVidInf::FXClear
EXE_BLT = 0x7CFDF0            # CVidCell::Blt8To32 (7-arg overload)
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
    'short': 'VidCell::Render3d2',
    'exe': EXE_RUN,
    'ours': ('map', '?Render3d@CVidCell@@QAEHHHABVCRect@@EI@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0xE0,        # covers m_pFrame 0xD0
    'members': ('m_pFrame',),
    'field_mapped': False,
    'extra': {
        'cr3_ours': ('map', '?CheckResults3d@CVidMode@@QAEHH@Z'),
        'gvm_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'fxclear_ours': ('map', '?FXClear@CVidInf@@SAXPAXH@Z'),
        'blt_ours': ('map',
            '?Blt8To32@CVidCell@@QAEHPAIHABVCPoint@@ABVCRect@@I1H@Z'),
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
    clipblk = blk_alloc(0x10)  # the const CRect& arg
    vals = blk_alloc(0x10)    # the scalar stack args

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nrefx', vals, 4, 'val'),
                 ('nrefy', vals + 4, 4, 'val'),
                 ('rclip', clipblk, 0x10, 'ref'),
                 ('dem', vals + 8, 4, 'val'),
                 ('flags', vals + 0xC, 4, 'val')])

    # ---- this + frame + res ----
    m.uc.mem_write(this + 0x00, p('<I', vtbl))
    m.uc.mem_write(this + 0xA8, p('<I', res))
    m.uc.mem_write(this + 0xD0, p('<I', frame if inp['has_frame'] else 0))
    m.uc.mem_write(frame, p('<HHhhI', inp['w'], inp['h'],
                            inp['cx'], inp['cy'], 0))
    # ---- chitin: engine, field_13A, field_13E ----
    m.uc.mem_write(chitin + 0x3C4, p('<I', engine))
    m.uc.mem_write(chitin + 0x924, p('<I', inp['pitch3d']))
    m.uc.mem_write(chitin + 0x928, p('<I', 0))  # the =2 store is compared
    m.uc.mem_write(engine + 4, p('<I', vm))
    m.uc.mem_write(clipblk, p('<iiii', 0, 0, 16, 16))
    m.uc.mem_write(vals, p('<iiII', inp['x'], inp['y'], inp['dem'],
                           inp['flags']))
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

    # 2. SetRect -- exe USER32 IAT stdcall; ours inlines the 4 stores
    #    (compat CRect::SetRect -> inline ::SetRect, no call) -> the
    #    stub is exe-side-only, absorbed with inline_ok.  action
    #    write_args stores args[1:5] through the rect pointer so the
    #    computed min()s reach lPitch and RenderTexture's Size().
    m.add_stub({'name': 'SetRect', 'kind': 'iat', 'addr': EXE_SETRECT,
                'conv': 'stdcall', 'nargs': 5, 'pop': 20,
                'action': 'write_args', 'inline_ok': True,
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
    # 6. Blt8To32 -- 7 stack args BOTH sides; the stack-local refs
    #    (&ptStart/&rFrameClip/&ptSource) are per-side addresses ->
    #    masked; lPitch/dwFlags/0 compared; ret IS bResult (flip in
    #    r3-fail).
    # task 259: a scripted rets list EXHAUSTS TO 0, so the old
    # 'rets': [inp['blt']] made tile 2 fail in every multi-tile set.  An
    # int now repeats; a list is a per-call script.
    blt_seq = inp['blt'] if isinstance(inp['blt'], list) else [inp['blt']] * 64
    # arg_dwords: ptStart / rFrameClip / ptSource are stack locals whose
    # ADDRESS is 'STACK*' on both sides -- their CONTENTS are the claim
    # (callees only see them through the pointer).
    m.add_stub({'name': 'CVidCell::Blt8To32', 'kind': 'code',
                'addr': EXE_BLT if not ours else addrs['blt_ours'],
                'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                'arg_masks': [0, 0, None, 0, 0, None, 0, None],
                'arg_dwords': {3: [0, 4], 4: [0, 4, 8, 12], 6: [0, 4]},
                'default': {'ret': 1}, 'rets': blt_seq})
    # 7. RenderTexture -- static cdecl 7 dwords both sides; &rFxRect is
    #    each side's own stack local (address 'STACK*', contents compared
    #    through arg_dwords), &rClip is the planted ref block and IS
    #    compared.
    m.add_stub({'name': 'CVidCell::RenderTexture', 'kind': 'code',
                'addr': EXE_RT if not ours else addrs['rt_ours'],
                'conv': 'cdecl', 'nargs': 7, 'pop': 0,
                'arg_masks': [None, None, 0, None, None, None, None],
                'arg_dwords': {2: [0, 4, 8, 12]},
                'default': {'ret': 0}})
    # 8. CResCell::Release -- direct call both sides.
    m.add_stub({'name': 'CResCell::Release', 'kind': 'code',
                'addr': EXE_REL if not ours else addrs['rel_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 1}})
    # 9. assert tripwire -- unreachable through Blt8To32 (ret 0 jumps
    #    to the fail path); noreturn absorbs any ours int3-pad shape.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': EXE_UA if not ours else addrs['ua_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0},
                'noreturn': True})
    return m


def _s(**kw):
    base = dict(x=100, y=50, dem=0, flags=0, pitch3d=1,
                w=256, h=256, cx=8, cy=8, has_frame=True, gf=None, blt=1)
    base.update(kw)
    return base


SET_LIST = (
    # 256x256 frame -> ONE tile (no FXClear), pitch3d arm, RenderTexture
    # fires, dem 0 -> tail Release, ret 1
    ('r3-main', _s()),
    # 600x550 -> 4 tiles: FXClear on tiles 2-4, RenderTexture args
    # shifted by the 512 offsets
    ('r3-4tile', _s(w=600, h=550)),
    # field_13A clear -> lPitch = 4*rFrameClip.Width() per tile
    # (2048 then 4*(600-512)=352 -- exercises the write_args SetRect)
    ('r3-pitch', _s(w=600, pitch3d=0)),
    # (dwFlags & 0x40): ptStart = (x,y), NO per-tile RenderTexture,
    # tail glColor4f + CheckResults3d
    ('r3-40', _s(flags=0x40)),
    # STUB-RET FLIP: Blt8To32 FALSE -> fail path: Release (even though
    # bDemanded... dem 1 here -- the FIXME asymmetry), m_pFrame = NULL,
    # ret 0, no RenderTexture/glColor4f
    ('r3-fail', _s(blt=0, dem=1)),
    # THE FORWARDING: m_pFrame NULL -> GetFrame(bDemanded) (recorded
    # arg), stores the frame, full flow, dem 1 -> no tail Release
    ('r3-noframe', _s(has_frame=False, gf=1, dem=1)),
    # GetFrame FALSE -> early return FALSE, NO Release, no store
    ('r3-noframe0', _s(has_frame=False, gf=0)),
    # bDemanded 1 -> NO tail Release (Release count 0)
    ('r3-demanded', _s(dem=1)),
    # negative/large center offsets flow into RenderTexture x/y args
    ('r3-cx', _s(cx=200, cy=-50)),
    # ---- task 259: the loop's later rounds (no set had ever rendered
    # tile 2 -- see the rets note in build()) ----
    # Blt8To32 fails on tile 2, after ONE good RenderTexture; dem 0 ->
    # Release in the fail path
    ('r3-fail-t2', _s(w=600, h=550, blt=[1, 0])),
    # fails on the LAST tile (3 RenderTexture first)
    ('r3-fail-t4', _s(w=600, h=550, blt=[1, 1, 1, 0])),
    # 0x40 over 4 tiles: no RenderTexture at all, ptStart=(x,y) in every
    # Blt8To32, FXClear x3, tail glColor4f
    ('r3-40-multi', _s(w=600, h=550, flags=0x40)),
    # 0x40 + bDemanded: tail glColor4f/CheckResults3d, NO Release
    ('r3-40-dem', _s(flags=0x40, dem=1)),
    # 0x40 + field_13A clear + partial tiles + negative x/y:
    # lPitch 2048/352 per row
    ('r3-40-pitch', _s(w=600, h=550, flags=0x40, pitch3d=0, cx=300, cy=300)),
    # 3 rows x 2 columns (600x1100): 6 tiles, 5 FXClear, negative x/y
    ('r3-3row', _s(w=600, h=1100, x=-7, y=-20)),
    # 513x513: 4 tiles, the 2nd column/row only 1 px wide/high
    ('r3-513', _s(w=513, h=513)),
    # 1 px wide, 600 high: two rows of 1-px tiles, pitch3d clear
    ('r3-thin', _s(w=1, h=600, pitch3d=0)),
    # ---- task 259: an EMPTY frame.  No loop round ever stores bResult:
    # the exe's [esp+0x18] is uninitialized (0x7c4fc3 `jbe 0x7c515d`
    # jumps over both loops with edi = dwFlags&0x40 still live; nWidth 0
    # leaves the outer loop running empty rounds) and so is ours' local.
    # The emu stack is zeroed -> both read 0 -> assert arm 0x7c51e5.
    ('r3-h0', _s(h=0)),
    ('r3-w0', _s(w=0, h=600)),
    ('r3-w0h0-40', _s(w=0, h=0, flags=0x40)),
)

SETS = dict(SET_LIST)
