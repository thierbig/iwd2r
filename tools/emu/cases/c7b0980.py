"""emu case 0x7B0980 CVidCell::GetFrame (ours: map
?GetFrame@CVidCell@@UAEHE@Z, 0x85E980 in the build of 2026-12-30).

BOOL CVidCell::GetFrame(BOOLEAN bDemanded), src/CVidCell.cpp:2061:
FALSE at once when m_pRes (+0xA8) is NULL; when the low BYTE of the
bDemanded slot is 0, CResCell::Demand is called and a NULL result is
returned as FALSE; the BAM header is m_pBamHeaderCopy (+0x58) when
CResCell::m_bCacheHeader (+0x7E, DWORD) is non-zero and m_pBamHeader
(+0x54) otherwise; m_nCurrentSequence (+0xC6, SHORT) is reset to 0
unless it is below the header's nSequences byte (+0xA, unsigned WORD
compare); m_nCurrentFrame (+0xC4, SHORT) is then clamped against
sequences[seq].nFrames (signed): a frame not below nFrames is wrapped
modulo nFrames when field_C8 (+0xC8, int, any non-zero) is set and
nFrames > 0, set to 0 when it is set and nFrames <= 0, set to nFrames-1
when it is clear; a frame below 0 is then wrapped to nFrames + frame %
nFrames (0 when that equals nFrames), or 0 when field_C8 is clear or
nFrames <= 0.  CResCell::GetFrame(seq, frame, m_bDoubleSize) gets the
three values as dword pushes, its result goes to m_pFrame (+0xD0) and
the return is m_pFrame != NULL.

RE-READ 2026-12-30 (second read: exe 0x7B0980-0x7B0A9C, ours
0x85E980-0x85EB83 and the source, instruction for instruction): same.
m_pRes test and the FALSE return with m_pFrame untouched (0x7B0986 /
0x85E98A); the byte compare of the bDemanded slot (0x7B0997 / 0x85E998);
Demand (0x7B099D / 0x85E9A4), then eax tested; the header pick by a
dword compare of m_bCacheHeader (0x7B09B1 / 0x85E9CE); nSequences as a
zero-extended byte and the unsigned jb of the sequence (0x7B09BE /
0x85E9E1); the sequence table index (the exe zero-extends, ours
sign-extends the index -- the same for every sequence that survived the
reset, which is below 256); frame below nFrames by a signed word compare
(0x7B09F6 jl / 0x85EA44 jl); field_C8 by a dword compare (0x7B09FE,
0x7B0A2D / 0x85EA46, 0x85EAAA); nFrames <= 0 signed (0x7B0A03, 0x7B0A3F
/ 0x85EA53, 0x85EAD3); the two idiv wraps; the non-loop dec and the
three stores of 0; nFrames + rem and the == nFrames guard (0x7B0A5B /
0x85EAFB); m_bDoubleSize pushed as the dword at 0xD6 (0x7B0A6A /
0x85EB55); m_pFrame stored, setne (0x7B0A8B-0x7B0A91 / 0x85EB66-0x85EB6F);
ret 4.

Sets: 34, all EQUAL (the first version had 16), 27 of 27 blocks on the
original side (unchanged).  New: sequence equal to nSequences and one
below it, sequences 0x8000 and 0xFFFF, nSequences 0, m_bCacheHeader
0x100, frame equal to nFrames (loop and non-loop) and one below it, the
largest and the smallest frame, nFrames 1, field_C8 0x100, nFrames -1
with frame 0, BOOL 0x33221180, bDemanded 0x100 and 0xFF.  The GetFrame
witness now compares seq/frame at their declared width (0xFFFF): with
the original side's masks removed 28 sets DIFF on the upper words (0x1
from the m_pSequences pointer, 0x3322 from the BOOL).  Not tested: the
bodies of CResCell::Demand and CResCell::GetFrame (stubbed); ours'
sign-extended table index (unreachable, see above); a sequence that
nSequences keeps beyond the nine planted entries.

Waivers (both sides listing-verified; exe /tmp/w-p3-emu-w122/
0x7B0980-list.txt, ours /tmp/w-p3-emu-w122/0x7B0980-ours.txt):

1. CResCell member offsets -- the first version planted m_bCacheHeader
   at each side's own offset because ours drifted +2 (0x80).  That
   drift is gone (CResCell is pack(2)): one offset per member for both
   sides, ours PDB-read and asserted (m_pBamHeader 0x54,
   m_pBamHeaderCopy 0x58, m_pSequences 0x60, m_bCacheHeader 0x7E).
2. Ours' arg-slot reuse: ours reuses the bDemanded stack slot [ebp+8]
   as a local for the current sequence (writes 0x85E9D1 / 0x85E9F5 /
   0x85EA98, re-reads 0x85EA37 / 0x85EAB7 / 0x85EB08 / 0x85EB23 /
   0x85EB37 / 0x85EB4A); the exe never writes its arg [esp+0xC].  The
   value ours re-reads from the slot is the sequence value the exe
   re-reads from +0xC6 (no store between).  Precedent c431140 waiver 9.
3. CResCell::Demand (exe 0x77F4E0 / ours map ?Demand@CResCell@@QAEPAXXZ,
   called through the thunk 0x40EAED) and CResCell::GetFrame (exe
   0x77F520 / ours ?GetFrame@CResCell@@QAEPAUframeTableEntry_st@@GGH@Z,
   thunk 0x41F618) are stubbed on both sides with per-set 'rets'
   (Demand's res-data pointer; GetFrame's FRAMEENTRY* sentinel): the
   real functions read the parsed BAM frame tables, which the fixture
   plants directly.  This-pointer (the fake cell) and args (seq, frame,
   dword [this+0xD6]) are recorded; identical blk_alloc order gives
   identical fake addresses on both sides.
4. m_bDoubleSize is a BOOL read as the DWORD at 0xD6-0xD9 (exe 0x7B0A6A,
   ours 0x85EB55) -- packed CVidCell tail, sizeof 0xDA on both sides.
   Set 'dbl-neighbours' plants 0xD7-0xD9 too: the recorded dword carries
   them, both sides alike.
5. Signedness pinned by sets: sequence reset unsigned (exe 0x7B09CA jb
   / ours 0x85E9E8 jb), frame clamp signed (0x7B09F6 jl / 0x85EA44 jl),
   negative-frame re-entry signed (0x7B0A2B jge / 0x85EAA4 jns),
   nFrames<=0 signed jle (0x7B0A03, 0x7B0A3F / 0x85EA53, 0x85EAD3) and
   the nFrames+rem==nFrames -> 0 wrap guard (0x7B0A5B / 0x85EAFB).
6. Garbage in the upper words of the two WORD arguments: the exe tail
   pushes the frame with `push edx` after only `mov dx, [esi+0xC4]`
   (0x7B0A70/0x7B0A7F) and the sequence with `push eax` after only
   `mov ax, [esi+0xC6]` (0x7B0A78/0x7B0A80): the frame's upper word is
   what edx held (m_pSequences on the in-range path, nFrames-1 after the
   non-loop dec, 0 or 0xFFFF after idiv), the sequence's upper word is
   the high word of the m_bDoubleSize dword.  Ours zero-extends.  The
   parameters are unsigned short (GG in the mangled name, WORD in
   src/CResCell.cpp:50) and the real callee masks them itself
   (`and edi,0xffff` 0x77F540, `and eax,0xffff` 0x77F551), so
   arg_masks=[None,0xFFFF,0xFFFF,None] on BOTH sides compares seq/frame
   at their declared width (the first version masked to the byte, which
   the signature does not justify).  The dbl argument stays full width.
"""

import struct

# exe listing literals (/tmp/w-p3-emu-w122/0x7B0980-list.txt).
EXE_CACHE_OFF = 0x7E      # CResCell::m_bCacheHeader (packed tail)
EXE_BAMHDR_OFF = 0x54     # m_pBamHeader
EXE_BAMHDRCOPY_OFF = 0x58  # m_pBamHeaderCopy
EXE_SEQS_OFF = 0x60       # m_pSequences
EXE_DEMAND = 0x77F4E0
EXE_GETFRAME = 0x77F520

# ours: PDB-read in build() and asserted against these exe literals.
OURS_CACHE_EXPECTED = EXE_CACHE_OFF  # drift gone with CResCell pack(2)

HDR_SEQS = {0: 9, 1: 3}   # cacheHeader flag -> nSequences byte (hdrA/hdrB)
# sequences[i].nFrames, signed WORDs; nine entries so that every sequence
# the hdrA arm keeps (< 9) reads a planted one.
SEQ_NFRAMES = (2, 5, 0, 7, 0xFFFF, 1, 9, 0x7FFF, 3)

_SENT = None  # GetFrame FRAMEENTRY* sentinel, set from BLK_LO in build()

CASE = {
    'name': 'CVidCell::GetFrame',
    'short': 'BAM cell demand + sequence/frame clamp (unsigned seq, '
             'signed frame, loop-mode modulo wrap) + CResCell::GetFrame '
             'dispatch; one CResCell offset set, asserted',
    'exe': 0x7B0980,
    'ours': ('map', '?GetFrame@CVidCell@@UAEHE@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0xDA,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'demand_orig': EXE_DEMAND,
        'demand_ours': ('map', '?Demand@CResCell@@QAEPAXXZ'),
        'getframe_orig': EXE_GETFRAME,
        'getframe_ours': ('map',
                          '?GetFrame@CResCell@@QAEPAUframeTableEntry_st@@GGH@Z'),
    },
    'returns': 'u8',
}

_OURS = {}


def _cell_offsets(side, pe):
    """Fake CResCell member offsets, ours PDB-read with asserts (waiver 1)."""
    if side not in _OURS:
        if side == 'orig':
            _OURS[side] = (EXE_CACHE_OFF, EXE_BAMHDR_OFF,
                           EXE_BAMHDRCOPY_OFF, EXE_SEQS_OFF)
        else:
            from pathlib import Path
            import layout
            pdb = Path(pe.path).with_suffix('.pdb')
            offs = layout.our_offsets(pdb, 'CResCell')
            got = (offs['m_bCacheHeader'][0], offs['m_pBamHeader'][0],
                   offs['m_pBamHeaderCopy'][0], offs['m_pSequences'][0])
            assert got[1:] == (EXE_BAMHDR_OFF, EXE_BAMHDRCOPY_OFF,
                               EXE_SEQS_OFF), \
                'CResCell header members drift: %s' % (got,)
            assert got[0] == OURS_CACHE_EXPECTED, hex(got[0])
            _OURS[side] = got
    return _OURS[side]


def build(side, inp, pe, addrs, ctx):
    global _SENT
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO  # per side: identical fixture addresses both sides
    cache, hdr, hdrcopy, seqs = _cell_offsets(side, pe)
    if _SENT is None:
        _SENT = BLK_LO + 0x3000   # fake FRAMEENTRY for the success sets

    this = blk_alloc(CASE['this_size'])
    dem = blk_alloc(4)
    cell = blk_alloc(0x84)    # fake demanded CResCell
    hdr_a = blk_alloc(0x20)   # m_pBamHeader target  (nSequences HDR_SEQS[0])
    hdr_b = blk_alloc(0x20)   # m_pBamHeaderCopy target (nSequences HDR_SEQS[1])
    seq_tab = blk_alloc(4 * len(SEQ_NFRAMES))
    frame_entry = blk_alloc(12)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bDemanded', dem, 4, 'val')])
    m.set_arg('bDemanded', 0, struct.pack('<I', inp['dem']))

    # this: pRes, sequence/frame seeds, loop flag, m_pFrame sentinel,
    # m_bDoubleSize (exe offsets; ours PDB-equal, header comment pins
    # the packed layout -- see CVidCell.h).
    m.set_this(0xA8, struct.pack('<I', cell if inp['res'] else 0))
    m.set_this(0xC4, struct.pack('<h', inp['fr']))        # m_nCurrentFrame
    m.set_this(0xC6, struct.pack('<H', inp['seq']))       # m_nCurrentSequence
    m.set_this(0xC8, struct.pack('<i', inp['loop']))      # field_C8 loop flag
    m.set_this(0xD0, struct.pack('<I', 0x51515))          # m_pFrame pre-store
    # m_bDoubleSize is a BOOL: the low byte from 'dbl', the other three
    # from 'dbl_hi' (little-endian) -- the function pushes the whole dword.
    m.set_this(0xD6, struct.pack('<I', inp['dbl'] | (inp.get('dbl_hi', 0) << 8)))

    # fake cell: the CResCell members at the offsets asserted above,
    # header/sequence pointers identical both sides.
    m.uc.mem_write(cell + cache, struct.pack('<I', inp['cache']))
    m.uc.mem_write(cell + hdr, struct.pack('<I', hdr_a))
    m.uc.mem_write(cell + hdrcopy, struct.pack('<I', hdr_b))
    m.uc.mem_write(cell + seqs, struct.pack('<I', seq_tab))
    nseqs = inp.get('nseq')   # per-set override of the planted nSequences byte
    for flag, base in ((0, hdr_a), (1, hdr_b)):
        m.uc.mem_write(base, bytes(0x20))
        m.uc.mem_write(base + 0xA, bytes((nseqs if nseqs is not None
                                         else HDR_SEQS[flag],)))  # BAMHEADER
    for i, nf in enumerate(SEQ_NFRAMES):                      # SEQUENCEENTRY
        m.uc.mem_write(seq_tab + 4 * i, struct.pack('<HH', nf, 0))

    demand_ret = cell if inp['demand'] else 0
    gf_ret = frame_entry if inp['gf'] else 0
    # GetFrame's G G H signature: seq/frame are unsigned short (waiver 6).
    gf_masks = [None, 0xFFFF, 0xFFFF, None]
    if side == 'orig':
        m.add_stub({'name': 'CResCell::Demand', 'kind': 'code',
                    'addr': addrs['demand_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'rets': [demand_ret]})
        m.add_stub({'name': 'CResCell::GetFrame', 'kind': 'code',
                    'addr': addrs['getframe_orig'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'rets': [gf_ret],
                    'arg_masks': gf_masks})
    else:
        m.add_stub({'name': 'CResCell::Demand', 'kind': 'code',
                    'addr': addrs['demand_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'rets': [demand_ret]})
        m.add_stub({'name': 'CResCell::GetFrame', 'kind': 'code',
                    'addr': addrs['getframe_ours'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'rets': [gf_ret],
                    'arg_masks': gf_masks})
    return m


SETS = {
    # pRes NULL: early FALSE, no call at all.
    'null-res': dict(dem=1, seq=1, fr=1, loop=0, dbl=0, res=0,
                     demand=0, gf=1, cache=0),
    # bDemanded==0 and Demand fails -> FALSE.
    'demand-fail': dict(dem=0, seq=1, fr=1, loop=0, dbl=0, res=1,
                        demand=0, gf=1, cache=0),
    # baseline: demand ok, hdrA arm (cacheHeader 0), seq in range,
    # frame in range -> GetFrame success sentinel stored + TRUE.
    'demand-ok-inrange': dict(dem=0, seq=1, fr=1, loop=0, dbl=0, res=1,
                              demand=1, gf=1, cache=0),
    # hdrB arm (cacheHeader 1): seed seq 5 >= nSequences 3 -> reset to 0.
    'demanded-seq-clamp-b': dict(dem=1, seq=5, fr=1, loop=0, dbl=0, res=1,
                                 demand=0, gf=1, cache=1),
    # hdrA arm: seed seq 12 >= nSequences 9 -> reset to 0.
    'demanded-seq-clamp-a': dict(dem=1, seq=12, fr=1, loop=0, dbl=0, res=1,
                                 demand=0, gf=1, cache=0),
    # hdrB, seq kept (2 < 3) but entry nFrames 0 with loop 0: the
    # non-loop clamp stores nFrames-1 = 0xFFFF and the negative
    # re-entry then stores 0 over it.
    'seq-keep-nf0-noloop': dict(dem=1, seq=2, fr=3, loop=0, dbl=0, res=1,
                                demand=0, gf=1, cache=1),
    # loop mode: frame 12 >= nFrames 5 -> modulo wrap 12 % 5 = 2.
    'clamp-loop-mod': dict(dem=1, seq=1, fr=12, loop=1, dbl=0, res=1,
                           demand=0, gf=1, cache=0),
    # loop mode, nFrames 0 (signed jle) -> 0.
    'clamp-loop-nf0': dict(dem=1, seq=2, fr=1, loop=1, dbl=0, res=1,
                           demand=0, gf=1, cache=0),
    # loop mode, nFrames -1 (signed jle) -> 0.
    'clamp-loop-nfneg': dict(dem=1, seq=4, fr=3, loop=1, dbl=0, res=1,
                             demand=0, gf=1, cache=0),
    # non-loop clamp: frame 12 >= nFrames 7 -> nFrames-1 = 6.
    'clamp-noloop': dict(dem=1, seq=3, fr=12, loop=0, dbl=0, res=1,
                         demand=0, gf=1, cache=0),
    # negative frame, loop mode: -3 % 7 = -3 -> nFrames + rem = 4.
    'neg-loop-mod': dict(dem=1, seq=3, fr=-3, loop=1, dbl=0, res=1,
                         demand=0, gf=1, cache=0),
    # negative frame, loop mode: -7 % 7 = 0 -> nFrames+0 == nFrames -> 0.
    'neg-loop-mod-zero': dict(dem=1, seq=3, fr=-7, loop=1, dbl=0, res=1,
                              demand=0, gf=1, cache=0),
    # negative frame, loop mode, nFrames -1 -> 0.
    'neg-loop-nfneg': dict(dem=1, seq=4, fr=-2, loop=1, dbl=0, res=1,
                           demand=0, gf=1, cache=0),
    # negative frame, non-loop -> 0.
    'neg-noloop': dict(dem=1, seq=5, fr=-1, loop=0, dbl=0, res=1,
                       demand=0, gf=1, cache=0),
    # GetFrame stub returns NULL -> m_pFrame 0 (over the sentinel seed),
    # return FALSE.
    'gf-fail': dict(dem=1, seq=1, fr=1, loop=0, dbl=0, res=1,
                    demand=0, gf=0, cache=0),
    # m_bDoubleSize seeded: the recorded GetFrame arg carries it.
    'doublesize': dict(dem=1, seq=1, fr=1, loop=0, dbl=1, res=1,
                       demand=0, gf=1, cache=1),
    # ---- second read 2026-12-30: the boundaries the first sets straddled
    # sequence == nSequences: the compare is a strict `jb` -> reset to 0.
    'seq-eq-nseq': dict(dem=1, seq=9, fr=1, loop=0, dbl=0, res=1,
                        demand=0, gf=1, cache=0),
    # sequence nSequences-1: kept (a `jbe` would reset it to entry 0).
    'seq-last': dict(dem=1, seq=8, fr=1, loop=0, dbl=0, res=1,
                     demand=0, gf=1, cache=0),
    # sequences with the sign bit set: unsigned -> reset to 0 (a signed
    # compare would keep them and index far outside the table).
    'seq-unsigned-ffff': dict(dem=1, seq=0xFFFF, fr=1, loop=0, dbl=0, res=1,
                              demand=0, gf=1, cache=0),
    'seq-unsigned-8000': dict(dem=1, seq=0x8000, fr=1, loop=0, dbl=0, res=1,
                              demand=0, gf=1, cache=0),
    # nSequences byte 0: nothing is below it -> reset to 0.
    'nseq-zero': dict(dem=1, seq=1, fr=1, loop=0, dbl=0, res=1,
                      demand=0, gf=1, cache=0, nseq=0),
    # m_bCacheHeader 0x100: a non-zero DWORD picks the copy header (a byte
    # or bool test would pick the original, nSequences 9, and keep seq 5).
    'cache-flag-100': dict(dem=1, seq=5, fr=1, loop=0, dbl=0, res=1,
                           demand=0, gf=1, cache=0x100),
    # frame == nFrames: the compare is a strict `jl` -> the clamp runs.
    'frame-eq-nf-loop': dict(dem=1, seq=1, fr=5, loop=1, dbl=0, res=1,
                             demand=0, gf=1, cache=0),
    'frame-eq-nf-noloop': dict(dem=1, seq=3, fr=7, loop=0, dbl=0, res=1,
                               demand=0, gf=1, cache=0),
    # frame nFrames-1: kept, no clamp path taken.
    'frame-last-inrange': dict(dem=1, seq=3, fr=6, loop=0, dbl=0, res=1,
                               demand=0, gf=1, cache=0),
    # the largest frame: 32767 % 5 = 2.
    'clamp-loop-max': dict(dem=1, seq=1, fr=0x7FFF, loop=1, dbl=0, res=1,
                           demand=0, gf=1, cache=0),
    # the smallest frame: -32768 % 7 = -1 -> 6 (idiv by a positive divisor).
    'neg-min-loop': dict(dem=1, seq=3, fr=-32768, loop=1, dbl=0, res=1,
                         demand=0, gf=1, cache=0),
    # nFrames 1: any negative frame wraps to 1 + 0 == 1 -> 0.
    'neg-nf1-loop': dict(dem=1, seq=5, fr=-5, loop=1, dbl=0, res=1,
                         demand=0, gf=1, cache=0),
    # field_C8 0x100: any non-zero DWORD is the loop mode (a byte test
    # would clamp 12 to nFrames-1 = 4).
    'loop-flag-100': dict(dem=1, seq=1, fr=12, loop=0x100, dbl=0, res=1,
                          demand=0, gf=1, cache=0),
    # nFrames -1, frame 0: 0 is not below -1 -> the non-loop clamp stores
    # 0xFFFE, and the negative re-entry stores 0 over it.
    'nfneg-frame0-noloop': dict(dem=1, seq=4, fr=0, loop=0, dbl=0, res=1,
                                demand=0, gf=1, cache=0),
    # frame below nFrames 0: the first clamp is skipped, the second
    # (non-loop) stores 0.
    'neg-inrange-noloop': dict(dem=1, seq=2, fr=-1, loop=0, dbl=0, res=1,
                               demand=0, gf=1, cache=1),
    # BOOL 0x33221180: the recorded GetFrame argument carries bytes
    # 0xD7-0xD9; the exe's sequence push has 0x3322 as its upper word.
    'dbl-neighbours': dict(dem=1, seq=1, fr=1, loop=0, dbl=0x80,
                           dbl_hi=0x332211, res=1, demand=0, gf=1, cache=0),
    # bDemanded slot 0x100: the low byte is 0 -> Demand is called (and
    # succeeds here); 0xFF -> Demand is skipped although it would fail.
    'demanded-256': dict(dem=0x100, seq=1, fr=1, loop=0, dbl=0, res=1,
                         demand=1, gf=1, cache=0),
    'demanded-ff': dict(dem=0xFF, seq=1, fr=1, loop=0, dbl=0, res=1,
                        demand=0, gf=1, cache=0),
}
