"""Emulate CResCell::ResRefChange (exe 0x77F860, 220 bytes) against ours.

exe shape (iwd2.exe; SEH frame 0x8432c8 pushed at entry, fs:[0] restored
at exit):
  0x77F87E  cmp dword [esi+0x7E], 0    ; m_bCacheHeader -> je exit 0x77F92B
  0x77F887  CSingleLock ctor 0x7e6cbb(&[esi+0x20], FALSE)
  0x77F89F  CSingleLock::Lock 0x7e6ce2, stack arg -1 (INFINITE)
  0x77F8A4  cmp dword [esi+0x7A], 0    ; !m_bParsing; nonzero falls into
            UtilAssert 0x780c00 (line 0xb1e, 0x77F8A9-0x77F8BE) --
            assert arm NOT driven (m_bParsing is 0 in every set; an
            unstubbed UtilAssert would abort the emu)
  0x77F8C1  m_pFrames [esi+0x5C]:      guard -> operator delete 0x7fc984
                                       -> NULL store
  0x77F8D4  m_pSequences [esi+0x60]:   same
  0x77F8E7  m_pFrameList [esi+0x64]:   same
  0x77F8FA  mov word [esi+0x68], 0     ; m_nFrameListSize = 0 is
            UNCONDITIONAL and lands BEFORE the copy guard, then
            m_pBamHeaderCopy [esi+0x58]: guard -> delete -> NULL store
  0x77F911  CSingleLock::Unlock 0x7e6cf7 (explicit)
  0x77F926  Unlock again -- CSingleLock dtor call, unconditional
  0x77F92B  SEH restore, pop edi/esi, ret

ours (?ResRefChange@CResCell@@QAEXXZ, map-resolved; 0x6edb00 in the
current build): same structure, same delete order, same unconditional
size store.  CSingleLock is INLINED: Lock = virtual dispatch through
the crit vtable slot +4, Unlock = slot +8 -- the fake crit vtable
seeded at this+0x20 carries ours' CCriticalSection::Lock/Unlock
entries; the exe side never derefs its crit (its CSingleLock methods
are stubbed) but gets the same seed for state symmetry (c77ff50
precedent, same base layout: crit at 0x20 on both sides).

KNOWN COMPILER DIVERGENCE, absorbed not hidden: the exe unlocks TWICE
(explicit + CSingleLock dtor), ours ONCE (explicit, guarded by
m_bLocked; the dtor-inlined arm is dead after the flag clear --
c77ff50 precedent).  Lock is stubbed rets [1] on BOTH sides so ours'
one Unlock runs, and BOTH sides' Unlocks are inline_ok, so the
compared sequence is [ctor(exe-only, inline_ok), Lock, delete...] on
each side; a second leave on an already-unlocked crit is a no-op in
both runtimes.

Deletes: exe 0x7fc984 void operator delete(void*) plain cdecl; ours
??3@YAXPAXI@Z sized (void*, size_t) cdecl -- same semantic, ours'
extra size push is dead CRT plumbing, so ours' stub is declared
nargs 1 and the cdecl caller cleans its own 8 bytes either way;
arg_masks [0] zeroes the pointer in the record (c77ff50 precedent).

Layout: ours' CResCell is exe-equal here (c77f520 probe + this
disassembly: crit 0x20, m_pBamHeaderCopy 0x58, m_pFrames 0x5C,
m_pSequences 0x60, m_pFrameList 0x64, m_nFrameListSize WORD 0x68,
m_bParsing 0x7A, m_bCacheHeader byte 0x7E); ours' seeds resolve live
through layout.our_offsets, the exe side uses these constants.
m_bCacheHeader is seeded as ONE byte (the exe's dword test at 0x7E
then reads 0x7E..0x81, whose upper bytes are the fresh cvt block's
zeroed head -- identical bump order both sides, so the dword value is
deterministic).

Sets: cold (m_bCacheHeader=0 -> whole body skipped, nothing written),
all-live (four deletes + four NULL stores + size store + lock/unlock),
each pointer NULL singly (its guard skips the delete), and all-NULL
(no deletes at all; size store + lock/unlock still fire).  The four
pre-blocks and m_nFrameListSize=7 preseed make every store and every
delete record a visible state delta, never 0 -> 0.
"""

from pathlib import Path
from struct import pack

CASE = {
    'name': 'CResCell::ResRefChange',
    'short': 'cacheHeader: lock crit@+0x20, assert !parsing, delete '
             'frames/seqs/framelist/copy + NULL stores, size=0, unlock',
    'exe': 0x77F860,
    'ours': ('map', '?ResRefChange@CResCell@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResCell',
    'this_size': 0x80,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {'cslock_orig': 0x7E6CBB,       # CSingleLock ctor
              'lock_orig': 0x7E6CE2,         # CSingleLock::Lock(-1)
              'unlock_orig': 0x7E6CF7,       # CSingleLock::Unlock
              'opdel_orig': 0x7FC984,        # operator delete(void*)
              'lock_ours': ('map', '?Lock@CCriticalSection@@UAEHI@Z'),
              'unlock_ours': ('map', '?Unlock@CCriticalSection@@UAEHXZ'),
              'opdel_ours': ['??_V@YAXPAX@Z'],
              'sdel_ours': ['??3@YAXPAXI@Z']},
    'returns': 'void',
}

# fixture keys:
#   cache                m_bCacheHeader seed (0 = cold, whole body skipped)
#   pf/pseq/pfl/pcopy    0 = NULL out that member (guard skips its delete)
#   fnl                  m_nFrameListSize preseed (WORD; stored back as 0)
SET_ = dict(fnl=7)
SETS = {
    's1_cold':        dict(cache=0, pf=1, pseq=1, pfl=1, pcopy=1, **SET_),
    's2_all_live':    dict(cache=1, pf=1, pseq=1, pfl=1, pcopy=1, **SET_),
    's3_null_frames': dict(cache=1, pf=0, pseq=1, pfl=1, pcopy=1, **SET_),
    's4_null_seqs':   dict(cache=1, pf=1, pseq=0, pfl=1, pcopy=1, **SET_),
    's5_null_flist':  dict(cache=1, pf=1, pseq=1, pfl=0, pcopy=1, **SET_),
    's6_null_copy':   dict(cache=1, pf=1, pseq=1, pfl=1, pcopy=0, **SET_),
    's7_all_null':    dict(cache=1, pf=0, pseq=0, pfl=0, pcopy=0, **SET_),
}

_EXE_OFFS = {'pcrit': 0x20, 'pcopy': 0x58, 'pframes': 0x5C,
             'pseqs': 0x60, 'pflist': 0x64, 'nfl': 0x68,
             'parsing': 0x7A, 'cache': 0x7E}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cc = layout.our_offsets(pdb, 'CResCell')
        offs = {'pcopy': cc['m_pBamHeaderCopy'][0],
                'pframes': cc['m_pFrames'][0],
                'pseqs': cc['m_pSequences'][0],
                'pflist': cc['m_pFrameList'][0],
                'nfl': cc['m_nFrameListSize'][0],
                'parsing': cc['m_bParsing'][0],
                'cache': cc['m_bCacheHeader'][0]}
    else:
        offs = {k: v for k, v in _EXE_OFFS.items() if k != 'pcrit'}

    vm = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))

    # fake crit vtable (slots +4 Lock / +8 Unlock) + four pre-blocks the
    # live arms delete; identical bump order keeps addresses equal
    cvt = blk_alloc(0x20)
    cblocks = {nm: blk_alloc(0x18)
               for nm in ('copy', 'frames', 'seqs', 'flist')}

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                [])

    # crit vtable pointer at this+0x20 on BOTH sides (ours dispatches
    # Lock/Unlock through it; exe never derefs its crit)
    if side == 'orig':
        m.uc.mem_write(cvt + 4, pack('<I', addrs['lock_orig']))
        m.uc.mem_write(cvt + 8, pack('<I', addrs['unlock_orig']))
    else:
        m.uc.mem_write(cvt + 4, pack('<I', addrs['lock_ours']))
        m.uc.mem_write(cvt + 8, pack('<I', addrs['unlock_ours']))
    # crit at 0x20 on BOTH sides (exe-equal, c77ff50 precedent -- pinned
    # as a shared constant, not per-side data)
    m.set_this(0x20, pack('<I', cvt))

    m.uc.mem_write(vm + offs['cache'], pack('<B', inp['cache']))
    m.uc.mem_write(vm + offs['pframes'],
                   pack('<I', cblocks['frames'] if inp['pf'] else 0))
    m.uc.mem_write(vm + offs['pseqs'],
                   pack('<I', cblocks['seqs'] if inp['pseq'] else 0))
    m.uc.mem_write(vm + offs['pflist'],
                   pack('<I', cblocks['flist'] if inp['pfl'] else 0))
    m.uc.mem_write(vm + offs['pcopy'],
                   pack('<I', cblocks['copy'] if inp['pcopy'] else 0))
    m.uc.mem_write(vm + offs['nfl'], pack('<H', inp['fnl']))

    # -- compared on both sides (same names) --
    # operator delete: exe 0x7fc984 plain cdecl 1-arg; ours
    # ??3@YAXPAXI@Z sized (void*, size_t) cdecl, stubbed nargs 1 --
    # the size slot is never read and the cdecl caller cleans its own
    # 8 bytes either way; arg_masks [0] zeroes the pointer in the record.
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['opdel_orig'] if side == 'orig'
                else addrs['opdel_ours'][0],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'action': 'free', 'arg_masks': [0]})
    if side == 'ours':
        # the header copy is one struct, a scalar delete
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['sdel_ours'][0],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'action': 'free', 'arg_masks': [0]})
    # CSingleLock::Lock -- exe direct call 0x7e6ce2, ours via crit
    # vtable slot +4.  rets [1] BOTH sides: Lock(TRUE) succeeds in both
    # runtimes; without 'rets' the stub's recorded ret defaults to 0.
    m.add_stub({'name': 'CSingleLock::Lock', 'kind': 'code',
                'addr': addrs['lock_' + ('orig' if side == 'orig'
                                         else 'ours')],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 1], 'rets': [1]})
    # CSingleLock::Unlock -- inline_ok BOTH sides (exe twice: explicit +
    # dtor; ours once: the dtor-inlined arm is dead after m_bLocked
    # clears)
    m.add_stub({'name': 'CSingleLock::Unlock', 'kind': 'code',
                'addr': addrs['unlock_' + ('orig' if side == 'orig'
                                           else 'ours')],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'inline_ok': True})
    if side == 'orig':
        # exe-only: CSingleLock ctor (ours inlines the construction)
        m.add_stub({'name': 'CSingleLock::CSingleLock', 'kind': 'code',
                    'addr': addrs['cslock_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True})
    return m
