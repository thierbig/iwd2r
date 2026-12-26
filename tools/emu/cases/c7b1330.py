"""CVidMosaic::BltFromFX (0x7B1330, 6-arg) vs ours.

BOOL thiscall (ret 0x18: pSurface@E+4, x@E+8, y@E+0xC, &size@E+0x10,
&rClip@E+0x14, dwFlags byte@E+0x18). UTIL_ASSERT(m_nFxSurface != -1):
exe 0x7b1342 cmp eax,-1 / 0x7b1352 jne 0x7b136c, assert push block
0x7b1354..0x7b1369 (line 0x15dd, file 0x8bac90, expr 0x8afc18, call
UtilAssert 0x780c00). The arm is NOT emulated: the exe's UtilAssert
tail-jmps abort (0x780c6d) so the process dies in BOTH binaries -- the
exe's continuation `add esp,0x10` at 0x7b1369 is the MSVC
didn't-know-noreturn artifact, and ours (CUtil.h __declspec(noreturn))
compiles call + int3 dead-end. m_nFxSurface sits at this+0 on both
sides (exe 0x7b1333 mov eax,[ecx]; ours' offset asserted live).

srcRect {0,0,cx,cy} at [esp+0x18..0x24] (zero stores 0x7b1374/78, cx/cy
loads 0x7b137c/7e stores 0x7b1383/89). Four clip adjustments against
rClip (edi, 0x7b1370): left 0x7b1387 cmp x,clip.left -> x=clip.left +
srcRect.left=clip.left-x (arg-slot write 0x7b1391); top 0x7b13a2 ->
y shadow 0x7b13a8 + srcRect.top (0x7b13ae); right 0x7b13b5 lea
cx+x-1, cmp clip.right, jl keep else right=clip.right-x (0x7b13bd);
bottom 0x7b13c6 lea cy+y-1, cmp clip.bottom, jl keep else bottom=
clip.bottom-y (0x7b13ce). Guard 0x7b13d4 (bottom>=top) / 0x7b13e6
(right>=left): failure jumps the skip arm 0x7b150f which does NO blit
and STILL returns 1.

Blit: dwFlags read as a BYTE 0x7b13ee, test al,1 0x7b1404 picks one of
TWO duplicated blocks -- tag 0x11 (0x7b140c..0x7b1494, push 0x11 at
0x7b1427) vs tag 0x10 (0x7b1497..0x7b151e, push 0x10 at 0x7b14b2).
CVidBlitter::BltFast 0x7b68b0 thiscall this=[g_pChitin]+0x7f2
(0x7b142d add ecx,0x7f2 = cVideo.cVidBlitter), stack args (pSurface,
adjusted x [esp+0x30 reload 0x7b1436-side], adjusted y shadow,
pSurfaces[m_nFxSurface] ([ebp]=this, 0x7b142a mov edx,[ebp] then
0x7b1433 mov edx,[eax+edx*4]), &srcRect (each side's own stack local
-- masked), tag). pSurfaces chain is the exe's INLINED
GetCurrentVideoMode: [0x8cf6d8] -> +0x3c4 (0x7b140c, null->0
0x7b141b) -> +4 (0x7b1416) -> +0xa0 (0x7b141d). CheckResults 0x799f40
thiscall this=same chain (0x7b144b..0x7b145f), hr in esi. Retry:
cmp esi,0x887601c2 (DDERR_SURFACELOST... swapped vs source: 0x1c2 at
0x7b1464, 0x21c DDERR_WASSTILLDRAWING 0x7b146c; jne exit 0x7b1472)
then field_1932 [ecx+0x1932] test 0x7b147e/84, je loop-back 0x7b1486
-- same as ours' do-while(!field_1932). BOTH exits `mov eax,1`
(0x7b148b / 0x7b1512) ret 0x18 -- always TRUE.

A terminating TWO-iteration run is impossible (field_1932 is fixed
memory: 0 -> infinite, nonzero -> exit), so error sets use
field_1932=1 (one BltFast+CheckResults, loop exits at the while) and
document this, same as c7ae3f0. Stubs: BltFast + CheckResults both
sides, GetCurrentVideoMode ours-only inline_ok (exe inlines the chain
twice per iteration). BltFast's &srcRect arg is masked (stack local on
both sides); every other arg compares, pinning the adjusted-x/y write
back into the call.
"""

from struct import pack

CASE = {
    'name': 'CVidMosaic::BltFromFX',
    'short': 'c7b1330',
    'exe': 0x7B1330,
    'ours': ('map', '?BltFromFX@CVidMosaic@@QAEHPAVIDirectDrawSurface@@HHABVCSize@@ABVCRect@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidMosaic',
    'this_size': 0xB4,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'u32',
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'blt_orig': 0x7B68B0,
        'blt_ours': 'CVidBlitter::BltFast',
        'chk_orig': 0x799F40,
        'chk_ours': 'CVidMode::CheckResults',
        'gvm_ours': 'CChitin::GetCurrentVideoMode',
    },
}

_OFFS = {}

_EXE_OFFS = {
    # exe listing literals; ours-side values come from layout.our_offsets.
    'fx': 0x0,          # 0x7b1333 mov eax,[ecx] (CVidMosaic::m_nFxSurface)
    'pae': 0x3C4,       # 0x7b140c mov eax,[ecx+0x3c4] (CChitin::pActiveEngine)
    'pvm': 0x4,         # 0x7b1416 mov eax,[eax+4] (CWarp::pVidMode)
    'psurf': 0xA0,      # 0x7b141d mov eax,[eax+0xa0] (CVidMode::pSurfaces)
    'blt': 0x7F2,       # 0x7b142d add ecx,0x7f2 (cVideo+8 cVidBlitter)
    'flag': 0x1932,     # 0x7b147e mov eax,[ecx+0x1932] (CChitin::field_1932)
}

_BASE = {
    'fx': 1,
    'x': 100,
    'y': 50,
    'cx': 64,
    'cy': 48,
    'clip': (0, 0, 1000, 1000),
    'flags': 0,
    'bltret': 0,
    'flag1932': 0,
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        vc = layout.our_offsets(pdb, 'CVidMosaic')
        cc = layout.our_offsets(pdb, 'CChitin')
        vm = layout.our_offsets(pdb, 'CVidMode')
        off = {
            'fx': vc['m_nFxSurface'][0],
            'pae': cc['pActiveEngine'][0],
            'pvm': layout.nested_offset(pdb, 'CWarp', ('pVidMode',)),
            'psurf': vm['pSurfaces'][0],
            'blt': layout.nested_offset(pdb, 'CChitin',
                                        ('cVideo', 'cVidBlitter')),
            'flag': cc['field_1932'][0],
        }
        assert off['fx'] == 0, 'exe reads m_nFxSurface at [this]'
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = pack
    BLK_PTR[0] = BLK_LO
    off = _build_offsets(side, pe)
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x1A00)
    warp = blk_alloc(0x10)
    mode = blk_alloc(0x100)
    surfarr = blk_alloc(0x20)
    sfa = blk_alloc(4)
    sfb = blk_alloc(4)
    clipb = blk_alloc(0x10)
    sizeb = blk_alloc(8)
    dstb = blk_alloc(4)
    dstv = blk_alloc(4)
    xb = blk_alloc(4)
    yb = blk_alloc(4)
    fb = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pSurface', dstb, 4, 'val'), ('x', xb, 4, 'val'),
                 ('y', yb, 4, 'val'), ('size', sizeb, 8, 'ref'),
                 ('rClip', clipb, 0x10, 'ref'), ('dwFlags', fb, 4, 'val')])
    m.set_arg('pSurface', 0, p('<I', dstv))
    m.set_arg('x', 0, p('<i', inp['x']))
    m.set_arg('y', 0, p('<i', inp['y']))
    m.set_arg('dwFlags', 0, p('<I', inp['flags']))
    m.uc.mem_write(sizeb, p('<ii', inp['cx'], inp['cy']))
    m.uc.mem_write(clipb, p('<4i', *inp['clip']))

    m.set_this(off['fx'], p('<i', inp['fx']))
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chitin))
    m.uc.mem_write(chitin + off['pae'], p('<I', warp))
    m.uc.mem_write(warp + off['pvm'], p('<I', mode))
    m.uc.mem_write(mode + off['psurf'], p('<I', surfarr))
    m.uc.mem_write(surfarr, p('<II', sfa, sfa))
    m.uc.mem_write(surfarr + 4 * inp['fx'], p('<I', sfb))
    m.uc.mem_write(chitin + off['flag'], p('<I', inp['flag1932']))

    m.add_stub({'name': 'CVidBlitter::BltFast', 'kind': 'code',
                'addr': addrs['blt_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 0x18,
                'arg_masks': [None, None, None, None, None, 0, None],
                'default': {'ret': inp['bltret']}})
    m.add_stub({'name': 'CVidMode::CheckResults', 'kind': 'code',
                'addr': addrs['chk_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gvm_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': mode}})
    return m


def _s(**kw):
    base = dict(_BASE)
    base.update(kw)
    return base


SETS = {
    'A-happy-nokey': _s(),
    'B-colorkey-tag': _s(flags=1),
    'C-clip-left-top': _s(clip=(120, 70, 1000, 1000)),
    'D-clip-right-btm': _s(clip=(0, 0, 130, 80)),
    'E-empty-rect-skip': _s(clip=(0, 0, 50, 30)),
    'F-lost-exit': _s(bltret=0x887601C2, flag1932=1),
    'G-wasstill-exit': _s(bltret=0x8876021C, flag1932=1),
    'H-negative-xy': _s(x=-20, y=-30),
    'I-zero-size': _s(cx=0, cy=0),
}
