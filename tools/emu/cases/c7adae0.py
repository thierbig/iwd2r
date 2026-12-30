"""0x7ADAE0 CVidCell::GetSequenceLength(WORD nSequence, BOOLEAN bDemanded)
-- differential emu case (evidence docs/evidence/7ADAE0.md; scratch
listings /tmp/t129/, addresses listing-verified).

Exe (this = CVidCell, ret 8): VC6 arg-slot reuse -- Demand(&bDemanded)
gets the ADDRESS OF THE CALLER'S OWN bDemanded ARG SLOT (lea eax,[esp+8]
0x7adae0).  Demand 0x7ad490 FALSE -> pop edi; ret 8 with al = Demand's
return low byte (0).  Then CResRef::operator!= 0x78ab40 (this = this+0xBC,
arg &empty-global 0x8c5cf8) picks the header/sequences blocks:
  differ  -> hdr = [pcur 0xB8 + 0x58], seqs = [pcur + 0x60]
  same    -> dbl = [pRes 0xA8 + 0x7E]; hdr = [pRes+0x58] if dbl else
             [pRes+0x54]; seqs = [pRes+0x60]   (0x7adb0e-2b)
Count gate: movzx dx, byte [hdr+0xA] 0x7adb2e; arg nSequence (WORD,
[esp+0x14] after 4 pushes) cmp si,dx UNSIGNED jae 0x7adb74 -> nFrames
byte = 0.  In range (re-picking seqs the same way): nFrames = byte
[seqs + (nSequence & 0xffff)*4] 0x7adb5b/6f.  Release arm: byte
bDemanded ([esp+0x18], post-Demand slot read 0x7adb76) == 0 ->
operator!= again -> this=pcur call 0x77fe40 (0x7adb94) else this=pRes
call 0x77f820 (0x7adba8); both leaves inline_ok here.  Return al = bl =
the sequence's nFrames byte (0x7adbae).

Ours (0x85F000, ebp frame, src/CVidCell.cpp:339-360; addresses of the
build at the second read): identical shape -- Demand via ILT 0x40c1da
with &[ebp+0xc] (same arg slot, 0x85f00a), FALSE arm explicit xor al,al
0x85f013 (0 vs exe's Demand-al -- Demand stub ret 0 makes both 0);
GetResBamHeader 0x41b4cd 0x85f01e / GetResSequences 0x4203ab 0x85f032
stubbed inline_ok returning the SAME hdr/seqs cells the exe's block picks
land on (fixture aliases every slot: pres+0x54, pres+0x58, pres+0x60,
pcur+0x58, pcur+0x60); same movzx byte [eax+0xa] count gate 0x85f027,
same unsigned jae 0x85f02e, same byte [eax + n*4] 0x85f03a; Release
0x4051af 0x85f043 inline_ok void.  No field map: CVidCell offsets
identical both sides (c7add80 precedent).

SETS cover: same-resref undoubled (resdiff=0, dbl=0, hdr=pRes+0x54),
differ-resref (pcur blocks), same-resref doubled (dbl=1 -> pRes+0x58),
out-of-range == count (jae taken), out-of-range 0xffff (unsigned
width), demanded (no release), demand-false (return 0), and nSequence 0
(first entry).

Second read (listing 0x7ADAE0-0x7ADBC0 against the source and our
0x85F000): same.  What the eight sets above could NOT see: they stub
ours' GetResBamHeader, GetResSequences and CVidCell::Release inline_ok,
so on our side neither the three-way header pick, nor the sequences pick,
nor the choice between the header cell's and the resource cell's Release
ever ran, and the leaf Release calls were inline_ok on both sides (not
even the receiver compared).  The 'real' sets run them: ours'
GetResBamHeader (0x85EF10), GetResSequences (0x85EFC0) and CVidCell::Release
(0x85F240) un-stubbed, the resref test both share real on both sides
(ours CResRef::operator!= 0x72D5A0, exe 0x78AB40, reading the empty
string at 0x8C5CF8); only the leaves are stubbed -- CResCellHeader::Release
(exe 0x77FE40, ours 0x72A6E0) and CResCell::Release (exe 0x77F820, ours
0x729E10) -- inline_ok OFF, receiver unmasked.  Each pick slot owns a cell
(pRes+0x54: nSequences 0x11; pRes+0x58: 0x22; pcur+0x58: 0x33) and a
sequence table (pRes+0x60, pcur+0x60; stride 4, entry k nFrames = 0x0100+k
resp. 0x8200+0x40+k: the high byte is NOT what is returned).  So the gate
names the header slot and the returned byte the table: R1 -> 1, Release(pRes);
R2 / R3 (m_bCacheHeader 1 and 0x100, a dword test) -> 1; R4 -> 0x41,
Release(pcur); R8 nSequence 0x11 -> 0 (undoubled) but R9 -> 0x11 (doubled
slot); R10 nSequence 0x33 -> 0 in the pcur slot (== its count); R11 ->
0x43 (pcur entry 3 = 0x8243); R12 pRes entry 2 = 0xFF02 -> 2 (a byte, not
the word); R13 nSequence 0xFFFF -> 0.  R5-R7: demanded (the byte, no
Release) / demand FALSE (0).  Controls, each on our side only: nSequences
0x34 in the pcur slot -> R10 DIFF (0x73 vs 0); pcur+0x60 pointed at the
pRes table -> R4, R5, R11 DIFF (0x01 / 0x03 vs 0x41 / 0x43); the eight old
sets stay EQUAL in both.  Still not tested: the leaf Release bodies,
Demand's body, our NULL guard on the header cell (0x85F268).
"""

import struct

CASE = {
    'name': 'CVidCell::GetSequenceLength',
    'short': 'VidCell::GetSequenceLength',
    'exe': 0x7ADAE0,
    'ours': ('map', '?GetSequenceLength@CVidCell@@QAEEGE@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    # BYTE return (mangle ...E@Z): u8 masks eax to the low byte.  Upper
    # eax bits are dead and differ BY CONSTRUCTION -- the exe's demanded
    # path jne 0x7adbad skips the release call so eax keeps the seqs
    # block pointer's high bits into the final mov al,bl 0x7adbae, while
    # ours ALWAYS calls its (stubbed) Release which zeroes eax before
    # the same mov al,bl 0x85f049.
    'returns': 'u8',
    'extra': {
        'demand_orig': 0x7AD490,
        'demand_ours': ('map', '?Demand@CVidCell@@QAEHAAE@Z'),
        'rneq_orig': 0x78AB40,
        'relhdr_orig': 0x77FE40,
        'relres_orig': 0x77F820,
        'gbam_ours': ('map', '?GetResBamHeader@CVidCell@@QAEPAUbamHeader_st@@XZ'),
        'gseq_ours': ('map', '?GetResSequences@CVidCell@@QAEPAUsequenceTableEntry_st@@XZ'),
        'rel_ours': ('map', '?Release@CVidCell@@QAEXAAE@Z'),
        # the 'real' sets: only the leaves are stubbed, on both sides
        'relhdr_ours': ('map', '?Release@CResCellHeader@@QAEHXZ'),
        'relres_ours': ('map', '?Release@CResCell@@QAEHXZ'),
    },
}

_LEAVES = (('CResCellHeader::Release', 'relhdr_orig', 'relhdr_ours'),
           ('CResCell::Release', 'relres_orig', 'relres_ours'))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    real = inp['real']
    this = blk_alloc(CASE['this_size'])
    pres = blk_alloc(0x90)
    pcur = blk_alloc(0x70)
    if real:
        # one header cell per pick slot, each with its own nSequences
        # (the gate names the slot), and one sequence table per pick
        # slot (the returned byte names the table)
        hdr54, hdr58, hdrcur = (blk_alloc(0x10) for _ in range(3))
        seqres, seqcur = blk_alloc(0x100), blk_alloc(0x100)
    else:
        hdr = blk_alloc(0x10)
        seqs = blk_alloc(0x10)
    adm = blk_alloc(4)
    nseq = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nSequence', nseq, 4, 'val'), ('bDemanded', adm, 4, 'val')])
    m.set_arg('nSequence', 0, p('<I', inp['nseq'] & 0xFFFF))
    m.set_arg('bDemanded', 0, p('<I', inp['dem']))

    m.set_this(0xA8, p('<I', pres))
    m.set_this(0xB8, p('<I', pcur))
    m.set_this(0xBC, p('<8s', inp['resref']))
    m.uc.mem_write(pres + 0x7E, p('<I', inp['dbl']))
    if real:
        for base, off, cell, val in ((pres, 0x54, hdr54, inp['n54']),
                                     (pres, 0x58, hdr58, inp['n58']),
                                     (pcur, 0x58, hdrcur, inp['ncur'])):
            m.uc.mem_write(base + off, p('<I', cell))
            m.uc.mem_write(cell + 0xA, p('<B', val))
        # sequenceTableEntry_st = {SHORT nFrames; WORD nStartingFrame;}
        # -> stride 4; 0x34 entries, entry k nFrames = base + k
        for tbl, base in ((seqres, 0x0100), (seqcur, 0x8240)):
            m.uc.mem_write(tbl, b''.join(
                p('<HH', base + k, 2 * k) for k in range(0x34)))
        if inp['ff02']:
            # entry 2 of the pRes table: nFrames with a high byte that
            # is NOT what comes back
            m.uc.mem_write(seqres + 2 * 4, p('<HH', 0xFF02, 0x4444))
        m.uc.mem_write(pres + 0x60, p('<I', seqres))
        m.uc.mem_write(pcur + 0x60, p('<I', seqcur))
    else:
        # alias every block-pick slot to the same hdr/seqs cells: the exe's
        # resdiff/dbl arms all land identically, ours' stubs return them
        for slot in ((pres, 0x54), (pres, 0x58), (pres, 0x60),
                     (pcur, 0x58), (pcur, 0x60)):
            m.uc.mem_write(slot[0] + slot[1],
                           p('<I', hdr if slot[1] != 0x60 else seqs))
        m.uc.mem_write(hdr + 0xA, p('<B', 3))
        m.uc.mem_write(seqs, p('<8h', 4, 0, 2, 0, 6, 0, 0, 0))

    m.add_stub({'name': 'CVidCell::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None],
                'default': {'ret': inp['demand']}})
    if side == 'orig':
        if not real:
            # real sets: the exe's 0x78ab40 runs against the empty global
            m.add_stub({'name': 'CResRef::operator!=', 'kind': 'code',
                        'addr': addrs['rneq_orig'], 'conv': 'thiscall',
                        'nargs': 1, 'pop': 4, 'arg_masks': [None],
                        'inline_ok': True,
                        'default': {'ret': inp['resdiff']}})
        for nm, key, _ in _LEAVES:
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'arg_masks': [None] if real else [0],
                        'inline_ok': not real})
    elif not real:
        m.add_stub({'name': 'CVidCell::GetResBamHeader', 'kind': 'code',
                    'addr': addrs['gbam_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': hdr}})
        m.add_stub({'name': 'CVidCell::GetResSequences', 'kind': 'code',
                    'addr': addrs['gseq_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': seqs}})
        m.add_stub({'name': 'CVidCell::Release', 'kind': 'code',
                    'addr': addrs['rel_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'inline_ok': True})
    else:
        # real sets: ours' GetResBamHeader, GetResSequences,
        # CVidCell::Release and CResRef::operator!= run un-stubbed; only
        # the leaves are stubs
        for nm, _, key in _LEAVES:
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'arg_masks': [None]})
    return m


def _s(**kw):
    base = dict(real=0, resref=b'MYRESREF', nseq=1, dem=0, demand=1,
                resdiff=0, dbl=0, ff02=False)
    base.update(kw)
    return base


def _r(**kw):
    base = _s(real=1, resref=b'', n54=0x11, n58=0x22, ncur=0x33)
    base.update(kw)
    return base


SETS = {
    'A-same-undoubled': _s(),
    'B-differ-resref': _s(resdiff=1),
    'C-same-doubled': _s(dbl=1),
    'D-oob-at-count': _s(nseq=3),
    'E-oob-ffff': _s(nseq=0xFFFF),
    'F-demanded': _s(dem=1),
    'G-demand-false': _s(demand=0),
    'H-seq0': _s(nseq=0),
    # real helpers (see the docstring): the gate names the header slot,
    # the returned byte the sequence table
    'R1-real-same-undoubled': _r(),
    'R2-real-same-doubled': _r(dbl=1),
    'R3-real-cache-flag-0x100': _r(dbl=0x100),
    'R4-real-differ': _r(resref=b'MYRESREF'),
    'R5-real-differ-demanded': _r(resref=b'MYRESREF', dem=1),
    'R6-real-same-demanded': _r(dem=1),
    'R7-real-demand-false': _r(demand=0, resref=b'MYRESREF'),
    'R8-real-gate-undoubled': _r(nseq=0x11),
    'R9-real-gate-doubled': _r(nseq=0x11, dbl=1),
    'R10-real-gate-cur': _r(nseq=0x33, resref=b'MYRESREF'),
    'R11-real-entry3-cur': _r(nseq=3, resref=b'MYRESREF'),
    'R12-real-byte-not-word': _r(nseq=2, ff02=True),
    'R13-real-oob-ffff': _r(nseq=0xFFFF),
}
