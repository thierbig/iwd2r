"""0x42D6E0 CBaldurMessage::AddDroppedPlayer(playerID) -- queue a dropped
player's id into the first free m_pRemovedPlayerID slot under the
message-window critical section (exe 0x42D6E0, ret 4; ours
src/CMessage.cpp:2543).

Shape, verified instruction-by-instruction (listing /tmp/t227/batch1.txt):
SEH scope entry (0x42d6e0-0x42d6ee, mov eax,fs:[0] -- machine.py maps FS
at the TIB via the GDT, so the frame is dead weight in the emulator),
then CSingleLock over &field_9A: push 0 bInitialLock=FALSE (0x42d6fd),
lea eax,[esi+0x9a] (0x42d6ff), ctor thunk 0x7e6cbb (0x42d70a), then
Lock(-1) via thunk 0x7e6ce2 (0x42d71f).  Scan loop (exe
0x42d72a-0x42d753): SHORT counter cx 0..5, slot = m_pRemovedPlayerID[cx]
at this+cx*4+0xba (movsx eax,cx @0x42d72e / mov edi,[esi+eax*4+0xba]
@0x42d731); the first zero slot takes playerID (mov [eax],edx @0x42d743)
and raises m_bRemovedPlayerID (mov byte [esi+0xd2],1 @0x42d745, flag
byte contiguous after the 6 dwords); the found-flag bl stops the scan at
the NEXT loop head (test bl,bl @0x42d72a) -- ours `break`s out instead
(src/CMessage.cpp carries the NOTE "Original code is slightly different
but does the same thing"): DELIBERATE DEVIATION, kept.  The extra exe
iteration only re-tests bl and falls through to the same Unlock tail, so
the observable -- which slot takes the id, the flag byte, the vcall
stream, the return -- is identical; the case compares state + calls, not
the loop's exit edge.  Unlock thunk 0x7e6cf7 runs twice (explicit
@0x42d755 + inlined dtor @0x42d76a): the wrapper zeroes m_bOwned on the
first, so exactly ONE CCriticalSection::Unlock vcall fires per side
(c405e00 measured the same one-vcall shape).  Tail mov eax,1 / ret 4
(0x42d773-0x42d77b): returns TRUE unconditionally -- no FALSE arm
exists.

CSingleLock mechanics per the committed c405e00 pattern: the exe
wrappers 0x7e6cbb/0x7e6ce2/0x7e6cf7 and ours' compat CSingleLock run
NATIVE unwatched inside the traced body; the sync-object virtuals are
the only recorded calls, reached through a planted fake CCriticalSection
vtable -- exe slots +0x0c (Lock) / +0x14 (Unlock), ours +0x04/+0x08 --
both pointing at the SHARED STUB_PAGE vstubs LOCKV/UNLOCKV, so the
recorded call streams are [Lock(-1), Unlock()] on every set.  [&field_9A]
is planted with the per-image vtable (the CBaldurMessage ctor never
runs, so the vptr is fixture-owned like c405e00's critvt).

Layout (src/CMessage.h:535-537, pinned by the header's own
static_asserts): field_9A at this+0x9A, m_pRemovedPlayerID[6] at
this+0xBA, m_bRemovedPlayerID at this+0xD2.  ours-side offsets are read
live via layout.our_offsets and asserted equal to the exe literals, so
the slot/flag writes land on identical (region, offset) pairs and
final_state compares them.

Stub plan: only the two shared vstubs -- CCriticalSection::Lock
(thiscall, 1 arg, arg_masks [0,None]: receiver skipped per c405e00,
timeout compared -- both sides push -1) and ::Unlock (thiscall, 0 args,
arg_masks [0]); both default ret 1.  No other callees: the body touches
no chitin/CNetwork globals (this-only, unlike rows 0x42CFF0/0x42D600).

Sets measure the scan, not just the happy path: full-table leaves NO
store and NO flag write (exe loop cap cmp cx,6 @0x42d751 vs ours
CNETWORK_MAX_PLAYERS == 6, src/CNetwork.h:10) while still returning
TRUE -- this set arms a >6 cap on ours as a slot-6 write DIFF;
slot-index sets (first free = 0/1/2/5) measure which slot takes the id,
including the last-slot arm that proves the cap is exclusive at 6;
pid-zero measures the store-onto-zero arm (exe tests the OLD slot value
edi,edi, not the new one); flag-preset proves the flag is write-only in
this body; all-ones-pid measures the dword store width.

Expected verdict EQUAL per set: the only mapped writes are the one slot
dword and the flag byte inside the identically-laid-out this blob, the
call streams reduce to [Lock, Unlock] both sides, and the u32 return
(mov eax,1) is 1 everywhere.

Precedents: c405e00 (fake CCriticalSection vtable -> STUB_PAGE
Lock/Unlock vstubs, one-vcall-per-wrapper shape), c42cff0/c42d670
(CBaldurMessage siblings: live-offset asserts, set_arg byte-offset
discipline).
"""

import struct
from pathlib import Path

EXE_CRIT = 0x9A            # CBaldurMessage::field_9A (CCriticalSection)
EXE_SLOTS = 0xBA           # m_pRemovedPlayerID[6]
EXE_FLAG = 0xD2            # m_bRemovedPlayerID (contiguous byte)

CASE = {
    'name': 'CBaldurMessage::AddDroppedPlayer',
    'short': 'queue a dropped player id into the first free '
             'm_pRemovedPlayerID slot under field_9A',
    'exe': 0x42D6E0,
    'ours': ('map', '?AddDroppedPlayer@CBaldurMessage@@QAEHI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xE0,           # covers the flag byte at 0xD2
    'members': (),
    'field_mapped': False,
    'returns': 'u32',            # mov eax,1: full-dword TRUE
    'extra': {},
}

W = dict(pid=0x51A0, flag=0, slots=[0, 0, 0, 0, 0, 0])
SETS = {
    'empty-table':  dict(W),                                # slot 0 takes it
    'first-taken':  dict(W, slots=[0xF, 0, 0, 0, 0, 0]),    # slot 1
    'mid-gap':      dict(W, slots=[0xF, 0x10, 0, 0, 0, 0]), # slot 2
    'last-slot':    dict(W, slots=[0xFFFFFFFF] * 5 + [0]),  # slot 5
    'full-table':   dict(W, slots=[0xFFFFFFFF] * 6),  # no store, still TRUE
    'pid-zero':     dict(W, pid=0),              # store-onto-zero arm
    'flag-preset':  dict(W, flag=1),             # flag is write-only here
    'all-ones-pid': dict(W, pid=0xFFFFFFFF),     # dword store width
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    LOCKV = STUB_PAGE + 0x160
    UNLOCKV = STUB_PAGE + 0x180

    crit_off, slots_off, flag_off = EXE_CRIT, EXE_SLOTS, EXE_FLAG
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cm = layout.our_offsets(pdb, 'CBaldurMessage')
        crit_off = cm['field_9A'][0]
        slots_off = cm['m_pRemovedPlayerID'][0]
        flag_off = cm['m_bRemovedPlayerID'][0]
        assert crit_off == EXE_CRIT, 'field_9A'
        assert slots_off == EXE_SLOTS, 'm_pRemovedPlayerID'
        assert flag_off == EXE_FLAG, 'm_bRemovedPlayerID'

    this = blk_alloc(CASE['this_size'])
    critvt = blk_alloc(0x20)
    b_pid = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('playerID', b_pid, 4, 'val')])
    m.set_arg('playerID', 0, pack('<I', inp['pid']))

    # slot table + write-only flag byte (offsets asserted equal)
    for i, v in enumerate(inp['slots']):
        m.uc.mem_write(this + slots_off + 4 * i, pack('<I', v))
    m.uc.mem_write(this + flag_off, bytes([inp['flag']]))

    # fake CCriticalSection vtable (the CBaldurMessage ctor never runs):
    # per-image slots, SHARED stub targets (c405e00 pattern)
    m.uc.mem_write(this + crit_off, pack('<I', critvt))
    if side == 'orig':
        m.uc.mem_write(critvt + 0x0C, pack('<I', LOCKV))
        m.uc.mem_write(critvt + 0x14, pack('<I', UNLOCKV))
    else:
        m.uc.mem_write(critvt + 0x04, pack('<I', LOCKV))
        m.uc.mem_write(critvt + 0x08, pack('<I', UNLOCKV))

    m.add_stub({'name': 'CCriticalSection::Lock', 'kind': 'code',
                'addr': LOCKV, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 1}})
    m.add_stub({'name': 'CCriticalSection::Unlock', 'kind': 'code',
                'addr': UNLOCKV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 1}})
    return m
