"""0x7B06E0 CVidCell::BltFromFX -- differential emu case.

thiscall, 5 stack args (pSurface IDirectDrawSurface*, x, y,
const CRect& rClip, DWORD dwFlags), BOOL (both sides end in
`return 1`), ret 0x14.  Evidence docs/evidence/7B06E0.md / ours
src/CVidCell.cpp:1956.

Shape: m_nFxSurface (this+4) == -1 -> UTIL_ASSERT (noreturn both
sides, terminated-compare).  Then the frame rectangle comes from
m_pFrame (this+0xD0, FRAMEENTRY width/height shorts at +0/+2) placed
at (x, y), intersected with rClip (the clip math lands in stack
locals, compared through arg_dwords since the second read):
srcX/srcY keep the clip offsets and the width/height clamp
against the clip's right/bottom.  Gate: srcY < height && srcX < width
(an empty/disjoint clip blits nothing).  dwFlags 0x10/0x20 ->
CVidBlitter::Blt branch (stack RECT {x,y,w,h} + DDBLTFX dwSize 100
dwDDFX 2/4, args pSurface, pSurfaces[m_nFxSurface], 0x1008800), no
empty gate, do-while retry on SURFACELOST/WASSTILLDRAWING.  Otherwise
BltFast(pSurface, x, y, pSurfaces[m_nFxSurface], &stackRect, 0x11),
CheckResults(hr), retry loop with the [g_pChitin+0x1932] early-out
(returns 1 through the loop condition when field_1932 is set).

Surfaces: same planted chain as c7b0490/c7ae140 ([g_pChitin]+0x3c4 ->
[+4] -> [+0xa0] -> [nFx]); ours picks the vidmode via the out-of-line
GetCurrentVideoMode (inline_ok).  Blt/BltFast/CheckResults receiver is
the embedded cVideo.cVidBlitter blob (chitin+0x7f2, same address both
sides).  Stub plan identical to c7b0490: recorded BltFast/Blt with
scripted 'rets' hr sequences (iteration count + each hr measured),
recorded CheckResults (the receiver lane proves the per-iteration
re-pick), noreturn UtilAssert with all args masked.

Second read (task 259), listing 0x7B06E0-0x7B097F against
src/CVidCell.cpp:1976: same, no src change.  CASE DEFECT: the stack
RECT / DDBLTFX pointers were MASKED, so the clip arithmetic -- the
whole body -- was never compared ("all clip math into stack locals,
dropped").  Now arg_dwords record what they point to: BltFast &rSrc
(left, top, right, bottom), Blt &rDest (x, y, w, h), &rSrc, &fx
(dwSize +0, dwDDFX +4).  Both sides read x and y as full dwords
(exe 0x7B06F3 / 0x7B06E7, ours 0x85DAD7 / 0x85DADB): a short
parameter is a 32-bit slot.

Sets cover: plain blit inside the clip, clipped entry (negative x/y
-> nonzero src offsets), WASSTILL retry, retry then field_1932 flip
exit, mirror-x Blt, mirror-xy Blt, mirror with disjoint clip (no gate
-> still blits), disjoint clip non-mirror (no calls, returns 1),
m_nFxSurface == -1 assert; edges (x == rClip.left: no cut, one below:
src.left 1; x + w - 1 == rClip.right still cuts by one, one less
does not; same for the bottom; both; negative origin with the far
edges cut; one pixel left), empty frame (w or h 0: no calls),
foreign flag bits (0x4080 fast path, 0x8010 mirror), Blt do-while
over three and four rounds (both hr arms, rDest / rSrc read again
each round), four BltFast rounds, field_1932 flipped at the 2nd call.
Expected EQUAL on every set.

Not tested here: the real CVidBlitter::Blt / BltFast / CheckResults
(own cases), m_pFrame beyond the width/height shorts.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8
EXE_OFF_ACT = 0x3C4
EXE_OFF_PSURF = 0xA0
EXE_OFF_BLIT = 0x7F2
EXE_OFF_1932 = 0x1932
EXE_OFF_FRAME = 0xD0
HR_LOST = 0x887601C2
HR_WASSTILL = 0x8876021C

CASE = {
    'name': 'CVidCell::BltFromFX',
    'short': 'c7b06e0',
    'exe': 0x7B06E0,
    'ours': ('map', '?BltFromFX@CVidCell@@QAEHPAVIDirectDrawSurface@@'
                    'HHABVCRect@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gchitin_orig': EXE_G_CHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'bltfast_orig': 0x7B68B0,
        'bltfast_ours': ('map', '?BltFast@CVidBlitter@@QAEHPAVIDirectDraw'
                                'Surface@@II0PAURECT@@I@Z'),
        'blt_orig': 0x7B6840,
        'blt_ours': ('map', '?Blt@CVidBlitter@@QAEHPAVIDirectDrawSurface'
                            '@@PAURECT@@01IPAUDDBLTFX@@@Z'),
        'checkres_orig': 0x799F40,
        'checkres_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        'getvm_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

EXE_OFF_FX = 0x4

_BASE = dict(nfx=1, fw=64, fh=64, x=10, y=20,
             cl=0, ct=0, cr=100, cb=100,
             flags=0, hrs=(0,), flip=False, flip_nth=1)

SETS = {
    'fast':        dict(_BASE),
    'clipped':     dict(_BASE, x=-10, y=-20, cr=64, cb=64),
    'retry':       dict(_BASE, hrs=(HR_WASSTILL, 0)),
    'lost-flip':   dict(_BASE, hrs=(HR_LOST,), flip=True),
    'mirror-x':    dict(_BASE, flags=0x10),
    'mirror-xy':   dict(_BASE, flags=0x30),
    'mirror-empty': dict(_BASE, flags=0x10, x=500, y=500),
    'empty':       dict(_BASE, x=500, y=500),
    'badfx':       dict(_BASE, nfx=-1),
    # second read (task 259): the clip arithmetic and the DDBLTFX were
    # never compared -- the RECT / DDBLTFX pointers were masked (arg_dwords
    # now records what they point to).  Edges are signed and '>=':
    # x + w - 1 == rClip.right still cuts, one less does not.
    'edge-x-eq-cl':   dict(_BASE, x=0),
    'edge-x-below':   dict(_BASE, x=-1),
    'right-hit-1':    dict(_BASE, x=37),          # 37+63 == 100
    'right-miss-1':   dict(_BASE, x=36),          # 36+63 == 99
    'bottom-hit-1':   dict(_BASE, y=37),
    'both-hit':       dict(_BASE, x=90, y=95),
    'neg-and-hit':    dict(_BASE, x=-10, y=-20, fw=200, fh=200),
    'clip-1px':       dict(_BASE, cr=11, cb=21),
    'clip-neg-origin': dict(_BASE, x=-60, cl=-50, ct=-50, cr=0, cb=0),
    'zero-w':         dict(_BASE, fw=0),
    'zero-h':         dict(_BASE, fh=0),
    'flags-other-fast': dict(_BASE, flags=0x4080),
    'flags-other-mirror': dict(_BASE, flags=0x10 | 0x8000),
    # Blt do-while: three rounds, rDest / rSrc read again each round
    'mirror-retry':   dict(_BASE, flags=0x10,
                           hrs=(HR_LOST, HR_WASSTILL, 0)),
    'mirror-y-retry': dict(_BASE, flags=0x20,
                           hrs=(HR_WASSTILL, HR_WASSTILL, HR_LOST, 0)),
    'fast-retry-long': dict(_BASE,
                            hrs=(HR_WASSTILL, HR_LOST, HR_WASSTILL, 0)),
    'lost-flip-2nd':  dict(_BASE, hrs=(HR_LOST, HR_LOST, 0), flip=True,
                           flip_nth=2),
    'mirror-clip-retry': dict(_BASE, flags=0x30, x=37, y=37, cl=2, ct=3,
                              hrs=(HR_WASSTILL, HR_LOST, 0)),
}

_OFFS = {}


def _offs(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        vc = layout.our_offsets(pdb, 'CVidCell')
        if 'm_nFxSurface' in vc:
            off_fx = vc['m_nFxSurface'][0]
        else:
            off_fx = layout.our_offsets(pdb, 'CVidImage')['m_nFxSurface'][0] + 4
        off = {
            'fx': off_fx,
            'frame': vc['m_pFrame'][0],
            'act': layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0],
            'psrf': layout.our_offsets(pdb, 'CVidMode')['pSurfaces'][0],
            'blit': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'cVidBlitter')),
            'f1932': layout.our_offsets(pdb, 'CChitin')['field_1932'][0],
        }
    else:
        off = dict(fx=EXE_OFF_FX, frame=EXE_OFF_FRAME, act=EXE_OFF_ACT,
                   psrf=EXE_OFF_PSURF, blit=EXE_OFF_BLIT, f1932=EXE_OFF_1932)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack
    off = _offs(side, pe)

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)
    engine = blk_alloc(0x10)
    vm = blk_alloc(0x100)
    sarr = blk_alloc(0x20)
    surf = [blk_alloc(4) for _ in range(4)]
    fxsurf = blk_alloc(4)
    frame = blk_alloc(0x10)
    rclip = blk_alloc(0x10)
    xblk = blk_alloc(4)
    yblk = blk_alloc(4)
    flags = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pSurface', fxsurf, 4, 'ref'),
                 ('x', xblk, 4, 'val'),
                 ('y', yblk, 4, 'val'),
                 ('rClip', rclip, 0x10, 'ref'),
                 ('dwFlags', flags, 4, 'val')])
    m.set_arg('pSurface', 0, pack('<I', fxsurf))
    m.set_arg('x', 0, pack('<i', inp['x']))
    m.set_arg('y', 0, pack('<i', inp['y']))
    m.set_arg('rClip', 0, pack('<4i', inp['cl'], inp['ct'],
                               inp['cr'], inp['cb']))
    m.set_arg('dwFlags', 0, pack('<I', inp['flags']))
    m.uc.mem_write(this + off['fx'], pack('<i', inp['nfx']))
    # FRAMEENTRY: nonzero centre shorts at +4/+6 are what the Render
    # path reads; BltFromFX only reads the w/h shorts at +0/+2
    m.uc.mem_write(this + off['frame'], pack('<I', frame))
    m.uc.mem_write(frame, pack('<hh', inp['fw'], inp['fh']))

    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['act'], pack('<I', engine))
    m.uc.mem_write(engine + 4, pack('<I', vm))
    m.uc.mem_write(vm + off['psrf'], pack('<I', sarr))
    for i, s in enumerate(surf):
        m.uc.mem_write(sarr + 4 * i, pack('<I', s))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0}}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        stub('CChitin::GetCurrentVideoMode', addrs['getvm_ours'],
             'thiscall', 0, 0, default={'ret': vm}, inline_ok=True)

    kw = {'rets': list(inp['hrs'])}
    if inp['flip']:
        kw['flips'] = [{'nth': inp['flip_nth'],
                        'addr': chitin + off['f1932'], 'val': 1}]
    # BltFast(pSurface, x, y, pSurfaces[nFx], &stackRect, 0x11)
    # arg_dwords: the clip arithmetic IS this function -- the pointed-to
    # RECT (left, top, right, bottom) is the claim, not the stack address.
    stub('CVidBlitter::BltFast', addrs['bltfast_' + side], 'thiscall',
         6, 24, arg_masks=[None, None, None, None, None, 0, None],
         arg_dwords={5: [0, 4, 8, 12]}, **kw)
    # Blt(pSurface, &rDest, pSurfaces[nFx], &rSrc, 0x1008800, &fx)
    # rDest (x, y, w, h), rSrc RECT, DDBLTFX dwSize +0 / dwDDFX +4.
    stub('CVidBlitter::Blt', addrs['blt_' + side], 'thiscall',
         6, 24, arg_masks=[None, None, 0, None, 0, None, 0],
         arg_dwords={2: [0, 4, 8, 12], 4: [0, 4, 8, 12], 6: [0, 4]}, **kw)
    stub('CVidMode::CheckResults', addrs['checkres_' + side],
         'thiscall', 1, 4)
    stub('CUtil::UtilAssert', addrs['assert_' + side], 'cdecl',
         4, 0, arg_masks=[0, 0, 0, 0], noreturn=True)
    return m
