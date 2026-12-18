"""emu case 0x7B0980 CVidCell::GetFrame (ours 0x81C2D0).

BYTE CVidCell::GetFrame(BOOLEAN bDemanded): demand the BAM cell on
bDemanded==0 (Demand fails -> FALSE), pick the BAM header by
CResCell::m_bCacheHeader (copy vs original), clamp m_nCurrentSequence
against the header's nSequences (unsigned jb), clamp/wrap
m_nCurrentFrame against sequences[seq].nFrames (signed; the loop flag
field_C8 chooses modulo-wrap vs nFrames-1/0 clamps, negative frames
wrap to nFrames+rem==nFrames->0), then call CResCell::GetFrame(seq,
frame, m_bDoubleSize), store the returned FRAMEENTRY* in m_pFrame and
return it != NULL.  Source parity verified arm-for-arm; ours compiles
the identical branch structure.

Waivers (both sides listing-verified: exe /tmp/task97-nsb9h/
exe-7B0980.txt, ours /tmp/task97-nsb9h/ours-81C2D0*.txt):

1. CResCell packing drift -- NEW INSTANCE of the known exe-tighter
   category (CItem 0xEE / CAITrigger 0x56 / CMessageSetTrigger 0x62).
   exe CResCell continues m_nFrameListSize 0x68 (WORD) with m_pPalette
   0x6A, m_doubleSizeFrameEntry 0x6E, m_bParsing 0x7A, m_bCacheHeader
   0x7E (listing 0x7B09B1 `cmp dword [ecx+0x7e]`); ours pads m_pPalette
   to 0x6C and drifts +2 from there: 0x70 / 0x7C / m_bCacheHeader 0x80
   (ours listing 0x81C31E `cmp dword [edi+0x80]`, PDB-read asserted).
   Layout NOT changed (standing rule); absorbed by planting
   m_bCacheHeader at each side's own offset -- the other CResCell
   members this function touches (m_pBamHeader 0x54, m_pBamHeaderCopy
   0x58, m_pSequences 0x60) are identical on both sides and asserted.
2. Ours' arg-slot reuse: ours reuses the bDemanded stack slot [ebp+8]
   as a local for the current sequence (writes 0x81C324 / 0x81C348 /
   0x81C3EB, re-reads 0x81C38A / 0x81C40A / 0x81C45B / 0x81C476 /
   0x81C48A); the exe never writes its arg [esp+0xC].  Inert under the
   contract: the callee's stack args are pushed copies, not the tracked
   arg block, so the slot writes escape the replayed regions, and the
   value ours re-reads from the slot is the same sequence value the exe
   recomputes.  Precedent c431140 waiver 9.
3. CResCell::Demand (exe 0x77F4E0 / ours map ?Demand@CResCell@@QAEPAXXZ
   via ILT 0x40CC52) and CResCell::GetFrame (exe 0x77F520 / ours
   ?GetFrame@CResCell@@QAEPAUframeTableEntry_st@@GGH@Z via ILT
   0x41B194) are stubbed on both sides with per-set 'rets' (Demand's
   res-data pointer; GetFrame's FRAMEENTRY* sentinel): the real
   functions read the parsed BAM frame/palette tables, which the
   fixture plants directly.  This-pointer (the fake cell) and args
   (seq, frame, dword [this+0xD6]) are compared full-width; identical
   blk_alloc order gives identical fake addresses on both sides.
4. m_bDoubleSize is read as a DWORD push spanning bytes 0xD6-0xD9
   (exe 0x7B0A6A, ours 0x81C4A8) -- packed CVidCell tail, sizeof 0xDA
   on both sides; bytes 0xD7-0xD9 stay zero on both sides, so the
   recorded dword equals the seed byte.
5. Signedness pinned by sets: sequence reset unsigned (exe 0x7B09CA jb
   / ours 0x81C33B jb), frame clamp signed (0x7B09F6 jl / 0x81C393
   jl), negative-frame re-entry signed (0x7B0A2B jge / 0x81C3F4 jns),
   loop-mode nFrames<=0 signed jle (0x7B0A03 / 0x81C3A9) and the
   nFrames+rem==nFrames -> 0 wrap guard (0x7B0A5B / 0x81C44E).
6. GetFrame stack-slot garbage in the sub-dword arguments' upper
   bytes: the exe tail pushes the frame argument with `push edx` after
   only `mov dx, [esi+0xC4]` (0x7B0A70/0x7B0A7F), so the upper 16 bits
   carry whatever edx held (m_pSequences on the in-range path 0x7B09D3,
   seq_tab-1 on the non-loop clamp 0x7B0A19, the idiv remainder on the
   wrap path); ours zero-extends (movzx, 0x81C464/0x81C3C1).  CResCell::
   GetFrame's mangled name is ...GGH@Z -- seq and frame are BYTE
   parameters the callee reads at byte width, so the upper bytes are
   ABI-unspecified garbage; arg_masks=[None,0xFF,0xFF,None] on BOTH
   sides compares seq/frame at the byte (machine.py _rec_args
   documents exactly this; precedent c556970/c431140).  The dbl
   argument (H, int) stays full width.
"""

import struct

# exe listing literals (/tmp/task97-nsb9h/exe-7B0980.txt).
EXE_CACHE_OFF = 0x7E      # CResCell::m_bCacheHeader (packed tail)
EXE_BAMHDR_OFF = 0x54     # m_pBamHeader
EXE_BAMHDRCOPY_OFF = 0x58  # m_pBamHeaderCopy
EXE_SEQS_OFF = 0x60       # m_pSequences
EXE_DEMAND = 0x77F4E0
EXE_GETFRAME = 0x77F520

# ours: PDB-read in build() and asserted against these exe literals.
OURS_CACHE_EXPECTED = EXE_CACHE_OFF  # drift gone with CResCell pack(2)

HDR_SEQS = {0: 9, 1: 3}   # cacheHeader flag -> nSequences byte (hdrA/hdrB)
SEQ_NFRAMES = (2, 5, 0, 7, 0xFFFF, 1)  # sequences[i].nFrames, signed WORDs

_SENT = None  # GetFrame FRAMEENTRY* sentinel, set from BLK_LO in build()

CASE = {
    'name': 'CVidCell::GetFrame',
    'short': 'BAM cell demand + sequence/frame clamp (unsigned seq, '
             'signed frame, loop-mode modulo wrap) + CResCell::GetFrame '
             'dispatch; CResCell m_bCacheHeader +2 packing drift kept '
             '(waiver 1)',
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
    m.set_this(0xD6, bytes((inp['dbl'],)))                # m_bDoubleSize

    # fake cell: cacheHeader at each side's own offset (waiver 1),
    # header/sequence pointers identical both sides.
    m.uc.mem_write(cell + cache, struct.pack('<I', inp['cache']))
    m.uc.mem_write(cell + hdr, struct.pack('<I', hdr_a))
    m.uc.mem_write(cell + hdrcopy, struct.pack('<I', hdr_b))
    m.uc.mem_write(cell + seqs, struct.pack('<I', seq_tab))
    for flag, base in ((0, hdr_a), (1, hdr_b)):
        m.uc.mem_write(base, bytes(0x20))
        m.uc.mem_write(base + 0xA, bytes((HDR_SEQS[flag],)))  # BAMHEADER
    for i, nf in enumerate(SEQ_NFRAMES):                      # SEQUENCEENTRY
        m.uc.mem_write(seq_tab + 4 * i, struct.pack('<HH', nf, 0))

    demand_ret = cell if inp['demand'] else 0
    gf_ret = frame_entry if inp['gf'] else 0
    # GetFrame's G G H signature: seq/frame are BYTE parameters (waiver 6).
    gf_masks = [None, 0xFF, 0xFF, None]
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
    # hdrB, seq kept (2 < 3) but entry nFrames 0 with loop 0:
    # non-loop clamp stores nFrames-1 = 0xFFFF.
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
}
