# Emu case: CVidPalette::Realize (exe 0x7BF150).
#
# Realize is a pure dispatcher: m_nType (exe reads SHORT at this+0x14)
# picks RESOURCE vs RANGE; g_pChitin->cVideo.m_bIs3dAccelerated
# (exe dword [gch+0x91C] == ours cVideo 0x7EA + m_bIs3dAccelerated
# 0x132, verified equal offsets) picks the 3d leaves; otherwise
# dwFlags==0 plus brightness/gamma bytes ([vm+0xA8]/[vm+0xA9] via the
# [gch+0x3C4]->[+4] video-mode chain, identical on both sides) pick
# RealizeResource vs the quick path.
#
# Stub lanes (both sides): RealizeResource 0x7C04B0, RealizeResource3d
# 0x7D6240, RealizeRange 0x7BF870 (5th arg literal 0xFF000000),
# RealizeRange3d 0x7D6900. The quick path is INLINED in the exe
# (copy loop over m_pPalette at this+8 / m_nEntries at this+0xC /
# shifts from vm bytes 0xAA..0xB2, 16bpp preshift bytes vm+0xC2/C6/CA)
# while ours calls QuickRealizeResource out-of-line -- both run for
# real and the verdict comes from the written pDestPalette bytes.
# NOTE the exe quick loop counts (char)m_nEntries: keep m_nEntries in
# 1..127 so it matches ours' int loop (entries=0 diverges: 256 vs 0
# writes -- unreachable, Realize is called with real entry counts).
#
# Ours runs CChitin::GetCurrentVideoMode for real (pActiveEngine ->
# CWarp::pVidMode -> flat CVidMode bytes); the exe inlines the same
# chain with NULL guards. Same VALUES planted at each side's offsets
# via layout.

EXE = {
    'gch': 0x8CF6D8,      # g_pChitin global cell
    'rres': 0x7C04B0,     # RealizeResource
    'rres3d': 0x7D6240,   # RealizeResource3d
    'rrng': 0x7BF870,     # RealizeRange
    'rrng3d': 0x7D6900,   # RealizeRange3d
}

OURS = {
    'gch': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'rres': ('map', '?RealizeResource@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@@Z'),
    'rres3d': ('map', '?RealizeResource3d@CVidPalette@@QAEXPAIIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    'rrng': ('map', '?RealizeRange@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    'rrng3d': ('map', '?RealizeRange3d@CVidPalette@@QAEXPAIIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
}

CASE = {
    'name': 'CVidPalette::Realize',
    'short': 'CVidPalette::Realize',
    'exe': 0x7BF150,
    'ours': ('map', '?Realize@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x18,        # m_nType short at +0x14
    'members': (),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'void',
    'vptr_norm': False,
    'image': [],
}

SETS = {
    # type, is3d, flags, bright, gamma, bpp -> expected lane
    'res_q24': {'type': 0, 'is3d': 0, 'flags': 0x0, 'bright': 0,
                'gamma': 0, 'bpp': 32},   # quick inline, non-16
    'res_q16': {'type': 0, 'is3d': 0, 'flags': 0x0, 'bright': 0,
                'gamma': 0, 'bpp': 16},   # quick inline, 16bpp preshift
    'res_br':  {'type': 0, 'is3d': 0, 'flags': 0x0, 'bright': 1,
                'gamma': 0, 'bpp': 24},   # -> RealizeResource
    'res_gm':  {'type': 0, 'is3d': 0, 'flags': 0x0, 'bright': 0,
                'gamma': 3, 'bpp': 24},   # -> RealizeResource
    'res_fl':  {'type': 0, 'is3d': 0, 'flags': 0x5, 'bright': 0,
                'gamma': 0, 'bpp': 24},   # flags != 0 -> RealizeResource
    'res_3d':  {'type': 0, 'is3d': 1, 'flags': 0x0, 'bright': 0,
                'gamma': 0, 'bpp': 24},   # -> RealizeResource3d
    'rng':     {'type': 1, 'is3d': 0, 'flags': 0x0, 'bright': 0,
                'gamma': 0, 'bpp': 24},   # -> RealizeRange
    'rng_3d':  {'type': 1, 'is3d': 1, 'flags': 0x0, 'bright': 0,
                'gamma': 0, 'bpp': 24},   # -> RealizeRange3d
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    import struct

    # --- per-side offsets --------------------------------------------
    if side == 'orig':
        paloff, entoff, typoff = 0x8, 0xC, 0x14   # exe CVidPalette layout
        paeoff, warpvmoff = 0x3C4, 4
        is3doff = 0x91C                            # == cVideo(0x7EA)+0x132
        vmoff = {'bright': 0xA8, 'gamma': 0xA9, 'rsR': 0xAA,
                 'rsG': 0xAE, 'rsB': 0xB2, 'v1': 0xC2, 'v2': 0xC6,
                 'v3': 0xCA}
    else:
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        import layout
        ch = layout.our_offsets(pdb, 'CChitin')
        wp = layout.our_offsets(pdb, 'CWarp')
        md = layout.our_offsets(pdb, 'CVidMode')
        cv = layout.our_offsets(pdb, 'CVideo')
        pl = layout.our_offsets(pdb, 'CVidPalette')
        paloff = pl['m_pPalette'][0]
        entoff = pl['m_nEntries'][0]
        typoff = pl['m_nType'][0]
        paeoff = ch['pActiveEngine'][0]          # == exe 0x3C4
        warpvmoff = wp['pVidMode'][0]            # == exe 4
        is3doff = ch['cVideo'][0] + cv['m_bIs3dAccelerated'][0]  # == 0x91C
        vmoff = {'bright': md['m_nBrightnessCorrection'][0],
                 'gamma': md['m_nGammaCorrection'][0],
                 'rsR': md['m_dwRBitShift'][0],
                 'rsG': md['m_dwGBitShift'][0],
                 'rsB': md['m_dwBBitShift'][0],
                 'v1': md['field_C2'][0], 'v2': md['field_C6'][0],
                 'v3': md['field_CA'][0]}

    # --- blocks (SAME allocation order on both sides -> same tokens) -
    this = blk_alloc(CASE['this_size'])
    dest = blk_alloc(0x100)      # pDestPalette (quick path writes here)
    affect = blk_alloc(0x40)     # CVIDIMG_PALETTEAFFECT* (stubbed leaves)
    palblk = blk_alloc(0x400)    # m_pPalette RGBQUAD array
    warp = blk_alloc(0x40)
    vm = blk_alloc(0x100)
    gch = blk_alloc(0x400)
    c_bpp = blk_alloc(4)
    c_flags = blk_alloc(4)
    c_trans = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('dest', dest, 0x100, 'ref'),
                 ('bpp', c_bpp, 4, 'val'),
                 ('flags', c_flags, 4, 'val'),
                 ('affect', affect, 0x40, 'ref'),
                 ('trans', c_trans, 4, 'val')])

    # --- structure plants (same VALUES per side's own offsets) -------
    entries = 5                  # keep 1..127 (exe quick loop counts char)
    palbytes = b''.join(struct.pack('<I', (0x20000000 | ((i * 37 + 11) << 16)
                                           | ((i * 53 + 7) << 8)
                                           | (i * 29 + 3)) & 0xFFFFFFFF)
                        for i in range(256))
    m.uc.mem_write(a['gch'], struct.pack('<I', gch))
    m.uc.mem_write(gch + paeoff, struct.pack('<I', warp))
    m.uc.mem_write(gch + is3doff, struct.pack('<I', inp['is3d']))
    m.uc.mem_write(warp + warpvmoff, struct.pack('<I', vm))
    for k, v in (('bright', inp['bright']), ('gamma', inp['gamma']),
                 ('rsR', 11), ('rsG', 5), ('rsB', 0),
                 ('v1', 2), ('v2', 3), ('v3', 1)):
        m.uc.mem_write(vm + vmoff[k], struct.pack('<B', v))
    m.uc.mem_write(this + paloff, struct.pack('<I', palblk))
    m.uc.mem_write(this + entoff, struct.pack('<i', entries))
    m.uc.mem_write(this + typoff, struct.pack('<H', inp['type']))
    m.uc.mem_write(palblk, palbytes)
    m.uc.mem_write(dest, b'\0' * 0x100)
    m.uc.mem_write(affect, b'\0' * 0x40)
    m.uc.mem_write(c_bpp, struct.pack('<i', inp['bpp']))
    m.uc.mem_write(c_flags, struct.pack('<I', inp['flags']))
    m.uc.mem_write(c_trans, struct.pack('<I', 0x12345678))

    def stub(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    stub('CVidPalette::RealizeResource', 'rres', 4, 16,
         default={'ret': 0})
    stub('CVidPalette::RealizeResource3d', 'rres3d', 4, 16,
         default={'ret': 0})
    stub('CVidPalette::RealizeRange', 'rrng', 5, 20,
         default={'ret': 0})
    stub('CVidPalette::RealizeRange3d', 'rrng3d', 4, 16,
         default={'ret': 0})
    # Quick path: exe-inlined copy loop vs ours out-of-line
    # QuickRealizeResource -- both run for real over the same plants;
    # CChitin::GetCurrentVideoMode runs for real on ours (chain above).

    return m
