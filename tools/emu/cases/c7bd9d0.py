# Emu case: CVidMode::RenderBlackFade3d (exe 0x7BD9D0).
#
# Static, no args. Early-out unless [gch+0x91C] (exe) == ours
# cVideo(0x7EA)+m_bIs3dAccelerated(0x132); active mode via the
# [gch+0x3C4]->[engine+4] chain (exe inlines it with NULL guards, ours
# calls CChitin::GetCurrentVideoMode for real -- same chain plants).
#
# The GL command stream runs through static PFN pointer cells: exe
# glDisable 0x907610 / glEnable 0x907634 / glBlendFunc 0x907530 /
# glBegin 0x907524 / glColor4f 0x9075A8 / glVertex3f 0x907A14 /
# glEnd 0x90763C; ours the CVideo3d::gl* static PFN members (same
# names in the build map, P6G* = APIENTRY/stdcall, matching the exe
# call sites -- no esp cleanup after each `call dword ptr [cell]`,
# e.g. 0x7BDA53/0x7BDA7B/0x7BDAAB/0x7BDAD1/0x7BDB45/0x7BDB51...).
# Those cells are driven with kind:'iat' stubs (the stub plants its
# hook address into the cell), so the verdict pins the whole
# eleven-entry command stream: call order, GL enums, float args.
#
# ApplyBrightnessContrast (0x795E00 / map) and CheckResults3d
# (0x7BEA80 / map) are stubbed identically on both sides; ABC returns
# a fixed COLORREF so the channel math runs on identical data.
# NUM_FADE_FRAMES / SCREENWIDTH / SCREENHEIGHT are real data cells on
# both sides (exe 0x8BA322 / 0x8BA31C / 0x8BA31E, ours map symbols),
# same values planted. m_nFade byte at vm+0x49 both sides (exe reads
# it at 0x7BDA1B; ours layout confirms +0x49).

EXE = {
    'gch': 0x8CF6D8,      # g_pChitin global cell
    'abc': 0x795E00,      # CVidMode::ApplyBrightnessContrast
    'chk': 0x7BEA80,      # CVidMode::CheckResults3d
    'gldis': 0x907610, 'glena': 0x907634, 'glbf': 0x907530,
    'glbeg': 0x907524, 'glc4f': 0x9075A8, 'glv3f': 0x907A14,
    'glend': 0x90763C,
    'scrw': 0x8BA31C, 'scrh': 0x8BA31E, 'nff': 0x8BA322,
}

OURS = {
    'gch': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'abc': ('map', '?ApplyBrightnessContrast@CVidMode@@QAEII@Z'),
    'chk': ('map', '?CheckResults3d@CVidMode@@QAEHH@Z'),
    'gldis': ('map', '?glDisable@CVideo3d@@2P6GXI@ZA'),
    'glena': ('map', '?glEnable@CVideo3d@@2P6GXI@ZA'),
    'glbf': ('map', '?glBlendFunc@CVideo3d@@2P6GXII@ZA'),
    'glbeg': ('map', '?glBegin@CVideo3d@@2P6GXI@ZA'),
    'glc4f': ('map', '?glColor4f@CVideo3d@@2P6GXMMMM@ZA'),
    'glv3f': ('map', '?glVertex3f@CVideo3d@@2P6GXMMM@ZA'),
    'glend': ('map', '?glEnd@CVideo3d@@2P6GXXZA'),
    'scrw': ('map', '?SCREENWIDTH@CVideo@@2GA'),
    'scrh': ('map', '?SCREENHEIGHT@CVideo@@2GA'),
    'nff': ('map', '?NUM_FADE_FRAMES@CVidMode@@2EA'),
}

CASE = {
    'name': 'CVidMode::RenderBlackFade3d',
    'short': 'CVidMode::RenderBlackFade3d',
    'exe': 0x7BD9D0,
    'ours': ('map', '?RenderBlackFade3d@CVidMode@@SAXXZ'),
    'convention': 'cdecl',        # static member, no args, no this
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'void',
    'vptr_norm': False,
    'image': [],
}

SETS = {
    'fade0':  {'is3d': 1, 'fade': 0},    # alpha 1.0
    'fade10': {'is3d': 1, 'fade': 10},   # alpha 0.5
    'fade7':  {'is3d': 1, 'fade': 7},    # alpha 0.65 (non-exact float)
    'fade19': {'is3d': 1, 'fade': 19},   # alpha 0.05
    'no3d':   {'is3d': 0, 'fade': 10},   # early-out: no GL calls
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
        paeoff, warpvmoff = 0x3C4, 4
        is3doff = 0x91C                       # == cVideo(0x7EA)+0x132
        fadeoff = 0x49
    else:
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        import layout
        ch = layout.our_offsets(pdb, 'CChitin')
        wp = layout.our_offsets(pdb, 'CWarp')
        md = layout.our_offsets(pdb, 'CVidMode')
        cv = layout.our_offsets(pdb, 'CVideo')
        paeoff = ch['pActiveEngine'][0]       # == exe 0x3C4
        warpvmoff = wp['pVidMode'][0]         # == exe 4
        is3doff = ch['cVideo'][0] + cv['m_bIs3dAccelerated'][0]
        fadeoff = md['m_nFade'][0]            # == exe 0x49

    # --- blocks (SAME allocation order on both sides -> same tokens) -
    warp = blk_alloc(0x40)
    vm = blk_alloc(0x100)
    gch = blk_alloc(0x400)

    this = blk_alloc(4)   # Machine unconditionally snapshots a `this`
                          # block; the function is static so this 4-byte
                          # scratch cell is never read or written.
    m = Machine(side, pe, addrs[side], 'cdecl', this, 4, [])

    # --- structure plants (same VALUES per side's own offsets) -------
    m.uc.mem_write(a['gch'], struct.pack('<I', gch))
    m.uc.mem_write(gch + paeoff, struct.pack('<I', warp))
    m.uc.mem_write(gch + is3doff, struct.pack('<I', inp['is3d']))
    m.uc.mem_write(warp + warpvmoff, struct.pack('<I', vm))
    m.uc.mem_write(vm + fadeoff, struct.pack('<B', inp['fade']))
    m.uc.mem_write(a['scrw'], struct.pack('<H', 800))
    m.uc.mem_write(a['scrh'], struct.pack('<H', 600))
    m.uc.mem_write(a['nff'], struct.pack('<B', 20))

    # --- stubs --------------------------------------------------------
    def iat(name, key, nargs, pop):
        spec = {'name': name, 'kind': 'iat', 'addr': a[key],
                'conv': 'stdcall', 'nargs': nargs, 'pop': pop,
                'default': {'ret': 0}}
        m.add_stub(spec)

    iat('glDisable', 'gldis', 1, 4)
    iat('glEnable', 'glena', 1, 4)
    iat('glBlendFunc', 'glbf', 2, 8)
    iat('glBegin', 'glbeg', 1, 4)
    iat('glColor4f', 'glc4f', 4, 16)
    iat('glVertex3f', 'glv3f', 3, 12)
    iat('glEnd', 'glend', 0, 0)

    def stub(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    stub('CVidMode::ApplyBrightnessContrast', 'abc', 1, 4,
         default={'ret': 0x03020100})   # fixed COLORREF, both sides
    stub('CVidMode::CheckResults3d', 'chk', 1, 4,
         default={'ret': 0})            # rc==0: no GL queries

    return m
