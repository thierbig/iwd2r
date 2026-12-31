"""0x578480 CProjectileSingleTarget::Render

Every callee is stubbed on both sides and its arguments are recorded by
content: the receiver (visibility map +0x860, search map +0x76C and infinity
+0x4CC of the area, each at its own offset per side), the FX rectangle, the
position, the reference point, the clip bounds and the flags.

Decode notes: +0x1D8 and +0x1DA are compared as signed WORDs (`jle` 0x57859B,
0x578671; `jge` 0x5786A7); past west and before east with +0x1D4 set the
reference y turns into height - y and the top drops by m_posZ as well
(0x5786B3); the up/down arm toggles MIRROR_FX (the same constant as past
north, 0x57879B); only FXPrep gets FXPREP_COPYFROMBACK; the palette arm
(+0x29C) asks for the colour count before the table.

Second read (listing 0x578480-0x57895F against
src/CProjectileSingleTarget.cpp:246-383: same, call for call).  The first 29
sets could not see four things: m_dwFlags was pinned to 0x40, so flags of any
other width never reached the six calls that take them; m_nTransValue was
pinned to 0x60 (the palette render loads a DWORD, [esi+0x2A6] at 0x578885 and
0x5788AE); rBounds was never cut by rView (every set that went on had it
inside rView, so which rect reaches FXRenderClippingPolys -- the unclipped
rBounds, `lea eax,[esp+0x38]` after two pushes at 0x5788E6, not the
intersection that IntersectRect wrote into rView -- was invisible); and the
byte gates only ever held 0 or 1 (`cmp BYTE,1` 0x578719, 0x578763, 0x578792;
nonzero tests for +0x29C and +0x1D4).  Seven sets decide them: flags-high
(0x5A5A0040 through lock, render, polys, unlock and blt; 0x5A5A00C0 into
FXPrep), flags-high-toggle (0x80000040, past north and up/down: 0x80000054
everywhere, 0x800000D4 into FXPrep), trans-high (0x1F60), trans-negative
(-100: 0xFFFFFF9C), partly-clipped (rView (370, 280, 1010, 760) cuts rBounds
(363, 223, 443, 283); polys gets the unclipped rBounds on both sides),
partly-clipped-toggle, twos (+0x29C, +0x2A0, +0x2A1 and +0x1D4 all 2: palette
and shadow arms taken, no mirror toggle).  36 sets EQUAL, 63/65 blocks (the
two missed are the entry block 0x578493 and the assert path 0x5784A8).

One callee is paired under a single label: the exe's release is 0x77F190
(CResBitmap::DecrementDemands, src/CResBitmap.cpp:277); ours spells the call
GetRes()->Release(), the shadowing CResBitmap::Release (src/CResBitmap.cpp:261)
-- the same cDimm.Release and demands reset, under the lock the exe does not
take (DEVIATION there).  The name is not compared.

Not driven: a NULL video mode (assert 0x5784A3; ours does not return from it).
Not observed: the NO_TINT value (SetTintColor is only called in the tinted
arm).  Not tested: the bodies of the stubbed callees.
"""
import struct

EXE = {'area': {'infinity': 0x4CC, 'search': 0x76C, 'visibility': 0x860},
       'nCurrentX': 0x90, 'rViewPort': 0x48, 'width': 6, 'bitmap': 0x286}

CASE = {
    'name': 'CProjectileSingleTarget::Render',
    'short': 'CProjectileSingleTarget::Render',
    'exe': 0x578480,
    'ours': ('map', '?Render@CProjectileSingleTarget@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileSingleTarget',
    'this_size': 0x2AE,
    'members': ('m_pos', 'm_posZ', 'm_pArea', 'm_listType', 'm_terrainTable',
                'm_bHasHeight', 'field_1C2', 'field_1D4', 'field_1D8',
                'field_1DA', 'field_1DE', 'field_1E2', 'field_29C', 'field_2A0',
                'field_2A1', 'm_visualEffect', 'm_animation', 'm_shadow'),
    'field_mapped': True,
    'extra': {
        'itv_orig': 0x553C00,
        'itv_ours': ('map', '?IsTileVisible@CVisibilityMap@@QAEEH@Z'),
        'gmc_orig': 0x547D30,
        'gmc_ours': ('map', '?GetMobileCost@CSearchBitmap@@QAEEABVCPoint@@PBEEH@Z'),
        'ssd_orig': 0x579860,
        'ssd_ours': ('map', '?SetSequenceDirection@CProjectileSingleTarget@@QAEXPAVCVidCell@@@Z'),
        'calcfx_orig': 0x578970,
        'calcfx_ours': ('map', '?CalculateFxRect@CProjectileSingleTarget@@QAEXAAVCRect@@AAVCPoint@@PAVCVidCell@@@Z'),
        'gho_orig': 0x470D80,
        'gho_ours': ('map', '?GetHeightOffset@CGameArea@@QAEHABVCPoint@@E@Z'),
        'gtc_orig': 0x470F10,
        'gtc_ours': ('map', '?GetTintColor@CGameArea@@QAEIABVCPoint@@E@Z'),
        'settint_orig': 0x7ACD60,
        'settint_ours': ('map', '?SetTintColor@CVidImage@@QAEXI@Z'),
        'fxprep_orig': 0x5CE130,
        'fxprep_ours': ('map', '?FXPrep@CInfinity@@QAEHAAVCRect@@IHABVCPoint@@1@Z'),
        'fxlock_orig': 0x5CE1F0,
        'fxlock_ours': ('map', '?FXLock@CInfinity@@QAEHAAVCRect@@I@Z'),
        'fxrender_orig': 0x5CE280,
        'fxrender_ours': ('map', '?FXRender@CInfinity@@QAEHPAVCVidCell@@HHIH@Z'),
        'demand_orig': 0x77EC60,
        'demand_ours': ('map', '?Demand@CResBitmap@@QAEPAXXZ'),
        'gcc_orig': 0x77ECC0,
        'gcc_ours': ('map', '?GetColorCount@CResBitmap@@QAEHXZ'),
        'gct_orig': 0x77ECE0,
        'gct_ours': ('map', '?GetColorTable@CResBitmap@@QAEPAURGBQUAD@@XZ'),
        'setpal_orig': 0x7AE2B0,
        'setpal_ours': ('map', '?SetPalette@CVidCell@@QAEXPAURGBQUAD@@HG@Z'),
        'release_orig': 0x77F190,
        'release_ours': ('map', '?Release@CResBitmap@@QAEHXZ'),
        'polys_orig': 0x5CE350,
        'polys_ours': ('map', '?FXRenderClippingPolys@CInfinity@@QAEHHHHABVCPoint@@ABVCRect@@EI@Z'),
        'fxunlock_orig': 0x5CE930,
        'fxunlock_ours': ('map', '?FXUnlock@CInfinity@@QAEHIPBVCRect@@ABVCPoint@@@Z'),
        'fxblt_orig': 0x5CE0A0,
        'fxblt_ours': ('map', '?FXBltFrom@CInfinity@@QAEHHAAVCRect@@HHHHI@Z'),
        'isect_orig': 0x8474D0,
    },
    'returns': 'void',
}


def _offsets(side, ctx):
    """area/infinity/bitmap offsets of one side."""
    if side == 'orig':
        return EXE
    import layout
    area = layout.our_offsets(ctx['pdb'], 'CGameArea')
    inf = layout.our_offsets(ctx['pdb'], 'CInfinity')
    vis = layout.our_offsets(ctx['pdb'], 'CVisibilityMap')
    bmp = layout.our_offsets(ctx['pdb'], 'CVidBitmap')
    return {'area': {'infinity': area['m_cInfinity'][0], 'search': area['m_search'][0],
                     'visibility': area['m_visibility'][0]},
            'nCurrentX': inf['nCurrentX'][0], 'rViewPort': inf['rViewPort'][0],
            'width': vis['m_nWidth'][0],
            'bitmap': ctx['off']['ours']['field_1E2'] + bmp['pRes'][0]}


def _intersect(m, raw):
    """USER32!IntersectRect; ours has it as a function of its own."""
    a = struct.unpack('<4i', m.uc.mem_read(raw[1], 16))
    b = struct.unpack('<4i', m.uc.mem_read(raw[2], 16))
    r = (max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3]))
    hit = r[0] < r[2] and r[1] < r[3]
    m.uc.mem_write(raw[0], struct.pack('<4i', *(r if hit else (0,) * 4)))
    return int(hit), None


def build(side, inp, pe, addrs, ctx):
    from member_case import decoded_stub, make, poke
    at = _offsets(side, ctx)
    m, addr = make(CASE, side, pe, addrs, ctx, {
        'm_pos': struct.pack('<ii', *inp['pos']),
        'm_posZ': struct.pack('<i', inp['z']),
        'm_listType': bytes([2]),
        'm_bHasHeight': bytes([inp['has_height']]),
        'field_1C2': struct.pack('<i', inp['f1c2']),
        'field_1D4': struct.pack('<i', inp['shadow']),
        'field_1D8': struct.pack('<H', inp['dirs'] & 0xFFFF),
        'field_1DA': struct.pack('<H', inp['dir'] & 0xFFFF),
        'field_1DE': struct.pack('<i', inp['shown']),
        'field_29C': bytes([inp['palette']]),
        'field_2A0': bytes([inp['mirror_ud']]),
        'field_2A1': bytes([inp['mirror_lr']]),
        'm_visualEffect': struct.pack('<4BiI', *inp['fx'], 0, 0, inp['trans'], inp['flags']),
    }, args=[('pArea', 0x1111), ('pVidMode', 0x2222), ('a3', 0x33)],
        blocks=[('area', 0x1000), ('anim', 0x10), ('cell', 0x10), ('bitmap', 0x10)])
    off = ctx['off'][side]
    this, area = m.this_addr, addr['area']
    poke(m, this + off['m_pArea'], area)
    poke(m, this + off['m_animation'], addr['anim'])
    poke(m, this + off['m_shadow'], addr['cell'])
    poke(m, this + at['bitmap'], addr['bitmap'])
    m.this_init = bytes(m.uc.mem_read(this, m.this_size))
    inf = area + at['area']['infinity']
    poke(m, inf + at['nCurrentX'], *inp['view'])
    poke(m, inf + at['rViewPort'], 20, 30, 660, 510)
    m.uc.mem_write(area + at['area']['visibility'] + at['width'],
                   struct.pack('<h', inp['width']))
    for name, delta in at['area'].items():
        m.sents[name] = area + delta
    m.sents['m_terrainTable'] = this + off['m_terrainTable']

    def on(key, name, kinds, ret=0, writes=()):
        decoded_stub(m, name, addrs[key + '_' + side], 'thiscall', kinds, ret, writes)
    on('itv', 'IsTileVisible', ('p', 'i'), inp['visible'])
    on('gmc', 'GetMobileCost', ('p', 'pt', 'p', 'b', 'i'), inp['cost'])
    on('ssd', 'SetSequenceDirection', ('p', 'p'))
    on('calcfx', 'CalculateFxRect', ('p', '-', '-', 'p'), 0,
       [(1, struct.pack('<4i', 3, 5, 83, 65)), (2, struct.pack('<2i', 37, 52))])
    on('gho', 'GetHeightOffset', ('p', 'pt', 'b'), 17)
    on('gtc', 'GetTintColor', ('p', 'pt', 'b'), 0x00308040)
    on('settint', 'SetTintColor', ('p', 'i'))
    on('fxprep', 'FXPrep', ('p', 'rc', 'i', 'i', 'pt', 'pt'), 1)
    on('fxlock', 'FXLock', ('p', 'rc', 'i'), inp['lock'])
    on('fxrender', 'FXRender', ('p', 'p', 'i', 'i', 'i', 'i'), 1)
    on('demand', 'CResBitmap::Demand', ('p',), 0x5000)
    on('gcc', 'CResBitmap::GetColorCount', ('p',), 200)
    on('gct', 'CResBitmap::GetColorTable', ('p',), 0x6000)
    on('setpal', 'CVidCell::SetPalette', ('p', 'i', 'i', 'w'))
    on('release', 'CResBitmap::Release', ('p',))
    on('polys', 'FXRenderClippingPolys', ('p', 'i', 'i', 'i', 'pt', 'rc', 'b', 'i'), 1)
    on('fxunlock', 'FXUnlock', ('p', 'i', 'i', 'pt'), 1)
    on('fxblt', 'FXBltFrom', ('p', 'i', 'rc', 'i', 'i', 'i', 'i', 'i'), 1)
    if side == 'orig':
        m.add_stub({'name': 'IntersectRect', 'kind': 'iat', 'addr': addrs['isect_orig'],
                    'conv': 'stdcall', 'nargs': 3, 'pop': 12, 'action': _intersect})
    return m


W = dict(pos=(400, 300), z=25, has_height=0, f1c2=0, shadow=0, dirs=1, dir=0,
         shown=1, palette=0, mirror_ud=0, mirror_lr=0, fx=(0, 0), trans=0x60, flags=0x40,
         view=(100, 50), width=90, visible=1, cost=5, lock=1)

SETS = {
    'plain': dict(W),
    'negative-pos': dict(W, pos=(-5, -7), view=(-60, -60)),
    'wide-area': dict(W, pos=(4000, 40000), view=(3800, 39900), width=300),
    'not-visible': dict(W, visible=0),
    'visible-byte': dict(W, visible=0x100),
    'impassable': dict(W, cost=0xCCCCCCFF),
    'hidden': dict(W, shown=0),
    'off-screen': dict(W, view=(1000, 1000)),
    'edge-touch': dict(W, view=(443, 0)),
    'lock-fails': dict(W, lock=0),
    'turns': dict(W, dirs=16),
    'dirs-negative': dict(W, dirs=-1),
    'height': dict(W, has_height=1),
    'height-1c2': dict(W, f1c2=1),
    'shadow': dict(W, shadow=1),
    'tint-0': dict(W, fx=(1, 0)),
    'tint-1': dict(W, fx=(0, 1)),
    'tint-other': dict(W, fx=(2, 2)),
    'palette': dict(W, palette=1),
    'north': dict(W, dir=8, mirror_lr=1, mirror_ud=1),
    'past-north': dict(W, dir=9, mirror_lr=1),
    'past-north-fixed': dict(W, dir=9, mirror_lr=0),
    'both-toggle': dict(W, dir=10, mirror_lr=1, mirror_ud=1),
    'west': dict(W, dir=4, mirror_ud=1),
    'past-west': dict(W, dir=5, mirror_ud=1),
    'before-east': dict(W, dir=11, mirror_lr=1),
    'east': dict(W, dir=12, mirror_lr=1, mirror_ud=1),
    'south-shadow': dict(W, dir=7, shadow=1, mirror_ud=1, palette=1, f1c2=1, fx=(1, 1)),
    'dir-negative': dict(W, dir=-1, mirror_lr=1, mirror_ud=1),
    'flags-high': dict(W, flags=0x5A5A0040),
    'flags-high-toggle': dict(W, flags=0x80000040, dir=10, mirror_ud=1, shadow=1),
    'trans-high': dict(W, trans=0x1F60, palette=1),
    'trans-negative': dict(W, trans=-100, palette=1, shadow=1),
    'partly-clipped': dict(W, view=(350, 250)),
    'partly-clipped-toggle': dict(W, view=(350, 250), dir=10, mirror_ud=1),
    'twos': dict(W, palette=2, mirror_ud=2, mirror_lr=2, shadow=2, dir=10),
}
