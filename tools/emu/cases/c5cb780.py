"""0x5CB780 CInfTileSet::RenderToSecondary -- differential emu case.

exe: thiscall, ret 0x1C; (pSurface, nSurface, &rDest CRect, x, y, dwFlags,
nColorKey).  Resolves the video mode by walking
[g_pBaldurChitin 0x8CF6DC +0x3C4] -> pActiveEngine, [engine +4] ->
pVidMode (0x5CB780-0x5CB79A; NULL engine leaves vmode 0), then
[vmode +0xA0] -> pSurfaces, element = pSurfaces[nSurface] (0x5CB7A7;
element parked in the dead arg2 stack slot [esp+0x34] at 0x5CB7B3).

Guards: pSurface NULL -> 0x5CB923 return FALSE; element NULL -> same
(0x5CB7B7-0x5CB7D3).  Off-screen bail -> 0x5CB914 return TRUE when
x+64 < rDest.left || x >= rDest.right || y+64 < rDest.top ||
y >= rDest.bottom (0x5CB7D9-0x5CB80E).  Then builds the local rSrc
CRect(0,0,64,64) at [esp+0x20..0x2C] and clips: x < rDest.left ->
rSrc.left = rDest.left - x, destX = rDest.left (0x5CB818, destX in ebx);
y < rDest.top -> rSrc.top = rDest.top - y, destY = rDest.top (0x5CB82C,
destY in edi); destX+64 > rDest.right -> rSrc.right = right - destX
(0x5CB853); destY+64 > rDest.bottom -> rSrc.bottom = bottom - destY
(0x5CB859).  The clipped fields are signed subtractions; the dest
origin is max(x, rDest.left) / max(y, rDest.top).

Flag arm: test byte [esp+0x44],1 (dwFlags bit 0, 0x5CB86A) set ->
pSurface->SetColorKey(DDCKEY_SRCBLT 8, &{nColorKey,nColorKey}) through
the surface's vtable slot +0x74 (0x5CB871-0x5CB888), then BltFast with
DDBLTFAST_WAIT|DDBLTFAST_SRCCOLORKEY (0x11); clear -> straight to the
blit with DDBLTFAST_WAIT (0x10) at 0x5CB8DC.  Both arms call
CVidBlitter::BltFast 0x7B68B0 as `g_pBaldurChitin[+0x7F2].BltFast(
pSurfaces[nSurface], destX, destY, pSurface, &rSrc, dwTrans)`
(0x5CB891-0x5CB8A8), then CVidMode::CheckResults(hr) 0x799F40 (0x5CB8AD-
0x5CB8B4) and retry the blit (NOT SetColorKey) while hr is
DDERR_SURFACELOST 0x887601C2 or DDERR_WASSTILLDRAWING 0x8876021C
(0x5CB8B9-0x5CB8C7; the retry re-enters its own arm's loop so dwTrans
keeps 0x11/0x10).  Falls through to eax=1, ret 0x1C (TRUE).

Ours (src/CInfinity.cpp:437-508) is the same shape: GetCurrentVideoMode
chain, pSurfaces[nSurface], the same guards/bails/clip arithmetic, the
SetColorKey arm through ours' shim vtable slot +0x20 (shim class, no COM
preamble -- platform/ddraw_shim.h), and two do-while loops retrying on
the same two HRESULTs.  The BltFast/CheckResults callees are direct
(non-virtual) calls on both sides, stubbed at the exe addresses /
ours' map symbols; the SetColorKey call is virtual, stubbed by an
'iat'-kind stub whose call magic add_stub writes straight into the fake
vtable block planted at [psurf] (exe slot +0x74, ours +0x20).

Comparability notes: BltFast's `this` is chitin+0x7F2 in the exe vs
ours' own cVideo/cVidBlitter offset -- masked (arg_masks[0]=0); the
&rDest/&rSrc/&{ck,ck} pointer args normalize to shared arg/stack tokens
across sides.  rSrc CONTENTS: the stack region is dropped from the
write lane and _norm has no struct deref, so the case compares what is
observable -- lpSrcRect via arg_cstr (the pointed-to bytes up to the
first NUL: the low byte(s) of rSrc.left, which catches a wrong-direction
clip like x-rDest.left, and pins left==0 on the unclipped sets), plus
the compared destX/destY (max() results), the dwTrans value (arm
selection) and the lost-surface rets sequence.  rSrc.top/right/bottom
are unobservable through this harness and are disclosed here; their
arithmetic mirrors left/top on the same destX/destY gates.  The
DDCOLORKEY struct contents are likewise unobservable: the harness' only
pointer deref is an unbounded NUL walk (arg_cstr) which faults on a
non-string struct (measured), so the {key,key} pointer is masked and
the flag arm is pinned by the SetColorKey call record itself plus
BltFast's dwTrans 0x11-vs-0x10.

Layout: CInfTileSet is never dereferenced by this body (this_size 0xC0,
no members); the planted chain (chitin -> engine -> vmode -> pSurfaces
array -> surface) uses exe literals 0x3C4/+4/+0xA0 on the orig side and
layout.our_offsets('CBaldurChitin'/'CWarp'/'CVidMode') LIVE on the ours
side; block allocation order is identical on both sides so every planted
pointer token compares EQUAL.
"""


CASE = {
    'name': 'CInfTileSet::RenderToSecondary',
    'short': 'InfTileSet::R2S',
    'exe': 0x5CB780,
    'ours': ('map',
             '?RenderToSecondary@CInfTileSet@@QAEHPAVIDirectDrawSurface@@'
             'HABVCRect@@HHII@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfTileSet',
    'this_size': 0xC0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        # image data slots for the chain head: the exe reads the global
        # g_pBaldurChitin at the literal, ours at its own image global
        'gbc_orig': 0x8CF6DC,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'blt_orig': 0x7B68B0,
        'blt_ours': ('map',
                     '?BltFast@CVidBlitter@@QAEHPAVIDirectDrawSurface@@'
                     'II0PAURECT@@I@Z'),
        'chk_orig': 0x799F40,
        'chk_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    psurf = blk_alloc(8)
    rdest = blk_alloc(0x10)
    narg = {k: blk_alloc(4) for k in ('ns', 'x', 'y', 'fl', 'ck')}
    vmode = blk_alloc(0x100)
    sarr = blk_alloc(0x10)
    dsurf = blk_alloc(8)
    chitin = blk_alloc(0x400)
    engine = blk_alloc(0x40)
    vtbl = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                # list order == exe stack order (start() pushes element 0
                # to [ESP+4]): pSurface, nSurface, &rDest, x, y, dwFlags,
                # nColorKey
                [('psurf', psurf, 4, 'ref'),
                 ('nSurface', narg['ns'], 4, 'val'),
                 ('rDest', rdest, 0x10, 'ref'),
                 ('x', narg['x'], 4, 'val'),
                 ('y', narg['y'], 4, 'val'),
                 ('dwFlags', narg['fl'], 4, 'val'),
                 ('nColorKey', narg['ck'], 4, 'val')])
    m.set_arg('nSurface', 0, p('<i', inp['ns']))
    m.set_arg('x', 0, p('<i', inp['x']))
    m.set_arg('y', 0, p('<i', inp['y']))
    m.set_arg('dwFlags', 0, p('<I', inp['flags']))
    m.set_arg('nColorKey', 0, p('<I', inp['ck']))
    m.set_arg('rDest', 0, p('<4i', *inp['rd']))
    if inp['psnull']:
        m.set_arg('psurf', 0, p('<I', 0))
    else:
        m.uc.mem_write(psurf, p('<I', vtbl))
    m.uc.mem_write(sarr + 4 * inp['ns'],
                   p('<I', 0 if inp['dsnull'] else dsurf))

    # vmode chain: exe literals vs ours' live PDB offsets
    if side == 'orig':
        pa_off, pv_off, ps_off = 0x3C4, 4, 0xA0
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        pa_off = layout.our_offsets(pdb, 'CBaldurChitin')['pActiveEngine'][0]
        pv_off = layout.our_offsets(pdb, 'CWarp')['pVidMode'][0]
        ps_off = layout.our_offsets(pdb, 'CVidMode')['pSurfaces'][0]
    m.uc.mem_write(chitin + pa_off, p('<I', engine))
    m.uc.mem_write(addrs['gbc_' + side], p('<I', chitin))
    m.uc.mem_write(engine + pv_off, p('<I', vmode))
    m.uc.mem_write(vmode + ps_off, p('<I', sarr))

    # SetColorKey: virtual through the fake vtable slot -- iat kind, the
    # harness writes its call magic straight into the planted slot (exe
    # +0x74, ours shim +0x20), the designed path for a `call [slot]`
    # target.  The ABIs differ per side and the stub says so: the exe is
    # COM stdcall -- push &ck; push 8; push this; call [edx+0x74] at
    # 0x5cb884-0x5cb888 -- 3 stack args, pop 12 (a thiscall/2/8 stub here
    # under-pops 4 and the epilogue's ret 0x1c then pops data as EIP,
    # measured); ours' shim is a C++ method, this in ECX, 2 stack args.
    # The &DDCOLORKEY pointer is masked on both sides: it is an 8-byte
    # {key,key} struct, not a string, and the harness' only deref is an
    # unbounded NUL walk which faults off the caller's frame here
    # (measured via _apply_stub traceback); the arm is pinned by the
    # call record + dwTrans instead.
    m.add_stub({'name': 'IDirectDrawSurface::SetColorKey', 'kind': 'iat',
                'addr': vtbl + (0x74 if side == 'orig' else 0x20),
                'conv': 'stdcall' if side == 'orig' else 'thiscall',
                'nargs': 3 if side == 'orig' else 2,
                'pop': 12 if side == 'orig' else 8,
                'arg_masks': [None, None, 0],
                'default': {'ret': 0}})
    # BltFast: direct call both sides; `this` masked (exe literal
    # +0x7F2 vs ours' own layout); &rSrc deref'd for rSrc.left's
    # leading bytes (see docstring).  rets scripts the lost-surface
    # retry set (exhausts to 0 = success on the second blit).
    blt = {'name': 'CVidBlitter::BltFast', 'kind': 'code',
           'addr': addrs['blt_' + side], 'conv': 'thiscall',
           'nargs': 6, 'pop': 24,
           'arg_masks': [0] + [None] * 6,
           'arg_cstr': [None] * 5 + [True],
           'default': {'ret': 0}}
    if inp['lost']:
        blt['rets'] = [0x887601C2]
    m.add_stub(blt)
    # CheckResults(hr): the exe retries on the HRESULT in esi, not on
    # the return, so ret 0 is faithful here.
    m.add_stub({'name': 'CVidMode::CheckResults', 'kind': 'code',
                'addr': addrs['chk_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    return m


SETS = {
    # plain blit, else arm (dwTrans 0x10), no clip, nSurface=1
    'A-plain': dict(x=100, y=100, rd=(0, 0, 640, 480), flags=0, ck=0, ns=1,
                    psnull=False, dsnull=False, lost=False),
    # colorkey arm: SetColorKey(8, &{0x1F,0x1F}) then dwTrans 0x11
    'B-colorkey': dict(x=100, y=100, rd=(0, 0, 640, 480), flags=1, ck=0x1F,
                       ns=1, psnull=False, dsnull=False, lost=False),
    # x/y above the dest rect: rSrc.left=5, rSrc.top=3, destX=destY=0
    'C-clip-left-top': dict(x=-5, y=-3, rd=(0, 0, 640, 480), flags=0, ck=0,
                            ns=1, psnull=False, dsnull=False, lost=False),
    # x/y past the bottom-right: destX=600, destY=450, rSrc.right=40,
    # rSrc.bottom=30 (right/bottom clips; left stays 0)
    'D-clip-right-bottom': dict(x=600, y=450, rd=(0, 0, 640, 480), flags=0,
                                ck=0, ns=1, psnull=False, dsnull=False,
                                lost=False),
    # x+64 < rDest.left -> TRUE, no blit
    'E-outside-left': dict(x=-65, y=100, rd=(0, 0, 640, 480), flags=0, ck=0,
                           ns=1, psnull=False, dsnull=False, lost=False),
    # x >= rDest.right -> TRUE, no blit
    'F-outside-right': dict(x=640, y=100, rd=(0, 0, 640, 480), flags=0, ck=0,
                            ns=1, psnull=False, dsnull=False, lost=False),
    # y+64 < rDest.top -> TRUE, no blit
    'G-outside-top': dict(x=100, y=-65, rd=(0, 0, 640, 480), flags=0, ck=0,
                          ns=1, psnull=False, dsnull=False, lost=False),
    # y >= rDest.bottom -> TRUE, no blit
    'H-outside-bottom': dict(x=100, y=480, rd=(0, 0, 640, 480), flags=0,
                             ck=0, ns=1, psnull=False, dsnull=False,
                             lost=False),
    # pSurface NULL -> FALSE, no chain walk beyond the guards
    'I-psurf-null': dict(x=100, y=100, rd=(0, 0, 640, 480), flags=0, ck=0,
                         ns=1, psnull=True, dsnull=False, lost=False),
    # pSurfaces[nSurface] NULL -> FALSE
    'J-dsurf-null': dict(x=100, y=100, rd=(0, 0, 640, 480), flags=0, ck=0,
                         ns=1, psnull=False, dsnull=True, lost=False),
    # BltFast returns DDERR_SURFACELOST once: CheckResults, retry the
    # blit (NOT SetColorKey), second blit succeeds -> TRUE
    'K-lost-retry': dict(x=100, y=100, rd=(0, 0, 640, 480), flags=0, ck=0,
                         ns=1, psnull=False, dsnull=False, lost=True),
}
