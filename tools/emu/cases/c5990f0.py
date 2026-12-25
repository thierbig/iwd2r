"""0x5990F0 CInfToolTip::StoreBackground(nFrom, nTo, x, y, rClip, rStorage,
bNumbered) -- the tooltip background copied from one surface to another
(evidence docs/evidence/5990F0.md).

thiscall, ret 0x1C.  The twin of 0x599360 (case c599360, whose fixture this
is) with three differences, all driven here: the left edge starts at x less
half of field_5DE, WITHOUT half the left frame (0x5991BB-0x5991C1; the twin
takes that off too, 0x599440); a failed Demand leaves rStorage alone; and the
rect is blitted surface to surface through CVidBlitter::BltFast (0x5992D3)
until it stops saying lost or busy, or field_1932 is set.  GetFrameSize runs
real on both sides.  BltFast and CheckResults are compared stubs; the exe
hands BltFast a local rect, ours rStorage itself, so that pointer is masked
and the rect is compared where it is stored.
"""

import struct

CASE = {
    'name': 'CInfToolTip::StoreBackground',
    'short': 'InfToolTip::StoreBackground surface to surface',
    'exe': 0x5990F0,
    'ours': ('map', '?StoreBackground@CInfToolTip@@UAEXHHHHABVCRect@@AAV2@E@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfToolTip',
    'this_size': 0x5F0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gfs_orig': 0x7ADD80,
        'gfs_ours': ('map', '?GetFrameSize@CVidCell@@QAEHFFAAVCSize@@E@Z'),
        'gf_orig': 0x5981D0,
        'gf_ours': ('map', '?GetFrame@CInfToolTip@@QAEHXZ'),
        'vd_orig': 0x7AD490,
        'vd_ours': ('map', '?Demand@CVidCell@@QAEHAAE@Z'),
        'cd_orig': 0x77F4E0,
        'cd_ours': ('map', '?Demand@CResCell@@QAEPAXXZ'),
        'cr_orig': 0x77F820,
        'cr_ours': ('map', '?Release@CResCell@@QAEHXZ'),
        'rneq_orig': 0x78AB40,
        'cellgf_orig': 0x77F520,
        'hdrgf_orig': 0x77FDA0,
        'hdrrel_orig': 0x77FE40,
        'gbam_ours': ('map', '?GetResBamHeader@CVidCell@@QAEPAUbamHeader_st@@XZ'),
        'gseq_ours': ('map', '?GetResSequences@CVidCell@@QAEPAUsequenceTableEntry_st@@XZ'),
        'gfrm_ours': ('map', '?GetResFrame@CVidCell@@QAEPAUframeTableEntry_st@@GG@Z'),
        'gc_orig': 0x8CF6D8,
        'gc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gb_orig': 0x8CF6DC,
        'blt_orig': 0x7B68B0,
        'blt_ours': ('map', '?BltFast@CVidBlitter@@QAEHPAVIDirectDrawSurface@@II0PAURECT@@I@Z'),
        'chk_orig': 0x799F40,
        'chk_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        'gcvm_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'rel_ours': ('map', '?Release@CVidCell@@QAEXAAE@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    pres = blk_alloc(0x90)
    pcur = blk_alloc(0x70)
    hdr = blk_alloc(0x10)
    seqs = blk_alloc(0x10)
    frame = blk_alloc(0x10)
    rc = blk_alloc(0x10)
    rs = blk_alloc(0x10)
    xa = blk_alloc(4)
    ya = blk_alloc(4)
    nb = blk_alloc(4)
    fr = blk_alloc(4)
    to = blk_alloc(4)
    chitin = blk_alloc(0x2800)
    engine = blk_alloc(0x40)
    vm = blk_alloc(0x200)
    surf = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nFrom', fr, 4, 'val'), ('nTo', to, 4, 'val'),
                 ('x', xa, 4, 'val'), ('y', ya, 4, 'val'),
                 ('rClip', rc, 0x10, 'ref'), ('rStorage', rs, 0x10, 'ref'),
                 ('bNumbered', nb, 4, 'val')])
    m.set_arg('x', 0, p('<i', inp['x']))
    m.set_arg('y', 0, p('<i', inp['y']))
    m.set_arg('bNumbered', 0, p('<I', inp['num']))
    m.uc.mem_write(rc, p('<4i', inp['l'], inp['t'], inp['r'], inp['b']))
    m.uc.mem_write(rs, p('<4I', *[0xAAAAAAAA] * 4))
    m.set_arg('nFrom', 0, p('<i', 1))
    m.set_arg('nTo', 0, p('<i', 3))
    eng, pvm, surfs, stop = 0x3C4, 4, 0xA0, 0x1932
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        co = layout.our_offsets(pdb, 'CChitin')
        eng, stop = co['pActiveEngine'][0], co['field_1932'][0]
        pvm = layout.our_offsets(pdb, 'CWarp')['pVidMode'][0]
        surfs = layout.our_offsets(pdb, 'CVidMode')['pSurfaces'][0]
    m.uc.mem_write(addrs['gc_' + side], p('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(addrs['gb_orig'], p('<I', chitin))
    m.uc.mem_write(chitin + eng, p('<I', engine))
    m.uc.mem_write(chitin + stop, p('<I', inp['stop']))
    m.uc.mem_write(engine + pvm, p('<I', vm))
    m.uc.mem_write(vm + surfs, p('<I', surf))
    m.uc.mem_write(surf, p('<4I', 0x5000, 0x5001, 0x5002, 0x5003))
    m.add_stub({'name': 'CVidBlitter::BltFast', 'kind': 'code',
                'addr': addrs['blt_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                'arg_masks': [0, None, None, None, None, 0, None],
                'rets': list(inp['hr'])})
    m.add_stub({'name': 'CVidMode::CheckResults', 'kind': 'code',
                'addr': addrs['chk_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})

    m.uc.mem_write(this, b'\x99' * CASE['this_size'])
    m.set_this(0xA8, p('<I', pres))
    m.set_this(0xB8, p('<I', pcur))
    m.set_this(0xBC, p('<8s', b'MYRESREF'))
    m.set_this(0xD0, p('<I', frame))
    m.set_this(0x5DA, p('<H', inp['f1']))
    m.set_this(0x5DC, p('<H', inp['f2']))
    m.set_this(0x5DE, p('<H', inp['f0']))

    m.uc.mem_write(pres + 0x7E, p('<I', 0))
    m.uc.mem_write(pres + 0x54, p('<I', hdr))
    m.uc.mem_write(pres + 0x58, p('<I', hdr))
    m.uc.mem_write(pres + 0x60, p('<I', seqs))
    m.uc.mem_write(pcur + 0x58, p('<I', hdr))
    m.uc.mem_write(pcur + 0x60, p('<I', seqs))
    m.uc.mem_write(hdr + 0xA, p('<B', 3))
    # sequenceTableEntry_st = {SHORT nFrames; WORD nStartingFrame;} -> stride 4
    m.uc.mem_write(seqs, p('<8h', 4, 0, 2, 0, 4, 0, 0, 0))
    # FRAMEENTRY: +0 nWidth, +2 nHeight, +6 nCenterY
    m.uc.mem_write(frame, p('<hhhh', inp['vx'], inp['nh'], 0, inp['ncy']))

    m.add_stub({'name': 'CInfToolTip::GetFrame', 'kind': 'code',
                'addr': addrs['gf_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': frame if inp['gfok'] else 0}})
    m.add_stub({'name': 'CVidCell::Demand', 'kind': 'code',
                'addr': addrs['vd_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CResCell::Demand', 'kind': 'code',
                'addr': addrs['cd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': pres if inp['demok'] else 0}})
    if side == 'orig':
        m.add_stub({'name': 'CResRef::operator!=', 'kind': 'code',
                    'addr': addrs['rneq_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        for nm, key in (('CResCell::GetFrame', 'cellgf'),
                        ('CResCellHeader::GetFrame', 'hdrgf')):
            m.add_stub({'name': nm, 'kind': 'code',
                        'addr': addrs[key + '_orig'], 'conv': 'thiscall',
                        'nargs': 3, 'pop': 0xC,
                        'arg_masks': [None] * 3, 'inline_ok': True,
                        'default': {'ret': frame if inp['gfok'] else 0}})
        for nm, key in (('CResCell::Release', 'cr'),
                        ('CResCellHeader::Release', 'hdrrel')):
            m.add_stub({'name': nm, 'kind': 'code',
                        'addr': addrs[key + '_orig'], 'conv': 'thiscall',
                        'nargs': 0, 'pop': 0, 'arg_masks': [0],
                        'inline_ok': True})
    else:
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gcvm_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': vm}})
        m.add_stub({'name': 'CVidCell::GetResBamHeader', 'kind': 'code',
                    'addr': addrs['gbam_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': hdr}})
        m.add_stub({'name': 'CVidCell::GetResSequences', 'kind': 'code',
                    'addr': addrs['gseq_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': seqs}})
        m.add_stub({'name': 'CVidCell::GetResFrame', 'kind': 'code',
                    'addr': addrs['gfrm_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                    'inline_ok': True,
                    'default': {'ret': frame if inp['gfok'] else 0}})
        m.add_stub({'name': 'CVidCell::Release', 'kind': 'code',
                    'addr': addrs['rel_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'inline_ok': True})
        m.add_stub({'name': 'CResCell::Release', 'kind': 'code',
                    'addr': addrs['cr_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True})
    return m


def _s(**kw):
    base = dict(l=10, t=20, r=300, b=200, x=150, y=80, f0=100, f1=1, f2=2,
                vx=10, nh=20, ncy=10, gfok=1, demok=1, num=0, stop=0, hr=(0,))
    base.update(kw)
    return base


LOST, BUSY = 0x887601C2, 0x8876021C

SETS = {
    'A-basic': _s(),
    # wide left frame: the left edge must not move by half of it
    'B-wide-left-frame': _s(vx=90),
    'C-middle-term': _s(x=400),
    'D-demand-null': _s(demok=0),
    'E-frame-null': _s(gfok=0),
    'F-left-clamp': _s(x=-500),
    'G-right-clamp': _s(f0=3000),
    'H-y-clamp': _s(y=1000, nh=50),
    'I-neg-width': _s(vx=-20, f0=50),
    'J-lost-busy-then-done': _s(hr=(LOST, BUSY, 0)),
    'K-other-error': _s(hr=(0x80004005,)),
    'L-lost-while-closing': _s(hr=(LOST,), stop=1),
}
