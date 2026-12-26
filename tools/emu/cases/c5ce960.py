"""0x5CE960 CInfinity::GetGlobalLighting -- differential emu case.

exe: thiscall, no stack args, plain `ret`; returns COLORREF in eax.
Listing /tmp/task113/5CE960.asm; ours src/CInfinity.cpp:2071
`// 0x5CE960`-less neighbour of GetPointsOctant0.  Shape:

  loads:    [this+0x1AA] m_rgbLightningGlobalLighting (0x5CE963),
            [this+0x1AE] m_rgbOverCastGlobalLighting (0x5CE96A),
            [this+0x1B6] m_rgbTimeOfDayGlobalLighting (0x5CE970).
  min:      byte-wise min of time-of-day and overcast per channel --
            R cmp cl,bl @0x5CE976, G after shr 8 @0x5CE990, B after
            shr 0x10 @0x5CE9AA (unsigned `jb` byte picks); rebuilt as
            min | min<<8 | min<<16 @0x5CE9B0-0x5CE9C8.
  sum:      per channel min + lightning, clamped at 0xFF -- R
            0x5CE9D2/0x5CE9D4, G 0x5CE9F5/0x5CE9F8, B 0x5CEA18/0x5CEA1A
            (signed `jl` is equivalent: two byte sums cannot reach
            0x80000000).  Result assembled @0x5CEA26-0x5CEA41 (dh =
            blue, dl = green, shl 8, or red).
  chain:    g_pChitin [0x8CF6D8] @0x5CEA2A -> [+0x3C4] warp engine
            @0x5CEA2F -> null test @0x5CEA43 -> [+4] pVidMode
            @0x5CEA49 -> CVidMode::ApplyFadeAmount(COLORREF) 0x795FB0
            (this = pVidMode); NULL warp arm 0x5CEA58 calls the SAME
            callee with ecx = 0.  eax (the stub ret) is the return.

Ours (src/CInfinity.cpp:2071) does RGB(min()) twice then
g_pChitin->GetCurrentVideoMode()->ApplyFadeAmount(rgb);
CChitin::GetCurrentVideoMode (src/CChitin.cpp:2437) null-guards
pActiveEngine exactly like the exe's test/je, so both arms are
drivable.  ours' call site is a direct call to the QAEII overload,
stubbed at its mapped address.

Stubs: one compared `code` stub for ApplyFadeAmount at the real
addresses both sides, sentinel ret FADE_RET (becomes the return
value).  RAW arg compare (no arg_cstr) -- the no-chain set passes
this = 0, where a deref would fault; vm/0 normalize via _norm.
Members resolved per side through ctx['off'] (exe literals from
ours' pinned header comments 0x1AA/0x1AE/0x1B6; ours live from the
PDB).  Leaf otherwise: no memory writes inside the function, the
compare is the call record + return + final state.
"""

CASE = {
    'name': 'CInfinity::GetGlobalLighting',
    'short': 'byte-wise min/sum global light + fade',
    'exe': 0x5CE960,
    'ours': 'CInfinity::GetGlobalLighting',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('m_rgbLightningGlobalLighting',
                'm_rgbOverCastGlobalLighting',
                'm_rgbTimeOfDayGlobalLighting'),
    'field_mapped': True,
    'extra': {
        'fade_orig': 0x795FB0,      # CVidMode::ApplyFadeAmount(COLORREF)
        'gchitin_orig': 0x8CF6D8,   # g_pChitin (warp chain)
        'fade_ours': ('map', '?ApplyFadeAmount@CVidMode@@QAEII@Z'),
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u32',
}

# COLORREF = 0x00BBGGRR; sets give (light, over, tod) as exe literals.
FADE_RET = 0x13579BDF          # ApplyFadeAmount stub ret == the return

SETS = {
    # min mixes channels from both sources, lightning adds a little
    's1-mixed': dict(light=0x070605, over=0x201040, tod=0x705030),
    # overcast lower on every channel, 0x80+ bytes (unsigned byte mins),
    # zero lightning -> passthrough
    's2-over-lower': dict(light=0, over=0x904020, tod=0xFF80C0),  # lint: ok RGB color value, not an address
    # every channel clamps at 0xFF after the lightning sum
    's3-clamp-all': dict(light=0x302010, over=0xF0E0D0, tod=0),  # lint: ok RGB color value, not an address
    # exactly one channel (blue) clamps, the others pass
    's4-clamp-one': dict(light=0x200201, over=0xF02010, tod=0),  # lint: ok RGB color value, not an address
    # all three members zero -> 0 through the fade
    's5-zeros': dict(light=0, over=0, tod=0),
    # white + white lightning -> saturated white
    's6-max': dict(light=0xFFFFFF, over=0xFFFFFF, tod=0xFFFFFF),
    # warp engine NULL: both sides call ApplyFadeAmount with this = 0
    's7-no-chain': dict(light=0x070605, over=0x201040, tod=0x705030,
                        nochain=True),
}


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
    vm = blk_alloc(0x10)           # active video mode (never deref'd)

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size, [])

    m.uc.mem_write(inf + off['m_rgbLightningGlobalLighting'],
                   p('<I', inp['light']))
    m.uc.mem_write(inf + off['m_rgbOverCastGlobalLighting'],
                   p('<I', inp['over']))
    m.uc.mem_write(inf + off['m_rgbTimeOfDayGlobalLighting'],
                   p('<I', inp['tod']))

    # warp chain: g_pChitin -> [+engine] -> [+pVidMode] -> vm; the
    # no-chain set leaves pActiveEngine NULL (exe test/je arm, ours'
    # null-guarded GetCurrentVideoMode)
    if side == 'orig':
        warp_off, pvid_off = 0x3C4, 4
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        warp_off = layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0]
        pvid_off = layout.our_offsets(pdb, 'CWarp')['pVidMode'][0]
    if not inp.get('nochain'):
        m.uc.mem_write(ch + warp_off, p('<I', warp))
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', ch))
    m.uc.mem_write(warp + pvid_off, p('<I', vm))

    # colour transform, COMPARED; sentinel ret becomes the return value
    m.add_stub({'name': 'fade', 'kind': 'code',
                'addr': addrs['fade_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': FADE_RET}})
    return m
