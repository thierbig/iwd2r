"""0x7B06E0 CVidCell::BltFromFX -- differential emu case.

thiscall, 5 stack args (pSurface IDirectDrawSurface*, x, y,
const CRect& rClip, DWORD dwFlags), BOOL (both sides end in
`return 1`), ret 0x14.  Evidence docs/evidence/7B06E0.md / ours
src/CVidCell.cpp:1956.

Shape: m_nFxSurface (this+4) == -1 -> UTIL_ASSERT (noreturn both
sides, terminated-compare).  Then the frame rectangle comes from
m_pFrame (this+0xD0, FRAMEENTRY width/height shorts at +0/+2) placed
at (x, y), intersected with rClip (all clip math into stack locals,
dropped): srcX/srcY keep the clip offsets and the width/height clamp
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
stack-local rect/DDBLTFX pointers masked, value lanes unmasked
(swapped surface or clipped x/y DIFFs); recorded CheckResults (the
receiver lane proves the per-iteration re-pick); noreturn UtilAssert
with all args masked.

Sets cover: plain blit inside the clip, clipped entry (negative x/y
-> nonzero src offsets), WASSTILL retry, retry then field_1932 flip
exit, mirror-x Blt, mirror-xy Blt, mirror with disjoint clip (no gate
-> still blits), disjoint clip non-mirror (no calls, returns 1),
m_nFxSurface == -1 assert.  Expected EQUAL(state) on every set.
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
    stub('CVidBlitter::BltFast', addrs['bltfast_' + side], 'thiscall',
         6, 24, arg_masks=[None, None, None, None, None, 0, None], **kw)
    # Blt(pSurface, &rDest, pSurfaces[nFx], &rSrc, 0x1008800, &fx)
    stub('CVidBlitter::Blt', addrs['blt_' + side], 'thiscall',
         6, 24, arg_masks=[None, None, 0, None, 0, None, 0], **kw)
    stub('CVidMode::CheckResults', addrs['checkres_' + side],
         'thiscall', 1, 4)
    stub('CUtil::UtilAssert', addrs['assert_' + side], 'cdecl',
         4, 0, arg_masks=[0, 0, 0, 0], noreturn=True)
    return m
