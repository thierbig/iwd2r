"""0x780AD0 CUtil::Compress(BYTE*, DWORD*, const BYTE*, DWORD, int) -> int.

Differential case: runs the exe's Compress (iwd2.exe 0x780AD0) and
ours' (?Compress@CUtil@@SAHPAEPAIPBEIH@Z) over the same seeded
arguments and compares the call records, every kept write, the final
state and the return.  Sibling of c780b60 (Uncompress): same lock
trio, same stub world, no retry loop.

Body shape (exe; ours' fix this commit matches it):
  cdecl, 5 args at [E+4] dest, [E+8] destLen, [E+0xc] source,
  [E+0x10] sourceLen, [E+0x14] level.  SEH prologue (scope 0x843468),
  sub esp,0xc + push esi: steady esp = E-0x1C, the CSingleLock object
  at E-0x18.  Lock setup: push FALSE + push pObject 0x8fb8e8 (the
  exe's CSingleLock_Construct thunk 0x7e6cbb, callee-clean pop 8),
  then Lock(INFINITE) via 0x7e6ce2 (pop 4).  Worker marshalling: a
  right-to-left arg re-push dance 0x780b0c-24 builds the five zlib
  compress2 arguments (dest, destLen, source, sourceLen, level -- the
  level word re-read from [E+0x14]), call FUN_7c8830 0x780b25 (the
  exe's statically linked zlib compress2), caller-clean `add esp,0x14`
  0x780b2a.  Result: `mov esi,eax` then Unlock 0x7e6cf7 at 0x780b33
  and Unlock AGAIN at 0x780b44 (the dtor's unlock INLINED by VC6;
  ours' inlined dtor does the conditional-unlock equivalent via
  test esi,esi / je -- different codegen, same semantics), result
  `mov eax,esi` 0x780b4d.  NO retry
  loop here (unlike Uncompress 0x780bbf-c2): exactly one worker call.

  ours (src/CUtil.cpp, the fix that landed with c780b60): the same
  trio through compat CSingleLock, then

      int err = compress2(pDest, reinterpret_cast<uLongf*>(nDestSize),
                          pSrc, nSrcSize, nLevel);

  -- nDestSize passes straight through to the zlib worker (before the
  fix ours read *nDestSize into a local uLongf and wrote it back after
  the call).  The worker itself is map-resolved `_compress2`
  (zlibstatic:compress.obj).

Stub world: identical to c780b60 -- the exe's CSingleLock trio is
inline_ok stubs (per-image pObject immediate 0x8fb8e8; the second
Unlock is the inlined dtor); ours' VC7.1 build inlines CSingleLock
completely (ctor 0x814e98, Lock via call dword ptr [eax+4] 0x814eb6,
Unlock via [edx+8] 0x814eeb through the static's vtable), so the
fixture plants a raw-memory vtable whose Lock/Unlock slots are stub
targets and points ZLIB_CRITICAL_SECTION at it.  All lock calls are
excluded from the compare; the worker is a RECORDED stub on both
sides under the same name, its 'rets_writes' slot 1 performing zlib's
*destLen store at the shared fixture cell (ptr = stack_args[1]).

Kept lanes: the worker stub's *destLen store; the seeded arg cells.
The dest/source buffers are never written (worker stubbed).

Sets: 'ok-once' (Z_OK, level 6 = Z_DEFAULT_COMPRESSION, destLen cell
0x40 -> 0x2a); 'level-1' (level 1 = Z_BEST_SPEED, the CDimm caller's
value, src/CDimm.cpp:805); 'fail-passthrough' (-2 Z_MEM_ERROR: pins
the esi latch -> `mov eax,esi` 0x780b4d returning a negative code);
'empty-src' (sourceLen 0).
"""
import struct

E = 0x100FEFF8                      # entry esp: [E] ret, [E+4..E+0x14] args

CASE = {
    'name': 'CUtil::Compress',
    'short': 'Util::Compress',
    'exe': 0x780AD0,
    'ours': ('map', '?Compress@CUtil@@SAHPAEPAIPBEIH@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'extra': {
        'worker_orig': 0x7C8830,     # exe FUN_7c8830 (zlib compress2)
        'worker_ours': ('map', '_compress2'),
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
    lvl_cell = blk_alloc(4)             # 'val' cell holding level

    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0, [
        ('dest', dest, 4, 'ref'),
        ('destLen', cell, 4, 'ref'),    # pushed value = the cell address --
                                        # zlib's store lands here both sides
        ('source', src, 4, 'ref'),
        ('sourceLen', nlen_cell, 4, 'val'),
        ('level', lvl_cell, 4, 'val'),
    ])

    m.uc.mem_write(cell, struct.pack('<I', inp['seed']))
    m.uc.mem_write(src, inp['src'].ljust(0x40, b'\0'))
    m.uc.mem_write(nlen_cell, struct.pack('<I', len(inp['src'])))
    m.uc.mem_write(lvl_cell, struct.pack('<I', inp['level']))

    # the compared spine: zlib compress2 itself, one call per run
    m.add_stub({'name': 'zlib compress2', 'kind': 'code',
                'addr': addrs['worker_' + side], 'conv': 'cdecl',
                'nargs': 5, 'pop': 0,       # caller cleans (exe add esp,0x14
                                            # 0x780b2a; ours its own)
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
    'ok-once': dict(rets=[0], W=0x2A, seed=0x40, level=6,
                    src=b'\x78\x9c\x0b\xc9\xc8H\x05\x00\x06I\x02\x00'),
    'level-1': dict(rets=[0], W=0x2A, seed=0x40, level=1,
                    src=b'\x78\x9c\x0b\xc9\xc8H\x05\x00\x06I\x02\x00'),
    'fail-passthrough': dict(rets=[-2], W=0x2A, seed=0x40, level=6,
                             src=b'\x78\x9c\x0b\xc9\xc8H\x05\x00\x06I\x02\x00'),
    'empty-src': dict(rets=[0], W=0, seed=0x40, level=6, src=b''),
}
