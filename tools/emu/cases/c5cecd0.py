"""0x5CECD0 CInfinity::OutlinePoly -- differential emu case.

exe: thiscall, ret 0x10; (pPoly const CPoint*, nVertices SHORT,
&rClip CRect, rgbColor COLORREF).  Listing /tmp/task113/5CECD0.asm;
ours src/CInfinity.cpp `// 0x5CECD0`.  Shape:

  guards:   pPoly NULL (0x5CECD7 `test eax,eax` -> 0x5CEDCE) or
            nVertices < 2 (0x5CECDE `cmp word ptr [esp+0x24],2` /
            0x5CECE4 `jl`) -> 0x5CEDCE `xor al,al; ret 0x10`.  The exe
            reads ONLY the low word of the nVertices arg home; sets
            keep nVertices in [1,3] so word == dword.  Guard exit
            zeroes only AL (eax still holds pPoly there), ours returns
            full FALSE -- compared through returns 'u8'.
  offset:   ptOffset = (nCurrentX [this+0x90] - rViewPort.left
            [this+0x48], nCurrentY [this+0x94] - rViewPort.top
            [this+0x4c]) (0x5CECF3-0x5CED0F), locals on the stack.
  clip:     rSurface = (max(rViewPort.left, rClip.left - off.x),
            max(rViewPort.top, rClip.top - off.y),
            min(rViewPort.right - 1, rClip.right - off.x),
            min(rViewPort.bottom - 1, rClip.bottom - off.y)) --
            the `dec` before the right/bottom mins at 0x5CED13
            (vp.bottom) / 0x5CED2E (vp.right) is the -1.
  chain:    colour transforms through g_pChitin [0x8CF6D8] ->
            [+0x3C4] warp engine (0x5CED51, null-checked) -> [+4]
            pVidMode, ApplyFadeAmount 0x795FB0 then a RELOAD of the
            chain and ApplyBrightnessContrast 0x795E00 -- the sentinel
            rets flow into the virtual call's colour arg.
  tail:     pVidMode = [this+0x1C] (0x5CEDA4), virtual OutlinePoly
            through vtable slot +0xB0 (0x5CEDAF `call [edx+0xb0]`,
            5 stack args) -- ours resolves the SAME slot (build
            0x65d549 `call [edx+0xb0]`); its return is OutlinePoly's.

Ours walks the chain by CALLING CChitin::GetCurrentVideoMode twice
(real code, not stubbed) and dispatches through the member pVidMode;
the fixture plants warp->pVidMode == this->pVidMode == the same vm
block on both sides so both tails hit the same stub.

Stubs: fade/bri are COMPARED `code` stubs at the real addresses both
sides (arg_cstr on the colour slot + this), sentinel rets
FADE_RET -> BRI_RET chained.  The virtual OutlinePoly is an `iat`
stub planted at vtable slot +0xB0 of the synthetic vtable (c5cb4a0
RenderPointer/GetFXSurfacePtr precedent); arg_cstr aligns to the
6-slot raw list [ECX]+5 stack args and derefs the vm this, &rSurface
(the min/max RESULT, stack local on both sides so it is
content-compared) and &ptOffset; nVertices and the colour dword
compare raw.

Layout: members rViewPort/nCurrentX/nCurrentY/pVidMode resolved
per side through ctx['off'] (exe literals from ours' pinned header
comments; ours live from the PDB).  pPoly is planted via a value cell
so the NULL set pushes 0 (c5cb4a0 pvm precedent).
"""

CASE = {
    'name': 'CInfinity::OutlinePoly',
    'short': 'outline clip math + vidmode dispatch',
    'exe': 0x5CECD0,
    'ours': 'CInfinity::OutlinePoly',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('rViewPort', 'nCurrentX', 'nCurrentY', 'pVidMode'),
    'field_mapped': True,
    'extra': {
        'fade_orig': 0x795FB0,      # CVidMode::ApplyFadeAmount(COLORREF)
        'bri_orig': 0x795E00,       # CVidMode::ApplyBrightnessContrast
        'gchitin_orig': 0x8CF6D8,   # g_pChitin (warp chain)
        'fade_ours': ('map', '?ApplyFadeAmount@CVidMode@@QAEII@Z'),
        'bri_ours': ('map', '?ApplyBrightnessContrast@CVidMode@@QAEII@Z'),
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u8',
}

SETS = {
    # pPoly NULL -> guard exit, FALSE, zero calls (chain still planted)
    's1-poly-null': dict(nvert=3, ppnull=True),
    # nVertices 1 < 2 -> guard exit (word read: low word == 1)
    's2-nvert-1': dict(nvert=1),
    # minimum live poly, no scroll offset, clip == viewport: -1 shows
    # on right/bottom (639/479), max takes the viewport terms
    's3-min-verts': dict(nvert=2,
                         clip=(10, 20, 640, 480)),
    # scrolled +7/+9: ptOffset shifts every clip term; mins take the
    # clip side (633/471)
    's4-scrolled': dict(nvert=3, curr=(17, 29),
                        clip=(10, 20, 640, 480)),
    # clip far beyond the viewport: mins clamp to vp.right-1/vp.bottom-1,
    # maxes keep vp.left/top
    's5-clip-beyond': dict(nvert=3,
                           clip=(0xFF9CFF9C, 0xFF9CFF9C, 900, 700)),
    # clip fully inside: all four terms come from the clip
    's6-clip-inside': dict(nvert=3,
                           clip=(100, 100, 300, 200)),
    # scrolled LEFT of the viewport origin (negative ptOffset.x):
    # clip.left - (-7) > vp.left so the max takes the clip term
    's7-negative-offset': dict(nvert=3, curr=(3, 20),
                               clip=(10, 20, 640, 480)),
}

# fixture geometry: rViewPort (10,20,640,480); nCurrentX/Y default
# (10,20) -> ptOffset (0,0).  All ref-block dwords avoid zero bytes so
# arg reads see exactly the planted values before the zero filler.
RVIEWPORT = (10, 20, 640, 480)
NCURR = (10, 20)
POLY = ((5, 7), (11, 13), (23, 29))
FADE_RET = 0x13579BDF   # ApplyFadeAmount stub ret -> Brightness arg
BRI_RET = 0x2468ACE0    # Brightness stub ret -> virtual OutlinePoly arg


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    ch = blk_alloc(0x2000)         # g_pChitin target (warp chain)
    warp = blk_alloc(0x40)         # CWarp: pVidMode at +4
    vm = blk_alloc(0x10)           # active video mode (vptr slot 0)
    vt = blk_alloc(0x140)          # synthetic vtable, slot +0xB0
    pblk = blk_alloc(0x18)         # 3 CPoints
    rblk = blk_alloc(0x10)         # rClip
    cells = {k: blk_alloc(4) for k in ('pp', 'nv', 'color')}

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size,
                # list order == exe stack order: pPoly, nVertices,
                # &rClip, rgbColor
                [('ppoly', cells['pp'], 4, 'val'),
                 ('nvert', cells['nv'], 4, 'val'),
                 ('rclip', rblk, 0x10, 'ref'),
                 ('color', cells['color'], 4, 'val')])
    m.uc.mem_write(cells['pp'],
                   p('<I', 0 if inp.get('ppnull') else pblk))
    m.uc.mem_write(cells['nv'], p('<i', inp['nvert']))
    m.uc.mem_write(cells['color'], p('<I', 0x1E2F3C4D))
    l, t, r, b = RVIEWPORT
    cl, ct, cr, cb = inp.get('clip', (10, 20, 640, 480))
    m.uc.mem_write(rblk, p('<4I', cl, ct, cr, cb))

    # INF members per side's own offsets (ctx['off'])
    m.uc.mem_write(inf + off['rViewPort'], p('<4i', l, t, r, b))
    m.uc.mem_write(inf + off['nCurrentX'],
                   p('<2i', *inp.get('curr', NCURR)))
    m.uc.mem_write(inf + off['pVidMode'], p('<I', vm))

    # warp chain: g_pChitin -> [+engine] -> [+pVidMode] -> the SAME vm
    # block as this->pVidMode, so the exe's re-loaded chain and ours'
    # GetCurrentVideoMode calls land on one stub target
    if side == 'orig':
        warp_off, pvid_off = 0x3C4, 4
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        warp_off = layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0]
        pvid_off = layout.our_offsets(pdb, 'CWarp')['pVidMode'][0]
    m.uc.mem_write(ch + warp_off, p('<I', warp))
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', ch))
    m.uc.mem_write(warp + pvid_off, p('<I', vm))
    m.uc.mem_write(vm, p('<I', vt))

    # poly points content (deref'd by the virtual stub's arg_cstr)
    m.uc.mem_write(pblk, p('<6i', *POLY[0] + POLY[1] + POLY[2]))

    # colour transforms, COMPARED (order + this + colour arg); sentinel
    # rets chain FADE_RET -> BRI_RET into the virtual call's colour
    m.add_stub({'name': 'fade', 'kind': 'code',
                'addr': addrs['fade_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': FADE_RET},
                'arg_cstr': [True]})
    m.add_stub({'name': 'bri', 'kind': 'code',
                'addr': addrs['bri_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': BRI_RET},
                'arg_cstr': [True]})

    # virtual CVidMode::OutlinePoly(const CPoint*, short, const CRect&,
    # COLORREF, const CPoint&) through vtable slot +0xB0 -- same index
    # both sides (exe 0x5CEDAF; ours build 0x65d549).  arg_cstr aligns
    # to raw = [ECX] + 5 stack args (6 slots): deref the vm this, the
    # &rSurface min/max result and &ptOffset; nVertices and the colour
    # dword compare raw.
    m.add_stub({'name': 'OutlinePoly', 'addr': vt + 0xB0,
                'conv': 'thiscall', 'nargs': 5, 'pop': 20,
                'arg_cstr': [True, None, None, True, None, True],
                'kind': 'iat', 'default': {'ret': 1}})
    return m
