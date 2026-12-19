"""0x5CDDC0 CInfinity::DrawHighlightRect -- differential emu case.

exe: thiscall, ret 0xC; (&rSquare const CRect, rgbColor COLORREF,
width BYTE -- width is DEAD, the exe never reads the [esp+C] home).
Listing /tmp/task113/5CDDC0.asm; ours src/CInfinity.cpp `// 0x5CDDC0`
( DrawHighlightRect ).  Shape:

  copy:     16-byte copy of *arg1 to a local, then CRect::NormalizeRect
            0x802641 in place on the local (0x5CDDEB).  Ours runs the
            inline compat NormalizeRect -- real code both sides, no
            stub; the call-stream compare only counts stub hits.
  rActual:  left = rNormal.left + vp.left - nCurrentX ([esi+0x90] /
            [esi+0x48] 0x5CDDF0/0x5CDDF6), top likewise with
            nCurrentY; width = max(rNormal.Width(), 1) via
            `cmp edx,1; jge; mov edx,1` 0x5CDE16-0x5CDE25, right =
            left + width; height = max(rNormal.Height(), 1)
            0x5CDE32-0x5CDE3B, bottom = top + height.
  chain:    colour transforms through g_pChitin [0x8CF6D8] -> [+0x3C4]
            warp (0x5CDE55, null-checked) -> [+4] pVidMode,
            ApplyFadeAmount 0x795FB0 -- then a RE-LOAD of the chain and
            ApplyBrightnessContrast 0x795E00 0x5CDE68-0x5CDE80 (the
            exe walks the chain twice independently; ours calls the
            null-guarded CChitin::GetCurrentVideoMode twice,
            src/CChitin.cpp `GetCurrentVideoMode`).  Sentinel rets
            FADE_RET -> BRI_RET flow into the virtual call's colour.
  rClip:    (vp.left, vp.top, vp.right-1, vp.bottom-1) -- the two
            `dec`s 0x5CDE9A / 0x5CDEA7.
  tail:     pVidMode = [this+0x1C] 0x5CDEA4, virtual DrawRect through
            vtable slot +0xA8 0x5CDEB5 `call [edx+0xa8]`, 4 stack args
            (&rActual, 0, &rClip, colour); eax passes through as the
            return -- ours returns `pVidMode->DrawRect(rActual, 0,
            rClip, rgbColor)` (BOOL, same slot CVidMode.h 0x00A8).

Fixture: members rViewPort/nCurrentX/nCurrentY/pVidMode via ctx['off']
per side; warp->pVidMode == this->pVidMode == one vm block whose vptr
is the synthetic vtable (c5cecd0 OutlinePoly chassis).  Stubs: fade/bri
COMPARED `code` stubs, sentinel rets chained; the DrawRect virtual is
an `iat` stub at vt+0xA8 with arg_cstr aligned to raw = [ECX]+4 args
(5 slots): deref the vm this, &rActual and &rClip (min/max + -1
RESULTS, stack locals on both sides so they are content-compared;
write-stream compare covers all four dwords anyway); nSurface (0) and
the colour dword compare raw.  No-chain set: fade/bri stay RAW (NULL
this must not deref), the virtual tail is unaffected (member pVidMode
still planted).

Returns: 'u32' pins the full-eax passthrough of the DrawRect sentinel
DRAW_RET (BOOL is 32-bit both sides; nothing truncates).
"""

CASE = {
    'name': 'CInfinity::DrawHighlightRect',
    'short': 'highlight rect offset/clamp math + vidmode dispatch',
    'exe': 0x5CDDC0,
    'ours': 'CInfinity::DrawHighlightRect',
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
    'returns': 'u32',
}

SETS = {
    # default: rSquare == viewport, curr (10,20) -> zero offset;
    # rActual == viewport, rClip right/bottom -1 (639/479)
    's1-default': dict(square=(10, 20, 640, 480)),
    # reversed corners: NormalizeRect swaps -> (20,10,600,400)
    's2-unnormalized': dict(square=(600, 400, 20, 10)),
    # Width 0 after normalize -> max(,1) -> right = left + 1
    's3-degenerate-width': dict(square=(50, 30, 50, 90)),
    # Height 0 after normalize -> max(,1) -> bottom = top + 1
    's4-degenerate-height': dict(square=(50, 30, 110, 30)),
    # scrolled +7/+9: rActual shifts by -vp-relative scroll
    's5-scrolled': dict(square=(10, 20, 640, 480), curr=(17, 29)),
    # far negative square: NO clamping of rActual (pins its absence).
    # bottom's high byte is 0x00 so the DrawRect stub's cstr compare of
    # &rActual terminates on the rect's OWN last byte -- the first
    # 15 bytes (all four dwords' significant bytes) are inside the
    # rect on both sides, and the comparator never reads past it into
    # frame-local junk (s6 originally failed there: the all-0xFF rect
    # has no interior NUL, so the token crossed into stack bytes that
    # differ per frame layout -- fixture artifact, not a code diff).
    's6-offscreen': dict(square=(-5000, -4000, -4800, 0x00F0C455)),  # lint: ok rect bottom value (interior NUL byte), not an address
    # chain unplanted: fade AND bri each walk to NULL (exe reloads the
    # chain twice, ours calls GetCurrentVideoMode twice) -> both call
    # the transforms with this=0; virtual tail still fires
    's7-no-chain': dict(square=(10, 20, 640, 480), nochain=True),
}

# fixture geometry: rViewPort (10,20,640,480); nCurrentX/Y default
# (10,20).  Colour and width homes planted nonzero (width is dead in
# the exe AND ours -- identical behaviour pins the dead param).
RVIEWPORT = (10, 20, 640, 480)
NCURR = (10, 20)
FADE_RET = 0x13579BDF   # ApplyFadeAmount stub ret -> Brightness arg
BRI_RET = 0x2468ACE0    # Brightness stub ret -> DrawRect colour arg
DRAW_RET = 0x1234FEDC   # DrawRect stub ret -> function return (eax)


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
    vt = blk_alloc(0x140)          # synthetic vtable, slot +0xA8
    rblk = blk_alloc(0x10)         # rSquare arg (normalized in place -> local copy)
    cells = {k: blk_alloc(4) for k in ('color', 'width')}

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size,
                # list order == exe stack order: &rSquare, rgbColor, width
                [('rsquare', rblk, 0x10, 'ref'),
                 ('color', cells['color'], 4, 'val'),
                 ('width', cells['width'], 4, 'val')])
    m.uc.mem_write(cells['color'], p('<I', 0x1E2F3C4D))
    m.uc.mem_write(cells['width'], p('<I', 0x33))
    sq = inp['square']
    m.uc.mem_write(rblk, p('<4i', *sq))

    # INF members per side's own offsets (ctx['off'])
    l, t, r, b = RVIEWPORT
    m.uc.mem_write(inf + off['rViewPort'], p('<4i', l, t, r, b))
    m.uc.mem_write(inf + off['nCurrentX'],
                   p('<2i', *inp.get('curr', NCURR)))
    m.uc.mem_write(inf + off['pVidMode'], p('<I', vm))

    # warp chain: g_pChitin -> [+engine] -> [+pVidMode] -> the SAME vm
    # block as this->pVidMode (exe re-loads the chain for bri; ours
    # calls GetCurrentVideoMode twice -- both land on one stub target)
    if side == 'orig':
        warp_off, pvid_off = 0x3C4, 4
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        warp_off = layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0]
        pvid_off = layout.our_offsets(pdb, 'CWarp')['pVidMode'][0]
    if not inp.get('nochain'):
        m.uc.mem_write(ch + warp_off, p('<I', warp))
        m.uc.mem_write(warp + pvid_off, p('<I', vm))
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', ch))
    m.uc.mem_write(vm, p('<I', vt))

    # colour transforms, COMPARED.  RAW compare (no arg_cstr): the
    # no-chain set passes this=0 and a deref would fault (c5ce960
    # precedent).  Sentinel rets chain into the virtual colour arg.
    m.add_stub({'name': 'fade', 'kind': 'code',
                'addr': addrs['fade_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': FADE_RET}})
    m.add_stub({'name': 'bri', 'kind': 'code',
                'addr': addrs['bri_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': BRI_RET}})

    # virtual CVidMode::DrawRect(const CRect&, UINT, const CRect&,
    # COLORREF) through vtable slot +0xA8 -- same index both sides
    # (exe 0x5CDEB5; ours CVidMode.h 0x00A8).  arg_cstr aligns to
    # raw = [ECX] + 4 stack args (5 slots): deref the vm this, &rActual
    # and &rClip; nSurface (0) and the colour dword compare raw.
    m.add_stub({'name': 'DrawRect', 'addr': vt + 0xA8,
                'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_cstr': [True, True, None, True, None],
                'kind': 'iat', 'default': {'ret': DRAW_RET}})
    return m
