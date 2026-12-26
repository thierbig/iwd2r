"""0x599360 CInfToolTip::StoreBackground(x, y, rClip, rStorage, bNumbered).

Tooltip background grab: reset current cell, Demand the BAM, GetFrame,
measure both frames with CVidCell::GetFrameSize, then clamp-compute the
rStorage rect.  exe decode (annotate.py 0x599360-0x599516, this=esi, ret
0x14): word [this+0xC6]=0 then word [this+0xC4]=0 (0x599391/0x599398);
pRes (this+0xA8) NULL hits UTIL_ASSERT (arm 0x599373, file 0x8afb80,
line 0x618) -- undrivable, pRes non-NULL in every set.  pRes->Demand()
(CResCell::Demand 0x77F4E0, call 0x59939F, test eax,eax 0x5993A4) NULL ->
SetRect(&rStorage,0,0,0,0) through the exe IAT [0x8474CC] and ret 0x14
(0x5993BC).  GetFrame 0x5981D0 (static call, mov ecx,esi 0x5993C1) FALSE
-> pRes->Release (0x77F820, 0x5993D0) and ret.  Then GetFrameSize(2,
word[this+0x5DC], &local, TRUE) (0x7ADD80 via 0x5993F4) and GetFrameSize
(1, word[this+0x5DA], &local, TRUE) (0x59940E); field_5E0=field_5DE.
THE MATH: size reads [esp+0x10]=size1.cx / [esp+0x18]=size2.cx
(0x59941A/E), then sar ecx,1 / sar edx,1 / add edx,ecx (0x59943C/E/442)
-- the exe halves BOTH widths and reuses edx=s1/2+s2/2 in the left-clamp
middle term (rClip.right - field_5DE - s1/2 - s2/2, sub ecx,edx
0x599459) AND in rStorage.right (left + s1/2 + s2/2 + field_5E0, add
eax,edx 0x5994BC).  top/bottom use m_pFrame (this+0xD0) nCenterY word
[eax+6] (0x59947D) and nHeight word [eax+2] (0x599494); four clamp ifs
against rClip; tail pRes->Release (0x599502), [this+0xD0]=0 (0x599508),
ret 0x14 (0x599516).  bNumbered (arg5) is never read by either side.

Ours (src/CInfCursor.cpp:900) is arm-for-arm the same EXCEPT the two
half-width terms: ours' left middle term uses full size1.cx and ours'
rStorage.right uses full size1.cx where the exe uses the sar'd halves --
the DIFF this case is built to expose (sites ~928/~932 vs exe
0x59943C/0x599442/0x599459/0x5994BC).  ours' head (62af39-62afda) writes
one dword zero at +0xC4 where the exe writes two words (C6 then C4) --
same final bytes, write-shape only.  ours' Demand-NULL arm inlines
CRect::SetRect (4 dword stores) where the exe calls the imported
SetRect -- stubbed inline_ok no-action exe-side, and the demand-null set
prewrites the zeros on both sides so the states compare.

Fixture = c7add80 (the CVidCell::GetFrameSize case, which runs REAL on
both sides here via gfs) for the pres/pcur/hdr/seqs/frame blob and the
Demand-compared / internals-inline_ok stub split; GetFrame and
CResCell::Demand/Release are the row's own callees, stubbed compared
both sides (names identical, allocation sequence identical, pointers
compare).  No field map: CInfToolTip/CVidCell offsets are
source-annotated identical on both sides (src/CInfCursor.h /* 05DA */
band, src/CVidCell.h 0xA8/0xB8/0xBC/0xC4/0xC6/0xD0).
"""

import struct

CASE = {
    'name': 'CInfToolTip::StoreBackground',
    'short': 'InfToolTip::StoreBackground: frame sizes + clamp math',
    'exe': 0x599360,
    'ours': ('map', '?StoreBackground@CInfToolTip@@UAEXHHABVCRect@@AAV2@E@Z'),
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
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('x', xa, 4, 'val'), ('y', ya, 4, 'val'),
                 ('rClip', rc, 0x10, 'ref'), ('rStorage', rs, 0x10, 'ref'),
                 ('bNumbered', nb, 4, 'val')])
    m.set_arg('x', 0, p('<i', inp['x']))
    m.set_arg('y', 0, p('<i', inp['y']))
    m.set_arg('bNumbered', 0, p('<I', inp['num']))
    m.uc.mem_write(rc, p('<4i', inp['l'], inp['t'], inp['r'], inp['b']))
    if inp['demok']:
        m.uc.mem_write(rs, p('<4I', 0xAAAAAAAA, 0xAAAAAAAA,
                             0xAAAAAAAA, 0xAAAAAAAA))
    else:
        # exe SetRect is an import stub (inline_ok, no action); ours writes
        # the zeros inline -- prewrite both so the states compare.
        m.uc.mem_write(rs, p('<4I', 0, 0, 0, 0))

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
        m.add_stub({'name': 'SetRect', 'kind': 'iat', 'addr': 0x8474CC,
                    'conv': 'stdcall', 'nargs': 5, 'pop': 20,
                    'arg_masks': [None] * 5, 'inline_ok': True})
    else:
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
                vx=10, nh=20, ncy=10, gfok=1, demok=1, num=0)
    base.update(kw)
    return base


SETS = {
    # exposes the right-term diff: right = 95+5+5+100=205 (exe) vs
    # 95+10+5+100=210 (ours, full s1)
    'A-basic': _s(),
    # inner max dominates: left 190 (exe) vs 185 (ours full s1)
    'B-middle-term': _s(x=400),
    'C-demand-null': _s(demok=0),
    'D-frame-null': _s(gfok=0),
    'E-left-clamp': _s(x=-500),
    'F-right-clamp': _s(f0=3000),
    'G-y-clamp': _s(y=1000, nh=50),
    'H-neg-width': _s(vx=-20, f0=50),
    'I-extremes': _s(vx=-32768, nh=32767, f0=32767, x=32767, y=-32768),
    'J-bnumbered': _s(num=1),
}
