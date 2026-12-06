"""0x77FF50 CResCellHeader::Parse -- BAMHEADER parse into frames /
sequences / frame list / header copy, under a CSingleLock.

Vanilla (docs/evidence/77FF50.md + 0x77ff50 disasm): NULL buffer ->
return [this+0x50] (m_bParsed, 0x402305-style); magic 'BAH ' LE
0x20484142 / version 'V1  ' LE 0x20203156 compare -> 0 on mismatch
(0x77ff80); CSingleLock_Construct(this+0x20, 0) 0x7e6cbb +
CSingleLock_Lock(-1) 0x7e6ce2; assert m_nResSizeActual <= nTableOffset
(UtilAssert 0x780c00 line 0xcc5) and assert !m_bParsing (0xcc6) --
both assert arms NOT driven (m_nResSizeActual preseeded ABOVE
nTableOffset and m_bParsing left 0, so neither UtilAssert call runs;
an arm that asserts aborts, so only the non-asserting arms are
driven).  Frames arm: m_pFrames == 0 ->
operator new(nFrames*0xC) 0x7fc95b + inline rep movsd/movsb copy;
else WORD[m_pBamHeaderCopy+8] == nFrames -> skip (FIXME same-count
bug), else delete 0x7fc984 + new + copy.  Sequences arm: same pattern
with new(nSequences<<2) and BYTE[copy+10].  Frame list: sum of the
sequence-table first WORDs; m_nFrameListSize == sum -> skip, else
delete + new(sum<<1) + store size + copy.  m_pBamHeaderCopy == 0 ->
new(0x18); 24-byte header copy (inline dwords); m_pBamHeader = pData;
m_bParsed = 1; m_bParsing = 0; CSingleLock_Unlock 0x7e6cf7 TWICE
(explicit + unconditional MFC dtor call); return [this+0x50].

Ours (?Parse@CResCellHeader@@QAEHPAX@Z, map-resolved; 0x6ed030 in the
current build): same structure.  NULL -> return m_bParsed -- SAME arm
as the exe for this class (unlike CResCHR, controller divergence there
does not apply).  Magic/version inline compares.  CSingleLock is
INLINED (m_pObject store, no ctor call; crit at this+0x20 on both
sides): Lock = virtual dispatch through the crit vtable slot +4 with
stack arg -1, Unlock = slot +8 -- the fake crit vtable seeded at
this+0x20 carries ours' CCriticalSection::Lock/Unlock bodies; the exe
side never derefs its crit (its CSingleLock methods are stubbed) but
gets the same seed for state symmetry.  operator
new[] ??_U@YAPAXI@Z (frames/sequences/framelist), scalar ??2@YAPAXI@Z
(header copy), both cdecl (caller cleans); delete ??3@YAXPAXI@Z
(ptr,size) cdecl; copies through the _memcpy IAT thunk ('import',
'memcpy', c44ba90 precedent), header copy inline SSE movups+movq;
return value = m_bParsed re-read (0x6ebb47).

KNOWN COMPILER DIVERGENCE, absorbed not hidden: the exe unlocks TWICE
(unconditional explicit + MFC dtor), ours ONCE (explicit, guarded by
m_bLocked; the dtor-inlined arm at 0x6ebb59 is dead after the flag
clear) -- Lock stubbed rets [1] on BOTH sides so ours' one Unlock runs,
and BOTH
sides' Unlock stubs are inline_ok, so the compared sequence is
[operator new..., CSingleLock::Lock] on each side.  The second leave
on an already-unlocked crit is a no-op in both runtimes, so the
difference is benign plumbing, not behaviour.  The exe-only
CSingleLock ctor call is inline_ok (ours inlines the construction).
Our memcpy is ours-only inline_ok + action 'copy' (exe's copies are
inline movs) -- per c44ba90 the chunked write log replays into the
bump_new/preseed heap blocks identically on both sides.

LAYOUT, resolved live (NOT hand math): crit at 0x20 EQUAL both sides,
m_nResSizeActual 0x1C EQUAL; after the crit ours currently matches the
exe member-for-member through m_nFrameListSize (live PDB + our
disassembly: m_bParsed 0x50, m_pBamHeaderCopy 0x58, m_pFrames 0x5C,
m_pSequences 0x60, m_pFrameList 0x64, m_nFrameListSize WORD 0x68) --
only m_doubleSizeFrameEntry (exe 0x6A -> ours 0x6C) and m_bParsing
(exe 0x76 -> ours 0x78, dword) drift; this_size 0x90 covers both.
Every named-member seed goes through ctx['off'][side] so a future
layout wave cannot rot this case again (the frozen ours tuple it used
to carry did exactly that, twice).  Not driven: both UtilAssert arms (above) and the new-returns-
NULL asserts (bump_new never returns NULL).  Store granularity: the exe
copies the 24-byte header as inline dwords, ours as SSE 8-byte stores of
the identical bytes -- final state matches per byte, so the write-seq
differences are the compiler-traffic kind EQUAL(state,layout) tolerates.

Sets: fresh parse (every pointer NULL), all-skip reparse (old copy
counts and stored frame-list size all match), three single-field
reparse reallocs (frames / sequences / framelist counts differ),
NULL buffer with flag 0 and flag 1 (exe and ours BOTH return the
flag here -- 0x402305 vs src/CResCellHeader.cpp), and the
nSequences=0 edge (sum 0 -> new(0) + zero-length copy).
"""

import struct

CASE = {
    'name': 'CResCellHeader::Parse',
    'short': 'CResCellHeader::Parse',
    'exe': 0x77FF50,
    'ours': ('map', '?Parse@CResCellHeader@@QAEHPAX@Z'),
    'convention': 'thiscall',
    'this_class': 'CResCellHeader',
    'this_size': 0x90,           # covers exe (m_bParsing ends 0x7A)
                                 # and ours (0x7C) with slack
    'members': ('m_bParsed', 'm_pBamHeader', 'm_pBamHeaderCopy',
                'm_pFrames', 'm_pSequences', 'm_pFrameList',
                'm_nFrameListSize', 'm_bParsing'),
    'field_mapped': True,
    'extra': {'cslock_orig': 0x7E6CBB,       # CSingleLock ctor
              'lock_orig': 0x7E6CE2,         # CSingleLock::Lock(-1)
              'unlock_orig': 0x7E6CF7,       # CSingleLock::Unlock
              'opnew_orig': 0x7FC95B,        # operator new
              'opdel_orig': 0x7FC984,        # operator delete(void*)
              'lock_ours': ('map', '?Lock@CCriticalSection@@UAEHI@Z'),
              'unlock_ours': ('map', '?Unlock@CCriticalSection@@UAEHXZ'),
              'opnew_ours': ['??_U@YAPAXI@Z', '??2@YAPAXI@Z'],
              'opdel_ours': ['??3@YAXPAXI@Z'],
              'memcpy_ours': ('import', 'memcpy')},
    'returns': 'u32',
}

N_TABLE = 0x18        # nTableOffset == preseeded m_nResSizeActual (assert safe)
BAH = (0x20484142, 0x20203156)   # "BAH " "V1  " little-endian


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    buf = blk_alloc(0x40)
    cell = blk_alloc(4)        # value cell for the 'val' arg (must be mapped)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', cell, 4, 'val')])

    nframes = inp['nframes']
    nseqs = inp['nseqs']
    seqcounts = inp['seqcounts']
    total = sum(seqcounts)
    fl_off = N_TABLE + 4 * nseqs

    # Fake crit vtable seeded at this+0x20 on BOTH sides (ours dispatches
    # slot +4 Lock / +8 Unlock through it; exe never derefs its crit).
    cvt = blk_alloc(0x20)
    if side == 'orig':
        m.uc.mem_write(cvt + 4, struct.pack('<I', addrs['lock_orig']))
        m.uc.mem_write(cvt + 8, struct.pack('<I', addrs['unlock_orig']))
    else:
        m.uc.mem_write(cvt + 4, struct.pack('<I', addrs['lock_ours']))
        m.uc.mem_write(cvt + 8, struct.pack('<I', addrs['unlock_ours']))
    m.set_this(0x20, struct.pack('<I', cvt))

    # m_nResSizeActual at 0x1C (EQUAL offsets, not field-mapped): ABOVE
    # nTableOffset, so `m_nResSizeActual <= nTableOffset` is false and the
    # UtilAssert call (0x780c00) is skipped on both sides.
    m.set_this(0x1C, struct.pack('<I', N_TABLE + 4))

    flag = inp.get('parsed', 0)
    # Per-side offsets LIVE from the run's layout (ctx['off']) -- the
    # frozen ours tuple rotted twice (the CList/CArray wave put ours
    # +0x14 past the exe, then pulled it back to exe parity through
    # m_nFrameListSize), and the last frozen tuple seeded pre_fl into
    # what had become ours' real m_bParsing (0x78): the nonzero flag
    # fired ours' !m_bParsing assert arm (unstubbed UtilAssert abort ->
    # garbage eip), and the parsed flag missed ours' real m_bParsed
    # (0x50), flipping the null-buffer return.  Resolving every seed
    # through ctx['off'] removes the whole class of rot.
    off = ctx['off'][side]
    m.set_this(off['m_bParsed'], struct.pack('<I', flag))
    if inp.get('pre_frames'):
        m.set_this(off['m_pFrames'], struct.pack('<I', blk_alloc(0x40)))
    if inp.get('pre_seqs'):
        m.set_this(off['m_pSequences'], struct.pack('<I', blk_alloc(0x20)))
    if inp.get('fnl') is not None or inp.get('pre_fl'):
        m.set_this(off['m_pFrameList'], struct.pack('<I', blk_alloc(0x20)))
    if inp.get('fnl') is not None:
        m.set_this(off['m_nFrameListSize'], struct.pack('<H', inp['fnl']))
    if inp.get('pre_copy'):
        copy = blk_alloc(0x18)
        m.uc.mem_write(copy + 8, struct.pack('<H', inp['copy_frames']))
        m.uc.mem_write(copy + 10, struct.pack('<B', inp['copy_seqs']))
        m.set_this(off['m_pBamHeaderCopy'], struct.pack('<I', copy))

    if inp['hdr'] is not None:
        m.uc.mem_write(buf + 0, struct.pack('<I', BAH[0]))
        m.uc.mem_write(buf + 4, struct.pack('<I', BAH[1]))
        m.uc.mem_write(buf + 8, struct.pack('<H', nframes))
        m.uc.mem_write(buf + 10, struct.pack('<B', nseqs))
        m.uc.mem_write(buf + 0xC, struct.pack('<I', N_TABLE))
        m.uc.mem_write(buf + 0x14, struct.pack('<I', fl_off))
        for i, c in enumerate(seqcounts):
            m.uc.mem_write(buf + N_TABLE + 4 * i, struct.pack('<HH', c, 0))
        for i in range(total):
            m.uc.mem_write(buf + fl_off + 2 * i, struct.pack('<H', i + 1))
    m.set_arg('pData', 0, struct.pack('<I', buf if inp['hdr'] is not None else 0))

    # -- compared on both sides (same names) --
    # operator new: exe 0x7fc95b; ours ??_U@YAPAXI@Z + ??2@YAPAXI@Z
    m.add_stub({'name': 'operator new',
                'kind': 'code',
                'addr': addrs['opnew_orig'] if side == 'orig'
                else addrs['opnew_ours'][0],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'action': 'bump_new'})
    if side == 'ours':
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['opnew_ours'][1],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'action': 'bump_new'})
    # operator delete: exe 0x7fc984 void operator delete(void*); ours
    # ??3@YAXPAXI@Z sized (void*, size_t).  Same semantic (free the block);
    # ours' extra size push is dead CRT plumbing, so ours' stub is declared
    # with nargs 1 -- the size slot is never read, and the cdecl caller
    # cleans its own 8 bytes either way.  arg_masks [0] zeroes the pointer
    # in the record (same block either way; the free action ignores args).
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['opdel_orig'] if side == 'orig'
                else addrs['opdel_ours'][0],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'action': 'free',
                'arg_masks': [0]})
    # CSingleLock::Lock -- exe direct call, ours via crit vtable slot +4.
    # rets [1] BOTH sides: Lock(TRUE) succeeds in both runtimes; without a
    # script the stub's recorded ret defaults to 0 and the call records
    # differ cosmetically.
    m.add_stub({'name': 'CSingleLock::Lock',
                'kind': 'code',
                'addr': addrs['lock_' + ('orig' if side == 'orig' else 'ours')],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 1], 'rets': [1]})
    # CSingleLock::Unlock -- inline_ok BOTH sides (exe twice, ours once)
    m.add_stub({'name': 'CSingleLock::Unlock', 'kind': 'code',
                'addr': addrs['unlock_' + ('orig' if side == 'orig' else 'ours')],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'inline_ok': True})
    if side == 'orig':
        # exe-only: CSingleLock ctor (ours inlines it)
        m.add_stub({'name': 'CSingleLock::CSingleLock', 'kind': 'code',
                    'addr': addrs['cslock_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True})
    else:
        # ours-only: the copies go through the CRT import
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    'set1-fresh-parse': dict(hdr=1, nframes=2, nseqs=3,
                             seqcounts=[2, 1, 3], parsed=0),
    'set2-reparse-all-skip': dict(hdr=1, nframes=2, nseqs=3,
                                  seqcounts=[2, 1, 3], parsed=0,
                                  pre_frames=1, pre_seqs=1, pre_fl=1,
                                  fnl=6, pre_copy=1, copy_frames=2,
                                  copy_seqs=3),
    'set3-reparse-diff-frames': dict(hdr=1, nframes=2, nseqs=3,
                                     seqcounts=[2, 1, 3], parsed=0,
                                     pre_frames=1, pre_seqs=1, pre_fl=1,
                                     fnl=6, pre_copy=1, copy_frames=5,
                                     copy_seqs=3),
    'set4-reparse-diff-seqs': dict(hdr=1, nframes=2, nseqs=3,
                                   seqcounts=[2, 1, 3], parsed=0,
                                   pre_frames=1, pre_seqs=1, pre_fl=1,
                                   fnl=6, pre_copy=1, copy_frames=2,
                                   copy_seqs=7),
    'set5-reparse-diff-framelist': dict(hdr=1, nframes=2, nseqs=3,
                                        seqcounts=[2, 1, 3], parsed=0,
                                        pre_frames=1, pre_seqs=1,
                                        pre_fl=1, fnl=9, pre_copy=1,
                                        copy_frames=2, copy_seqs=3),
    'set6-null-buffer': dict(hdr=None, nframes=0, nseqs=0,
                             seqcounts=[], parsed=0),
    'set7-null-buffer-parsed1': dict(hdr=None, nframes=0, nseqs=0,
                                     seqcounts=[], parsed=1),
    'set8-zero-sequences': dict(hdr=1, nframes=1, nseqs=0,
                                seqcounts=[], parsed=0),
}
