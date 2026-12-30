"""8327494 CVidCell::GetFrameSize -- differential emu case.

Exe 0x7ADD80 (this = CVidCell, ret 0x10): explicit nSequence/nFrame args
(word reads of the stack slots) with -1 defaults to current: nSequence==-1
-> [this+0xC6] (0x7ADD98); nFrame==-1 -> nFrame=[this+0xC4] AND nSequence
reloaded from [this+0xC6] (0x7ADDA9/B0 -- the explicit nSequence arg is
discarded on this arm). pRes (this+0xA8) NULL hits the UTIL_ASSERT call
(0x7ADDC1, line 1258): set L (second read 2026-12-29, whole listing
against the source = same; sets L-P are new, 16 sets A-P in all -- the
commit title before this one wrongly said 11).
NOT TESTED: the helper bodies of ours (GetResBamHeader/GetResSequences/
GetResFrame/Release are stubbed here; read by eye against the exe's
inline code: same offsets, ours' Release keeps its NULL guard).
Demand(&bDemanded) (0x7AD490) FALSE -> return 0 without touching the out.
Then exe-only CResRef::operator!= (0x78AB40) against the empty global picks
the [this+0xB8] header/sequences blocks (resdiff) or pRes+0x54/0x58 (dbl at
pRes+0x7E picks +0x58) and pRes+0x60; the two bound asserts are
UTIL_ASSERT(nSequence < header nSequences byte +0xA) (0x7ADE34, line 1271)
and UTIL_ASSERT(nFrame < WORD [seqs + nSequence*4]) (0x7ADE78, line 1272),
signed compares -- kept satisfied in every set (negative sequence args pass
the signed assert and then read OOB; not driven). GetFrame:
CResCellHeader::GetFrame (0x77FDA0, this=[this+0xB8]) or CResCell::GetFrame
(0x77F520, this=pRes), args (nSequence, nFrame, &cell at this+0xD6),
ret 0xC. Success writes frameSize.cx = WORD [frame+0] and
frameSize.cy = WORD [frame+2] (zero-extended, 0x7ADED3/E1) and returns 1;
NULL frame leaves the out untouched and returns [esp+0x10] (0x7ADEEA) --
the push-ecx slot, which the prologue ZEROED at 0x7ADD8E as the BOOL
return local, so the exe returns FALSE(0), same as ours (measured orig
ret 0x00000000 in H-frame-null). Release (leaf CResCell/
CResCellHeader 0x77F820/0x77FE40; ours inside CVidCell::Release) runs when
the (possibly Demand-updated) bDemanded byte == 0.

Ours (src/CVidCell.cpp 0x7ADD80 port) is arm-for-arm the same; its inlined
helpers (GetResBamHeader/GetResSequences/GetResFrame/Release) are stubbed
inline_ok on ours, the exe-side leaves inline_ok on the exe; Demand is the
one symmetric compared callee; fixture aliases both resref arms to one
header/sequences block (resdiff drives the exe arm consistently). No field
map: CVidCell offsets are identical on both sides.
"""

import struct

CASE = {
    'name': 'CVidCell::GetFrameSize',
    'short': 'VidCell::GetFrameSize',
    'exe': 0x7ADD80,
    'ours': ('map', '?GetFrameSize@CVidCell@@QAEHFFAAVCSize@@E@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'demand_orig': 0x7AD490,
        'demand_ours': ('map', '?Demand@CVidCell@@QAEHAAE@Z'),
        'rneq_orig': 0x78AB40,
        'cellgf_orig': 0x77F520,
        'hdrgf_orig': 0x77FDA0,
        'cellrel_orig': 0x77F820,
        'hdrrel_orig': 0x77FE40,
        'uasrt_orig': 0x780C00,
        'uasrt_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gbam_ours': ('map', '?GetResBamHeader@CVidCell@@QAEPAUbamHeader_st@@XZ'),
        'gseq_ours': ('map', '?GetResSequences@CVidCell@@QAEPAUsequenceTableEntry_st@@XZ'),
        'gfrm_ours': ('map', '?GetResFrame@CVidCell@@QAEPAUframeTableEntry_st@@GG@Z'),
        'rel_ours': ('map', '?Release@CVidCell@@QAEXAAE@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    pres = blk_alloc(0x90)
    pcur = blk_alloc(0x70)
    hdr = blk_alloc(0x10)
    seqs = blk_alloc(0x10)
    frame = blk_alloc(0x10)
    out = blk_alloc(8)
    adm = blk_alloc(4)
    nseq = blk_alloc(4)
    nfrm = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nSequence', nseq, 4, 'val'), ('nFrame', nfrm, 4, 'val'),
                 ('out', out, 8, 'ref'), ('bDemanded', adm, 4, 'val')])
    m.set_arg('nSequence', 0, p('<I', inp['nseq'] & 0xFFFF))
    m.set_arg('nFrame', 0, p('<I', inp['nfrm'] & 0xFFFF))
    m.set_arg('bDemanded', 0, p('<I', inp['dem']))
    m.uc.mem_write(out, p('<II', 0xAAAAAAAA, 0xAAAAAAAA))

    m.set_this(0xC4, p('<H', inp['curframe'] & 0xFFFF))
    m.set_this(0xC6, p('<H', inp['curseq'] & 0xFFFF))
    pres_ptr = 0 if inp['pres'] is None else pres
    m.set_this(0xA8, p('<I', pres_ptr))
    m.set_this(0xB8, p('<I', pcur))
    m.set_this(0xBC, p('<8s', b'MYRESREF'))

    if pres_ptr:
        m.uc.mem_write(pres + 0x7E, p('<I', inp['dbl']))
        m.uc.mem_write(pres + 0x54, p('<I', hdr))
        m.uc.mem_write(pres + 0x58, p('<I', hdr))
        m.uc.mem_write(pres + 0x60, p('<I', seqs))
    m.uc.mem_write(pcur + 0x58, p('<I', hdr))
    m.uc.mem_write(pcur + 0x60, p('<I', seqs))
    m.uc.mem_write(hdr + 0xA, p('<B', 3))
    # sequenceTableEntry_st = {SHORT nFrames; WORD nStartingFrame;} -> stride 4
    m.uc.mem_write(seqs, p('<8h', 4, 0, 2, 0, 4, 0, 0, 0))
    m.uc.mem_write(frame, p('<hh8x', inp['vx'], inp['vy']))

    m.add_stub({'name': 'CVidCell::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None],
                'default': {'ret': inp['demand']}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['uasrt_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, None]})
    if side == 'orig':
        m.add_stub({'name': 'CResRef::operator!=', 'kind': 'code',
                    'addr': addrs['rneq_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None],
                    'inline_ok': True,
                    'default': {'ret': inp['resdiff']}})
        for nm, key in (('CResCell::GetFrame', 'cellgf'),
                        ('CResCellHeader::GetFrame', 'hdrgf')):
            m.add_stub({'name': nm, 'kind': 'code',
                        'addr': addrs[key + '_orig'], 'conv': 'thiscall',
                        'nargs': 3, 'pop': 0xC,
                        'arg_masks': [None] * 3, 'inline_ok': True,
                        'default': {'ret': frame if inp['ok'] else 0}})
        for nm, key in (('CResCell::Release', 'cellrel'),
                        ('CResCellHeader::Release', 'hdrrel')):
            m.add_stub({'name': nm, 'kind': 'code',
                        'addr': addrs[key + '_orig'], 'conv': 'thiscall',
                        'nargs': 0, 'pop': 0, 'arg_masks': [0],
                        'inline_ok': True})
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
                    'default': {'ret': frame if inp['ok'] else 0}})
        m.add_stub({'name': 'CVidCell::Release', 'kind': 'code',
                    'addr': addrs['rel_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'inline_ok': True})
    return m


def _s(**kw):
    base = dict(nseq=1, nfrm=1, curseq=1, curframe=1, dem=0, demand=1,
                pres=1, resdiff=0, dbl=0, ok=1, vx=10, vy=-20)
    base.update(kw)
    return base


SETS = {
    'A-basic': _s(),
    'B-demanded': _s(dem=1),
    'C-seq-default': _s(nseq=-1, curseq=2),
    'D-frame-default-quirk': _s(nfrm=-1, nseq=2, curseq=0, curframe=3),
    'E-both-default': _s(nseq=-1, nfrm=-1),
    'F-seq-boundary': _s(nseq=2),
    'G-frame-boundary': _s(nseq=0, nfrm=3),
    'H-frame-null': _s(ok=0),
    'I-demand-false': _s(demand=0),
    'J-resdiff': _s(resdiff=1, dem=1),
    'K-extremes': _s(vx=-32768, vy=32767),
    # pRes NULL -> UTIL_ASSERT line 1258 (0x7ADDC1), noreturn both sides
    'L-pres-null-assert': _s(pres=None),
    # nSequence == nSequences -> UTIL_ASSERT line 1271 (0x7ADE34)
    'M-seq-oob-assert': _s(nseq=3, nfrm=0, dem=1),
    # nFrame == nFrames[0] -> UTIL_ASSERT line 1272 (0x7ADE7A)
    'N-frame-oob-assert': _s(nseq=0, nfrm=4, dem=1),
    # pRes->m_bCacheHeader set: header from pRes+0x58 (0x7ADE22)
    'O-dbl-flag': _s(dbl=1, dem=1),
    # header resref differs AND nothing demanded: release through
    # CResCellHeader::Release on [this+0xB8] (0x7ADF0A)
    'P-resdiff-release': _s(resdiff=1, dem=0, ok=0),
}
