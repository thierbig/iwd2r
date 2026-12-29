"""0x7B0490 CVidCell::BltBackGroundToFx -- differential emu case.

thiscall, 4 stack args (pSurface IDirectDrawSurface*, CRect& rSrc,
const CRect& rClip, DWORD dwFlags), void, ret 0x10.  Evidence
docs/evidence/7B0490.md / ours src/CVidCell.cpp:1882.

Shape: m_nFxSurface (this+4, CVidImage base first member after the
vptr) == -1 -> UTIL_ASSERT (noreturn both sides, terminated-compare).
Then rSrc is intersected with rClip into the stack-local rSrcSurface
(all intersection writes are stack writes, dropped); destX/destY keep
the clip offsets.  dwFlags 0x10/0x20 (mirror x/y) -> the CVidBlitter::
Blt branch: builds a stack RECT rDest from destX/destY and rSrc's
width/height and a DDBLTFX (dwSize 100, dwDDFX 2/4), Blt(pSurfaces[
m_nFxSurface], &rDest, pSurface, &rSrc, DDBLT_WAIT|DDBLT_DDFX, &fx)
with NO empty-rect gate (the do-while always runs once), then
CheckResults(hr), retrying while hr is SURFACELOST/WASSTILLDRAWING.
Otherwise the BltFast branch, gated on the clipped rect being
non-empty (rSrcSurface.top < bottom && left < right -- the fixed
0x7B0490 empty-rect skip): BltFast(pSurfaces[m_nFxSurface], destX,
destY, pSurface, &rSrcSurface, DDBLTFAST_WAIT=0x10), CheckResults,
same retry loop with the extra [g_pChitin+0x1932] early-out (returns
through the loop CONDITION when field_1932 is set).

Surfaces: both sides walk the same planted chain
[g_pChitin]+0x3c4 pActiveEngine -> [+4] vidmode -> [+0xa0] pSurfaces
-> [nFx]; ours calls GetCurrentVideoMode out-of-line (inline_ok) where
the exe inlines the pick.  Blt/BltFast/CheckResults receiver is the
embedded cVideo.cVidBlitter (chitin+0x7f2, same blob address both
sides).

Stub plan (RestoreBackground c7ae140 pattern): BltFast/Blt RECORDED
paired, 'rets' scripts the per-call HRESULT sequence (exhausts to
DD_OK = the break value) so the iteration count and each hr are
measured; dest/x/y/src/flags lanes compare (a swapped surface or
offset DIFFs); the stack-local rect/DDBLTFX pointers masked (their
content lives in dropped stack writes, pinned by the listings).
CheckResults recorded thiscall 1 (the receiver lane proves the
per-iteration vidmode re-pick).  UtilAssert cdecl noreturn, all args
masked (__LINE__/strings are per-image artifacts, c7af060 pattern).

Sets cover: plain BltFast once, WASSTILL retry, retry then field_1932
flip exit, mirror-x Blt, mirror-xy Blt, mirror with an empty clipped
rect (no gate -> still blits), non-mirror empty clipped rect (no
calls), m_nFxSurface == -1 assert.  Expected EQUAL(state) throughout:
no state outside stack is written by either side (the flips write is a
blk-lane recorded on both sides).

Second read (Task 259): the whole listing 0x7B0490..0x7B06D4 against
src/CVidCell.cpp:1902, the same everywhere: the m_nFxSurface == -1 assert
(line 0x132C = 4908), the rSrc copy, the two strict-< dest tests (destX /
destY = clip - ORIGINAL rSrc edge, 0x7B04F5 / 0x7B0508), the two >= clamps
(0x7B0515 / 0x7B0522), the mirror pick and eax,0x10 / test cl,0x20, the
BltFast gate top < bottom && left < right (jge 0x7B06CA), the DDBLTFX
(dwSize 0x64, dwDDFX 2 / |4), rDest from destX / destY and the original
rSrc width / height, Blt(&rDest, pSurface, &rSrc, 0x1000800, &fx) rebuilt
per round, the two retry loops (Blt: je 0x7B0627 for either hr; BltFast:
the field_1932 test at 0x7B05DE with ecx = g_pChitin reloaded at 0x7B05D8).

CASE GAP found here and closed: the &rSrcSurface / &rDest / &fx arguments
were masked, so the intersection result and the rDest / DDBLTFX built by
the function were never compared (they live only in stack writes) -- the
records now carry their fields through the pointers (arg_dwords): the
clipped rect in every BltFast call, rDest + rSrc + fx in every Blt call.

12 new sets, written by hand: edge-equal (strict < vs >=), clip-right-only,
clip-all-four, mirror-y (dwDDFX 4), mirror-lost-flip-ignored (Blt loop has
no field_1932 exit), mirror-retry-mixed, lost-flip-nth2, retry-3,
flags-0x40-fast, flags-0x11, flags-hi-bit, nfx-3.

NOT TESTED: the four pActiveEngine == NULL arms (0x7B0578 / 0x7B05BA /
0x7B0663 / 0x7B06A8: the next instruction reads [0xA0] through the NULL
in the exe too -- UB); m_nFxSurface other negatives (pSurfaces[-n]: an
out-of-bounds read in the exe); the uninitialized DDBLTFX fields beyond
dwSize / dwDDFX; UtilAssert arguments; the callee bodies (Blt, BltFast,
CheckResults -- own cases).
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8
EXE_OFF_ACT = 0x3C4
EXE_OFF_PSURF = 0xA0
EXE_OFF_BLIT = 0x7F2
EXE_OFF_1932 = 0x1932
HR_LOST = 0x887601C2
HR_WASSTILL = 0x8876021C

CASE = {
    'name': 'CVidCell::BltBackGroundToFx',
    'short': 'c7b0490',
    'exe': 0x7B0490,
    'ours': ('map', '?BltBackGroundToFx@CVidCell@@QAEXPAVIDirectDraw'
                    'Surface@@AAVCRect@@ABV3@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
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
        # ours-only out-of-line vidmode pick (exe inlines it)
        'getvm_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

# exe literal m_nFxSurface offset; ours resolved live and asserted equal
EXE_OFF_FX = 0x4

_BASE = dict(nfx=1, l=100, t=100, r=200, b=200,
             cl=0, ct=0, cr=640, cb=480,
             flags=0, hrs=(0,), flip=False, flip_nth=1)

SETS = {
    'fast':        dict(_BASE),
    'retry':       dict(_BASE, hrs=(HR_WASSTILL, 0)),
    'lost-flip':   dict(_BASE, hrs=(HR_LOST,), flip=True),
    'mirror-x':    dict(_BASE, flags=0x10),
    'mirror-xy':   dict(_BASE, flags=0x30),
    'mirror-empty': dict(_BASE, flags=0x10,
                         cl=300, ct=300, cr=400, cb=400),
    'empty':       dict(_BASE, cl=300, ct=300, cr=400, cb=400),
    'badfx':       dict(_BASE, nfx=-1),
    # ---- second read (Task 259) ----
    # left == clip.left and right == clip.right: the strict < of the two
    # dest tests (jge 0x7B04F3 / 0x7B0506) leaves destX/destY at 0, the >=
    # of the two clamps (jl 0x7B051C / 0x7B0527) rewrites the same values
    'edge-equal':  dict(_BASE, cl=100, ct=100, cr=200, cb=200),
    # only the right edge clipped: dest stays 0, rSrcSurface = (100,100,
    # 150,200) must arrive in the BltFast record
    'clip-right-only': dict(_BASE, cr=150),
    # both dest offsets at once and both far edges clipped
    'clip-all-four': dict(_BASE, cl=120, ct=140, cr=180, cb=170),
    # 0x20 alone: DDBLTFX dwDDFX = 4 (or al,4 at 0x7B061A)
    'mirror-y':    dict(_BASE, flags=0x20),
    # the Blt loop has no field_1932 exit: three LOST results = three Blt
    # calls although the flag flips on the first (je 0x7B0627 twice)
    'mirror-lost-flip-ignored': dict(_BASE, flags=0x10,
                                     hrs=(HR_LOST, HR_LOST, HR_LOST),
                                     flip=True, flip_nth=1),
    # WASSTILLDRAWING, then SURFACELOST, then OK on the Blt path
    'mirror-retry-mixed': dict(_BASE, flags=0x30,
                               hrs=(HR_WASSTILL, HR_LOST, 0)),
    # the field_1932 exit fires on the SECOND call (the first LOST result
    # goes round the loop): two BltFast calls, not three
    'lost-flip-nth2': dict(_BASE, hrs=(HR_LOST, HR_LOST, HR_LOST),
                           flip=True, flip_nth=2),
    # three retries on the BltFast path (4 calls)
    'retry-3':     dict(_BASE, hrs=(HR_WASSTILL, HR_LOST, HR_WASSTILL)),
    # other dwFlags bits: 0x40 alone is no mirror (BltFast), 0x11 is
    # mirror-x plus a bit nobody reads (and eax,0x10 / test cl,0x20)
    'flags-0x40-fast': dict(_BASE, flags=0x40),
    'flags-0x11':  dict(_BASE, flags=0x11),
    'flags-hi-bit': dict(_BASE, flags=0x80000010),
    # a surface further up the pSurfaces array ([nFx*4] at 0x7B059B)
    'nfx-3':       dict(_BASE, nfx=3),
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
            # CVidImage base member; CVidCell's vptr precedes the base
            off_fx = layout.our_offsets(pdb, 'CVidImage')['m_nFxSurface'][0] + 4
        off = {
            'fx': off_fx,
            'act': layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0],
            'psrf': layout.our_offsets(pdb, 'CVidMode')['pSurfaces'][0],
            'blit': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'cVidBlitter')),
            'f1932': layout.our_offsets(pdb, 'CChitin')['field_1932'][0],
        }
    else:
        off = dict(fx=EXE_OFF_FX, act=EXE_OFF_ACT, psrf=EXE_OFF_PSURF,
                   blit=EXE_OFF_BLIT, f1932=EXE_OFF_1932)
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
    surf = [blk_alloc(4) for _ in range(4)]   # pSurfaces[0..3]
    fxsurf = blk_alloc(4)                     # the pSurface arg
    rsrc = blk_alloc(0x10)
    rclip = blk_alloc(0x10)
    flags = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pSurface', fxsurf, 4, 'ref'),
                 ('rSrc', rsrc, 0x10, 'ref'),
                 ('rClip', rclip, 0x10, 'ref'),
                 ('dwFlags', flags, 4, 'val')])
    m.set_arg('pSurface', 0, pack('<I', fxsurf))
    m.set_arg('rSrc', 0, pack('<4i', inp['l'], inp['t'], inp['r'], inp['b']))
    m.set_arg('rClip', 0, pack('<4i', inp['cl'], inp['ct'],
                               inp['cr'], inp['cb']))
    m.set_arg('dwFlags', 0, pack('<I', inp['flags']))
    m.uc.mem_write(this + off['fx'], pack('<i', inp['nfx']))

    # chitin / vidmode chain + embedded blitter receiver blob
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
    # BltFast(pSurfaces[nFx], destX, destY, pSurface, &rSrcSurface, 0x10):
    # the clipped rect is a stack temporary -- its four fields are recorded
    # through the pointer (arg_dwords), so the intersection itself compares
    stub('CVidBlitter::BltFast', addrs['bltfast_' + side], 'thiscall',
         6, 24, arg_masks=[None] * 7, arg_dwords={5: [0, 4, 8, 12]}, **kw)
    # Blt(pSurfaces[nFx], &rDest, pSurface, &rSrc, 0x1000800, &fx): rDest
    # (4 fields), the rSrc passed through (4) and the DDBLTFX (dwSize,
    # dwDDFX) are stack temporaries -- recorded through their pointers
    stub('CVidBlitter::Blt', addrs['blt_' + side], 'thiscall',
         6, 24, arg_masks=[None] * 7,
         arg_dwords={2: [0, 4, 8, 12], 4: [0, 4, 8, 12], 6: [0, 4]}, **kw)
    stub('CVidMode::CheckResults', addrs['checkres_' + side],
         'thiscall', 1, 4)
    # __LINE__/__FILE__/#cond/text are per-image artifacts; both real
    # implementations never return -> terminated-compare EQUAL
    stub('CUtil::UtilAssert', addrs['assert_' + side], 'cdecl',
         4, 0, arg_masks=[0, 0, 0, 0], noreturn=True)
    return m
