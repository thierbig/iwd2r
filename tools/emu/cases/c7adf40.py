"""0x7ADF40 CVidCell::GetNumberSequences(BOOLEAN bDemanded)
-- differential emu case (evidence docs/evidence/7ADF40.md; clone of the
committed c7adae0 GetSequenceLength shape, listing-verified).

Exe (this = CVidCell, ret 4): pRes NULL gate first -- eax=[this+0xA8]
0x7adf43, test, xor al,al / pop esi; ret 4 0x7adf4d.  Then the SAME VC6
arg-slot reuse as 0x7ADAE0: Demand(&bDemanded) gets the ADDRESS OF THE
CALLER'S OWN bDemanded ARG SLOT (lea eax,[esp+8] 0x7adf53), Demand
0x7ad490 stubbed, test al / pop esi; ret 4 on FALSE 0x7adf63.  The exe
INLINES GetResBamHeader's block pick: CResRef::operator!= 0x78ab40
(this = this+0xBC, arg &empty-global 0x8c5cf8) 0x7adf76;
  differ -> hdr = [pcur 0xB8 + 0x58]        0x7adf7f
  same   -> dbl = [pRes 0xA8 + 0x7E] 0x7adf90; hdr = [pRes+0x58] if dbl
            else [pRes+0x54]                 0x7adf97/0x7adf9c
nSequences = byte [hdr+0xA] 0x7adf9f -> bl (bamHeader_st.nSequences,
BYTE at 0xA in ours' ChDataTypes.h too).  Release arm: byte bDemanded
([esp+0x10] after the ebx/edi pushes, 0x7adfa2) == 0 -> operator!=
again 0x7adfb1 -> Release this=pcur 0x77fe40 (0x7adfc0) else this=pRes
0x77f820 (0x7adfd3); both leaves inline_ok here.  Return al = bl
0x7adfd8 -- BYTE-width return (upper eax dead by construction on every
path).

Ours (src/CVidCell.cpp:453, ebp frame): pRes NULL -> 0; !Demand
(&[ebp+0xc] -- same caller-slot address) -> 0; GetResBamHeader() ->
nSequences; Release(bDemanded); return.  The block pick lives inside
ours' out-of-line GetResBamHeader, stubbed inline_ok returning the SAME
hdr cell the exe's inline arms land on (fixture aliases every pick
slot: pres+0x54, pres+0x58, pcur+0x58); Release stubbed inline_ok.
No seqs block on either side (unlike 0x7ADAE0).  No field map: CVidCell
offsets identical both sides (c7adae0/c7add80 precedent).

'returns': 'u8' -- the exe returns al only; upper eax holds bDemanded /
Release-clobber garbage on every path.  Ours widens BYTE->SHORT for its
declaration; the u8 mask compares the byte both sides actually return.

SETS cover: pRes NULL (early 0, Demand never called), same-resref
undoubled (dbl=0, hdr=pRes+0x54, release via pRes leaf), same-resref
doubled (dbl=1 -> pRes+0x58), differ-resref (pcur blocks + pcur Release
leaf), demanded (no Release call), demand-false (return 0, no
operator!= / Release), byte value 0xFF (the returned lane), and
nSequences 0 (release still fires -- the 0 return must not be
conflated with the early-0 exits).
"""

import struct

CASE = {
    'name': 'CVidCell::GetNumberSequences',
    'short': 'VidCell::GetNumberSequences',
    'exe': 0x7ADF40,
    'ours': ('map', '?GetNumberSequences@CVidCell@@QAEFE@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    # BYTE-width return in the exe (mov al,bl 0x7adfd8); upper eax is
    # dead on every path (Release-clobbered or bDemanded).  Ours widens
    # to SHORT; u8 compares the live byte.
    'returns': 'u8',
    'extra': {
        'demand_orig': 0x7AD490,
        'demand_ours': ('map', '?Demand@CVidCell@@QAEHAAE@Z'),
        'rneq_orig': 0x78AB40,
        'relhdr_orig': 0x77FE40,
        'relres_orig': 0x77F820,
        'gbam_ours': ('map', '?GetResBamHeader@CVidCell@@QAEPAUbamHeader_st@@XZ'),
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
    adm = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bDemanded', adm, 4, 'val')])
    m.set_arg('bDemanded', 0, p('<I', inp['dem']))

    if not inp['nullres']:
        m.set_this(0xA8, p('<I', pres))
        m.uc.mem_write(pres + 0x7E, p('<I', inp['dbl']))
        # alias every block-pick slot to the same hdr cell: the exe's
        # resref/dbl arms all land identically, ours' stub returns it
        for slot in ((pres, 0x54), (pres, 0x58), (pcur, 0x58)):
            m.uc.mem_write(slot[0] + slot[1], p('<I', hdr))
    m.set_this(0xB8, p('<I', pcur))
    m.set_this(0xBC, p('<8s', b'MYRESREF'))
    m.uc.mem_write(hdr + 0xA, p('<B', inp['nseqval']))

    m.add_stub({'name': 'CVidCell::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None],
                'default': {'ret': inp['demand']}})
    if side == 'orig':
        m.add_stub({'name': 'CResRef::operator!=', 'kind': 'code',
                    'addr': addrs['rneq_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None],
                    'inline_ok': True,
                    'default': {'ret': inp['resdiff']}})
        for nm, key in (('CResCellHeader::Release', 'relhdr_orig'),
                        ('CResCell::Release', 'relres_orig')):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'arg_masks': [0], 'inline_ok': True})
    else:
        m.add_stub({'name': 'CVidCell::GetResBamHeader', 'kind': 'code',
                    'addr': addrs['gbam_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': hdr}})
        m.add_stub({'name': 'CVidCell::Release', 'kind': 'code',
                    'addr': addrs['rel_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'inline_ok': True})
    return m


def _s(**kw):
    base = dict(dem=0, demand=1, resdiff=0, dbl=0, nullres=False, nseqval=3)
    base.update(kw)
    return base


SETS = {
    'A-null-res': _s(nullres=True),
    'B-same-undoubled': _s(),
    'C-same-doubled': _s(dbl=1),
    'D-differ-resref': _s(resdiff=1),
    'E-demanded': _s(dem=1),
    'F-demand-false': _s(demand=0),
    'G-seqs-ff': _s(nseqval=0xFF),
    'H-seqs-zero': _s(nseqval=0),
}
