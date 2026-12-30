"""0x7BF150 CVidPalette::Realize(DWORD *pDestPalette, INT nBpp, DWORD dwFlags, CVIDIMG_PALETTEAFFECT *pAffectArgs, DWORD nTransVal).

Realize is a pure dispatcher: m_nType (exe reads SHORT at this+0x14)
picks RESOURCE vs RANGE; g_pChitin->cVideo.m_bIs3dAccelerated
(exe dword [gch+0x91C] == ours cVideo 0x7EA + m_bIs3dAccelerated
0x132, verified equal offsets) picks the 3d leaves; otherwise
dwFlags==0 plus brightness/gamma bytes ([vm+0xA8]/[vm+0xA9] via the
[gch+0x3C4]->[+4] video-mode chain, identical on both sides) pick
RealizeResource vs the quick path.

Stub lanes (both sides): RealizeResource 0x7C04B0, RealizeResource3d
0x7D6240, RealizeRange 0x7BF870 (5th arg literal 0xFF000000),
RealizeRange3d 0x7D6900. The quick path is INLINED in the exe
(copy loop over m_pPalette at this+8 / m_nEntries at this+0xC /
shifts from vm bytes 0xAA..0xB2, 16bpp preshift bytes vm+0xC2/C6/CA)
while ours calls QuickRealizeResource out-of-line -- both run for
real and the verdict comes from the written pDestPalette bytes.

Second read (2026-12-30), listing 0x7BF150-0x7BF387 against ours and
the source: same. The quick loop counts an UNSIGNED byte
(mov al,[esi+0xc] 0x7BF2BB, dec al, sub ch,1 / jae 0x7BF316 and
0x7BF35D): sets with 5, 128 and 256 entries (256 wraps to 0 and runs
256 rounds) in both the dword loop and the 16bpp loop, which builds
each term in a 16-bit register and stores a WORD per 4-byte slot.
m_nEntries == 0 is not a set: the exe would copy 256 entries of an
empty palette (a read past the array), ours copies none.
Two assert sets: 'typ_other' and 'typ_ffff' take the default arm
(UtilAssert, expression "FALSE", line 0x277 there and 0x2BA in ours);
'res_q24_nopal' takes the quick path without a palette (UtilAssert
"m_pPalette != NULL", line 0x739). UtilAssert is stubbed as noreturn
(ours has int3 behind the call 0x8837B6, the real one shuts the game
down); line and file are each build's own (masked).
Sets: 17, all EQUAL (the first version had 8).  Original side: 31 of
36 blocks (were 29).  Not reached: what follows the calls when
UtilAssert returns (0x7BF17F, 0x7BF2B8) and the three NULL-engine
guards 0x7BF228/0x7BF241/0x7BF25A (the next instruction reads
[0+0xA8]: a fault in the exe).

Ours runs CChitin::GetCurrentVideoMode for real (pActiveEngine ->
CWarp::pVidMode -> flat CVidMode bytes); the exe inlines the same
chain with NULL guards. Same VALUES planted at each side's offsets
via layout.
Not tested: the bodies of RealizeResource, RealizeResource3d,
RealizeRange, RealizeRange3d and UtilAssert (own cases).
"""

EXE = {
    'gch': 0x8CF6D8,      # g_pChitin global cell
    'rres': 0x7C04B0,     # RealizeResource
    'rres3d': 0x7D6240,   # RealizeResource3d
    'rrng': 0x7BF870,     # RealizeRange
    'rrng3d': 0x7D6900,   # RealizeRange3d
    'assert': 0x780C00,   # UtilAssert
}

OURS = {
    'gch': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'rres': ('map', '?RealizeResource@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@@Z'),
    'rres3d': ('map', '?RealizeResource3d@CVidPalette@@QAEXPAIIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    'rrng': ('map', '?RealizeRange@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    'rrng3d': ('map', '?RealizeRange3d@CVidPalette@@QAEXPAIIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    'assert': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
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
    # the quick loop past 127 rounds: unsigned byte count, 256 wraps
    'res_q24_e256': {'type': 0, 'is3d': 0, 'flags': 0x0, 'bright': 0,
                     'gamma': 0, 'bpp': 24, 'entries': 256},
    'res_q16_e256': {'type': 0, 'is3d': 0, 'flags': 0x0, 'bright': 0,
                     'gamma': 0, 'bpp': 16, 'entries': 256},
    'res_q24_e128': {'type': 0, 'is3d': 0, 'flags': 0x0, 'bright': 0,
                     'gamma': 0, 'bpp': 24, 'entries': 128},
    'res_q16_e128': {'type': 0, 'is3d': 0, 'flags': 0x0, 'bright': 0,
                     'gamma': 0, 'bpp': 16, 'entries': 128},
    # other shifts: no preshift, green spills past bit 15 in the 16bpp
    # loop (WORD truncation), 8bpp takes the dword loop
    'res_q16_sh': {'type': 0, 'is3d': 0, 'flags': 0x0, 'bright': 0,
                   'gamma': 0, 'bpp': 16, 'entries': 70,
                   'rsR': 8, 'rsG': 10, 'rsB': 0, 'v1': 0, 'v2': 0,
                   'v3': 0},
    'res_q8':    {'type': 0, 'is3d': 0, 'flags': 0x0, 'bright': 0,
                  'gamma': 0, 'bpp': 8, 'entries': 9,
                  'rsR': 19, 'rsG': 2, 'rsB': 8, 'v1': 7, 'v2': 1,
                  'v3': 6},
    # default arm and the palette assert
    'typ_other': {'type': 2, 'is3d': 0, 'flags': 0x0, 'bright': 0,
                  'gamma': 0, 'bpp': 24},
    'typ_ffff':  {'type': 0xFFFF, 'is3d': 1, 'flags': 0x0, 'bright': 0,
                  'gamma': 0, 'bpp': 24},
    'res_q24_nopal': {'type': 0, 'is3d': 0, 'flags': 0x0, 'bright': 0,
                      'gamma': 0, 'bpp': 24, 'nopal': 1},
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
    entries = inp.get('entries', 5)
    destlen = max(0x100, entries * 4)
    this = blk_alloc(CASE['this_size'])
    dest = blk_alloc(destlen)   # pDestPalette (quick path writes here)
    affect = blk_alloc(0x40)     # CVIDIMG_PALETTEAFFECT* (stubbed leaves)
    palblk = blk_alloc(0x400)    # m_pPalette RGBQUAD array
    warp = blk_alloc(0x40)
    vm = blk_alloc(0x100)
    gch = blk_alloc(0x400)
    c_bpp = blk_alloc(4)
    c_flags = blk_alloc(4)
    c_trans = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('dest', dest, destlen, 'ref'),
                 ('bpp', c_bpp, 4, 'val'),
                 ('flags', c_flags, 4, 'val'),
                 ('affect', affect, 0x40, 'ref'),
                 ('trans', c_trans, 4, 'val')])

    # --- structure plants (same VALUES per side's own offsets) -------
    palbytes = b''.join(struct.pack('<I', (0x20000000 | ((i * 37 + 11) << 16)
                                           | ((i * 53 + 7) << 8)
                                           | (i * 29 + 3)) & 0xFFFFFFFF)
                        for i in range(256))
    m.uc.mem_write(a['gch'], struct.pack('<I', gch))
    m.uc.mem_write(gch + paeoff, struct.pack('<I', warp))
    m.uc.mem_write(gch + is3doff, struct.pack('<I', inp['is3d']))
    m.uc.mem_write(warp + warpvmoff, struct.pack('<I', vm))
    shifts = {'rsR': 11, 'rsG': 5, 'rsB': 0, 'v1': 2, 'v2': 3, 'v3': 1}
    shifts.update({k: inp[k] for k in shifts if k in inp})
    for k, v in (('bright', inp['bright']), ('gamma', inp['gamma']),
                 ('rsR', shifts['rsR']), ('rsG', shifts['rsG']),
                 ('rsB', shifts['rsB']), ('v1', shifts['v1']),
                 ('v2', shifts['v2']), ('v3', shifts['v3'])):
        m.uc.mem_write(vm + vmoff[k], struct.pack('<B', v))
    m.uc.mem_write(this + paloff,
                   struct.pack('<I', 0 if inp.get('nopal') else palblk))
    m.uc.mem_write(this + entoff, struct.pack('<i', entries))
    m.uc.mem_write(this + typoff, struct.pack('<H', inp['type']))
    m.uc.mem_write(palblk, palbytes)
    m.uc.mem_write(dest, b'\0' * destlen)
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
    # UtilAssert(line, file, expression, text): line and file are each
    # build's own (masked), the expression is compared as text.
    m.add_stub({'name': 'UtilAssert', 'kind': 'code',
                'addr': a['assert'], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16,
                'noreturn': True,
                'arg_masks': [0, 0, 0xFFFFFFFF, 0xFFFFFFFF],
                'arg_cstr': [False, False, True, False]})
    # Quick path: exe-inlined copy loop vs ours out-of-line
    # QuickRealizeResource -- both run for real over the same plants;
    # CChitin::GetCurrentVideoMode runs for real on ours (chain above).

    return m
