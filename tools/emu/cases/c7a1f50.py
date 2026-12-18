"""Case 0x7A1F50 -- CNetworkWindow::AddToIncomingQueue(DWORD idFrom,
DWORD idTo, BYTE* pData, DWORD dwDataSize).

exe: `ret 0x10`, this+0x2E = m_lQueueIncomingMessages (CPtrList,
src/CNetwork.h:97-98 static_assert).  Gates (statics verified in raw
.data: [0x85E68C]=0x10 min size, [0x85E698]=0xA JM offset,
[0x85E69C]=2 JM len, [0x85E6A0]=2 chunk-offset addend; JM static
CString object 0x8FB9D0, m_pchData deref + 2-byte repe cmpsb
0x7a1f88; ours' compiler inlines the same compare as a WORD cmp
through the CString object at 0xEEC174, 0x6ac039-0x6ac046):

  gate1  0x7a1f60 dwDataSize < 0x10 -> else arm 0x7a20b7.
  gate2  WORD at pData+0xA != JM[0..1] -> else arm 0x7a20bd.
  gate3  0x7a1fba chunk0 = (pData[0xE]<<8)+pData[0xF]+0x10;
         dwDataSize <= chunk0 -> else arm 0x7a20c1.
  loop   per chunk 0x7a1fe1: chunkN = (pData[off+0xE]<<8)+
         pData[off+0xF]+0x10; chunk > remaining -> break to the SHARED
         epilogue 0x7a20eb (pData LEAKED, no delete -- ours
         src/CNetwork.cpp:160 `break` matches); else new BYTE[chunk]
         0x7a2013, NULL -> UTIL_ASSERT 0x7a2094 ("FALSE" 0x8a636c,
         ChNetwork.cpp 0x8ba6a8, line 0x158), inlined rep
         movsd/movsb copy 0x7a2024, new QUEUEENTRY 0x7a203f (0x10),
         fields {idFrom,idTo,pChunkData,chunk} (exe reuses the dead
         dwDataSize arg slot at entry_esp+0x10 to spill pChunkData,
         0x7a201c/0x7a204e), AddTail 0x7a206a, dwOffset += chunk;
         remaining == 0 -> `delete pData` 0x7a2082 -> ret (ours
         0x6ac0e8 `push 1; push edi` = sized scalar ??3, flag masked);
         else arm 0x7a20c1: one entry {idFrom,idTo,pData,dwDataSize},
         NO delete.

Stub contract (both sides unless noted):
  operator new   exe 0x7FC95B (one global, all three sites), ours
    ??_U@YAPAXI@Z (BYTE[] chunk, ILT 0x40C536) AND ??2@YAPAXI@Z
    (QUEUEENTRY, ILT 0x40864D) -- all named operator_new, action
    bump_new (c428ad0 rule); shared arena base + identical allocation
    order give identical heap addresses, so entry pChunkData fields
    and copy destinations compare.  failalloc set rets [0] ->
    UtilAssert.
  operator delete  exe 0x7FC984 (1 arg), ours ??3@YAXPAXI@Z (2 args,
    (pData,1) at 0x6ac0e8) -- nargs 2 + arg_masks [None,0] makes both
    records (ptr, 0) (c7a2590 rule); action free.
  CUtil::UtilAssert 0x780C00 / ?UtilAssert@CUtil@@SAXHPBD00@Z
    noreturn, all four args masked (exe line 0x158 vs ours' __LINE__
    0xBE at 0x6ac135).
  AddTail  0x7FBE4E / ?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z
    0x8FDDC0 -- THE FIXTURE WAIVER.  The exe runs real MFC Plex-pool
    CPtrList (AddTail -> NewNode 0x7FB2C1 -> CPlex::Create 0x7FB7A8,
    124-byte blocks, head/tail/count at this+0x32/0x36/0x3A); ours'
    compat CPtrList (iwd2r_compat/mfc_list.h) news 12-byte nodes
    directly (head/tail/count at +0x2E/0x32/0x36) -- a deliberate
    representation shim, so the container-internal write streams are
    structurally different and no field_map can reconcile extra vs
    missing writes.  Both AddTails are stubbed with NO action; the
    call records stay COMPARABLE (not inline_ok) so every set still
    proves the queue received the right entry pointer in the right
    order (this+0x2E, entry) -- only the container's internal
    representation is excluded, the same representation-exclusion
    class as the runner's built-in string lane.  NOT an ours bug; no
    code change.
  memcpy  ours-only, kind code at the _memcpy import thunk (map
    symbol, 0xBC5225; the direct call at 0x6ac08c passes through it),
    action copy, inline_ok: the exe inlines the copy as rep
    movsd/movsb (0x7a2024-0x7a203d) so it records no call, while ours
    calls the CRT; the copy action records the same 4-byte-granularity
    writes the exe's movsd stream makes -- every set's chunk size is
    4-divisible so the movsb tails are empty and the write shapes
    match exactly.

Plants (identical bytes both sides): the JM static CString object
(0x8FB9D0 / 0xEEC174 -- runtime-initialized `static const CString JM`,
zero in the raw image) -> blk_alloc'd "JM\\0\\0" via its m_pchData
deref.  Set inputs drive idFrom/idTo/pData/dwDataSize and the buffer
bytes (JM at [0xA], chunk-size bytes at [0xE..0xF] and the wrap
offsets [0x1E..0x1F] / [0x22..0x23]).

Expected verdict: EQUAL per set; exact drives two chunks + the delete,
leak breaks at the shared epilogue (no delete), failalloc terminates
at UtilAssert on both sides.  returns 'void'.
"""
import struct

CASE = {
    'name': 'CNetworkWindow::AddToIncomingQueue',
    'short': 'JM chunked queue path, leak break, alloc-fail assert; '
             'AddTail representation stub (compat shim waiver)',
    'exe': 0x7A1F50,
    'ours': ('map', '?AddToIncomingQueue@CNetworkWindow@@QAEXIIPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetworkWindow',
    'this_size': 0x88,
    'members': (),
    'field_mapped': False,
    'extra': {
        'nw_orig': 0x7FC95B,
        'nw1_ours': ('map', '??_U@YAPAXI@Z'),
        'nw2_ours': ('map', '??2@YAPAXI@Z'),
        'dl_orig': 0x7FC984, 'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'atl_orig': 0x7FBE4E,
        'atl_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'jm_orig': 0x8FB9D0,
        'jm_ours': ('map', '?JM@CNetwork@@2VCString@@B'),
        'mcpy_ours': ('map', '_memcpy'),
    },
    'image': [],
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    ours = side == 'ours'

    def a(key):
        return addrs[key + '_ours'] if ours else addrs[key + '_orig']

    jmstr = blk_alloc(4)
    buf = blk_alloc(inp['size'] + 8)
    data = bytearray((i * 7 + 3) & 0xFF for i in range(inp['size'] + 8))
    jm = bytes(inp.get('jm', b'JM'))
    data[0xA:0xA + len(jm)] = jm
    for off, key in ((0x0E, 'c0h'), (0x0F, 'c0l'), (0x1E, 'c1h'),
                     (0x1F, 'c1l'), (0x22, 'c2h'), (0x23, 'c2l'),
                     (0x2E, 'c3h'), (0x2F, 'c3l')):
        if off < len(data):
            data[off] = inp.get(key, 0xFF if off in (0x22, 0x23) else 0)

    m = Machine(side, pe, addrs[side], CASE['convention'], this,
                CASE['this_size'],
                [('idFrom', blk_alloc(4), 4, 'val'),
                 ('idTo', blk_alloc(4), 4, 'val'),
                 ('pData', blk_alloc(4), 4, 'val'),
                 ('dwSize', blk_alloc(4), 4, 'val')])
    m.set_arg('idFrom', 0, struct.pack('<I', inp['idfrom']))
    m.set_arg('idTo', 0, struct.pack('<I', inp['idto']))
    m.set_arg('pData', 0, struct.pack('<I', buf))
    m.set_arg('dwSize', 0, struct.pack('<I', inp['size']))
    m.uc.mem_write(buf, bytes(data))
    m.uc.mem_write(jmstr, jm + b'\x00' * (4 - len(jm)))
    m.uc.mem_write(a('jm'), struct.pack('<I', jmstr))

    new_rets = [0] if inp.get('failalloc') else None
    for nkey in (('nw1', 'nw2') if ours else ('nw',)):
        spec = {'name': 'operator_new', 'kind': 'code', 'addr': a(nkey),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'bump_new'}
        if new_rets:
            spec['rets'] = new_rets
        m.add_stub(spec)
    m.add_stub({'name': 'operator_delete', 'kind': 'code', 'addr': a('dl'),
                'conv': 'cdecl', 'nargs': 2, 'pop': 0, 'action': 'free',
                'arg_masks': [None, 0]})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code', 'addr': a('ua'),
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'noreturn': True})
    # AddTail: representation waiver (see docstring) -- no action; the
    # call record itself stays in the compared stream.
    m.add_stub({'name': 'AddTail', 'kind': 'code', 'addr': a('atl'),
                'conv': 'thiscall', 'nargs': 2, 'pop': 4})
    if ours:
        # ours calls the CRT through the _memcpy import thunk (kind code:
        # hook at the thunk's first byte; the exe inlines the same copy,
        # hence inline_ok -- see docstring)
        m.add_stub({'name': 'memcpy', 'kind': 'code', 'addr': a('mcpy'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    'small': dict(size=5, idfrom=0x11, idto=0x22),
    'boundary': dict(size=0x10, idfrom=0x33, idto=0x44, jm=b'AB'),
    'jmfail': dict(size=0x20, idfrom=0x55, idto=0x66, jm=b'AB'),
    'oversize': dict(size=0x20, idfrom=0x77, idto=0x88, c0l=0xFF),
    'oversize-equal': dict(size=0x20, idfrom=0x99, idto=0xAA, c0l=0x10),
    'exact': dict(size=0x20, idfrom=0xBB, idto=0xCC),
    'leak': dict(size=0x30, idfrom=0xDD, idto=0xEE, c0l=4),
    'failalloc': dict(size=0x20, idfrom=0xFF, idto=0x101, failalloc=1),
    # EXPOSING set for the fixed-low-byte bug (src/CNetwork.cpp:180 read
    # pData[0xF] instead of pData[dwOffset+0xF]; exe 0x7a1ff8 lea
    # ecx,[esi+ebx] + 0x7a2002 mov bl,[ecx+1] = pData[dwOffset+0xF]):
    # chunk0=0x20 ([0xE]=0,[0xF]=0x10), then chunk1 bytes at [0x2E]=0,
    # [0x2F]=0x20 -> exe chunk1=0x30==remaining -> completes + delete;
    # the fixed-0xF reader computes chunk1=0x10+0x10=0x20, short-copies,
    # then reads garbage chunk bytes at [0x4E..0x4F] -> break + leak.
    # (c3h/c3l = the [0x2E]/[0x2F] slots, chunk bytes for dwOffset=0x20.)
    'lowbyte': dict(size=0x50, idfrom=0x1234, idto=0x5678,
                    c0h=0, c0l=0x10, c3h=0, c3l=0x20),
}
