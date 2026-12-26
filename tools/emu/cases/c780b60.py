"""0x780B60 CUtil::Uncompress(BYTE*, DWORD*, const BYTE*, DWORD) -> int.

Differential case: runs the exe's Uncompress (iwd2.exe 0x780B60) and
ours' (?Uncompress@CUtil@@SAHPAEPAIPBEI@Z) over the same seeded
arguments and compares the call records, every kept write, the final
state and the return.

Body shape (exe; ours' fix this commit matches it):
  cdecl, 4 args at [E+4] dest, [E+8] destLen, [E+0xc] source, [E+0x10]
  sourceLen.  SEH prologue, sub esp,0xc, push ebx/ebp/esi/edi: steady
  esp = E-0x28, the CSingleLock object at E-0x18.  `xor edi,edi`
  0x780b7c is the attempt counter.  Lock setup: push FALSE 0x780b82 +
  push pObject 0x780b83 (the exe's CSingleLock_Construct thunk 0x7e6cbb,
  callee-clean pop 8), then Lock(INFINITE) push -1 / call 0x7e6ce2
  (pop 4).  Worker loop head 0x780ba4: ebx=[esp+0x38] (sourceLen) and
  ebp=[esp+0x34] (source) hoisted once 0x780b9c-a0, eax=[esp+0x30]
  (destLen) and ecx=[esp+0x2c] (dest) re-read per attempt, four pushes
  right-to-left, call FUN_7c88e0 0x780bb0 (the exe's statically linked
  zlib uncompress), caller-clean `add esp,0x10` 0x780bb5.  Retry:
  `mov esi,eax` 0x780bb8, `inc edi` 0x780bba, `test esi,esi; je
  0x780bc4` 0x780bbb-d (success exit), `cmp edi,3; jb 0x780ba4`
  0x780bbf-c2 -- at most three attempts with the same arguments, the
  lock held throughout.  Teardown: Unlock 0x7e6cf7 twice (0x780bc8
  explicit, 0x780bd9 the dtor's unlock INLINED by VC6; ours instead
  makes a real call to ??1CSingleLock@@QAE@XZ whose `if (m_locked)
  Unlock()` performs the same second unlock -- different codegen, same
  semantics), result `mov eax,esi` 0x780be2.

  ours (src/CUtil.cpp, this task's fix): the same trio through compat
  CSingleLock, then

      int err;
      int attempts = 0;
      do {
          err = uncompress(dest, reinterpret_cast<uLongf*>(destLen),
                           source, sourceLen);
          ++attempts;
      } while (err != 0 && attempts < 3);

  -- destLen passes straight through to the zlib worker (before the
  fix ours read *destLen into a local uLongf and wrote it back after
  the call, and never retried; exe 0x780bba-c2 pins the retry).  The
  worker itself is map-resolved `_uncompress` (zlibstatic:uncompr.obj).

Stub world: the lock paths differ in codegen and are kept out of the
compare entirely.  The exe calls CSingleLock_Construct/Lock/Unlock
through the trio thunks (its Construct pObject argument is the
per-image immediate 0x8fb8e8, unnormalizable; its second Unlock is the
dtor's, inlined by VC6), so all three are inline_ok stubs.  Ours'
VC7.1 build inlines CSingleLock COMPLETELY into the caller: the ctor
stores m_pObject (ours' Compress 0x814e98), Lock/Unlock dispatch
VIRTUALLY through the static's vtable pointer (mov eax,
[ZLIB_CRITICAL_SECTION] 0x814ea3 / call dword ptr [eax+4] 0x814eb6,
Unlock [eax+8] 0x814eeb) -- there is no CSingleLock call to stub.
The fixture plants a vtable in raw fixture memory whose Lock/Unlock
slots are stub targets (the stubs intercept at EIP; the real
CCriticalSection body with its heap recursive_mutex never runs),
points ZLIB_CRITICAL_SECTION at it, and returns 0 from Lock so ours'
inlined dtor (test esi,esi / je) skips its Unlock exactly like the
exe's stubbed Lock(0) does.  All lock calls inline_ok on both sides;
the compare rides on the worker call alone.  The worker is a RECORDED
stub on both sides under the same name: 'rets' carries the per-set
return schedule (exhausting to 0) and 'rets_writes' slot 1 performs
zlib's *destLen store -- ptr = stack_args[1], and after the fix BOTH
sides pass the very same fixture cell, so each attempt's write lands
at one address with one recorded size on each side.

Kept lanes: the worker stub's *destLen stores (per attempt, same value
both sides); the seeded arg cells.  The dest/source buffers are never
written (worker stubbed).  Callee-frame writes (EH statevars, the lock
object, err/attempts spills) drop on both sides.

Sets: 'ok-once' (Z_OK first call: one attempt, destLen cell 0x40 ->
0x2a); 'retry-then-ok' (-3 Z_DATA_ERROR twice then 0: the loop head
0x780ba4 runs three times, ret 0); 'retry-exhaust' (-5 three times:
`cmp edi,3; jb` falls through, ret -5 -- pins the attempts<3 exit);
'empty-src' (sourceLen 0, one call, zero-length marshalling).
"""
import struct

E = 0x100FEFF8                      # entry esp: [E] ret, [E+4..E+0x10] args

CASE = {
    'name': 'CUtil::Uncompress',
    'short': 'Util::Uncompress',
    'exe': 0x780B60,
    'ours': ('map', '?Uncompress@CUtil@@SAHPAEPAIPBEI@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'extra': {
        'worker_orig': 0x7C88E0,     # exe FUN_7c88e0 (zlib uncompress)
        'worker_ours': ('map', '_uncompress'),
        'ctor_orig': 0x7E6CBB,       # CSingleLock ctor thunk
        'lock_orig': 0x7E6CE2,       # CSingleLock::Lock(INFINITE)
        'unlock_orig': 0x7E6CF7,     # CSingleLock::Unlock (both call sites)
        'lockstatic_ours':
            ('map', '?ZLIB_CRITICAL_SECTION@CUtil@@2VCCriticalSection@@A'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    dest = blk_alloc(0x100)             # pDest buffer (the stubbed worker
                                        # never fills it)
    cell = blk_alloc(4)                 # the *destLen object
    src = blk_alloc(0x40)
    nlen_cell = blk_alloc(4)            # 'val' cell holding sourceLen

    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0, [
        ('dest', dest, 4, 'ref'),       # pushed value = the buffer address
        ('destLen', cell, 4, 'ref'),    # pushed value = the cell address --
                                        # each attempt's zlib store lands
                                        # here on both sides
        ('source', src, 4, 'ref'),
        ('sourceLen', nlen_cell, 4, 'val'),
    ])

    m.uc.mem_write(cell, struct.pack('<I', inp['seed']))
    m.uc.mem_write(src, inp['src'].ljust(0x40, b'\0'))
    m.uc.mem_write(nlen_cell, struct.pack('<I', len(inp['src'])))

    # the compared spine: zlib uncompress itself, scheduled per set
    m.add_stub({'name': 'zlib uncompress', 'kind': 'code',
                'addr': addrs['worker_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0,       # caller cleans (exe add esp,0x10
                                            # 0x780bb5; ours its own)
                'rets': list(inp['rets']),
                'rets_writes': [[(1, [inp['W']])] for _ in inp['rets']]})
    for nm, key, nargs, pop in (
            ('CSingleLock::ctor', 'ctor', 2, 8),
            ('CSingleLock::Lock', 'lock', 1, 4),
            ('CSingleLock::Unlock', 'unlock', 0, 0)):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[key + '_orig'], 'conv': 'thiscall',
                    'nargs': nargs, 'pop': pop,
                    'inline_ok': True, 'default': {'ret': 0}})
    if side == 'ours':
        # ours' inlined CSingleLock dispatches Lock/Unlock virtually
        # through the static's vtable pointer; route those slots at a
        # fixture vtable into raw fixture memory the stubs intercept.
        vt = blk_alloc(12)
        lock_stub = blk_alloc(4)
        unlock_stub = blk_alloc(4)
        m.uc.mem_write(vt, struct.pack('<III', 0, lock_stub, unlock_stub))
        m.uc.mem_write(addrs['lockstatic_ours'], struct.pack('<I', vt))
        m.add_stub({'name': 'CCriticalSection::Lock', 'kind': 'code',
                    'addr': lock_stub, 'conv': 'thiscall', 'nargs': 1,
                    'pop': 4, 'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'CCriticalSection::Unlock', 'kind': 'code',
                    'addr': unlock_stub, 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'inline_ok': True, 'default': {'ret': 0}})
    return m


SETS = {
    'ok-once': dict(rets=[0], W=0x2A, seed=0x40,
                    src=b'\x78\x9c\x0b\xc9\xc8H\x05\x00\x06I\x02\x00'),
    'retry-then-ok': dict(rets=[-3, -3, 0], W=0x2A, seed=0x40,
                          src=b'\x78\x9c\x0b\xc9\xc8H\x05\x00\x06I\x02\x00'),
    'retry-exhaust': dict(rets=[-5, -5, -5], W=0x2A, seed=0x40,
                          src=b'\x78\x9c\x0b\xc9\xc8H\x05\x00\x06I\x02\x00'),
    'empty-src': dict(rets=[0], W=0, seed=0x40, src=b''),
}
