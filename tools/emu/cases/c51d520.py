"""0x51D520 CPathSearch::CPathSearch(CPathNode** pListGrid).

exe (annotate, listing-verified): thiscall ret 0x4.  UTIL_ASSERT(pListGrid
!= NULL) 0x51d528-41 (line 0x70, cdecl nargs 4; CUtil::UtilAssert
0x780C00, noreturn); member inits m_openList=0 [+0x8 dword], m_openListLevel=0
[+0xc word], m_nOpenList=0 [+0xe word] (0x51d544-51); first-instance gate
`inc m_nInstances; cmp $1` (static 0x8DE064) 0x51d559-60.  First instance:
GetPrivateProfileIntA("Program Options", "Path Search Nodes", 32000,
g_pBaldurChitin->GetIniFileName()) 0x51d566-86 -- the chitin comes through
the object's vtable, `call *0xa0(%eax)` slot 0xA0 at 0x51d56f (ours uses the
same slot: `call *0xa0(%eax)` at 0x6b27d0); MAXNODES 0x8AE1DC clamped to
32000 outside [4000,400000], MINNODES 0x8AE1D8 = n/4, MAXNODESBACK 0x8AE1E4
= n/2, MINNODESBACK 0x8AE1E0 = n/10, m_nNodeList 0x8DE06C = min(n/2, 102400);
`call 0x7fc95b` operator new(n*30) 0x51d630-ish, then an INLINE zero loop
storing 7 dwords + 1 byte per 30-byte node; null arm sets m_nodeList
0x8DE068 = 0 and m_nNodeList 0x8DE06C = 0 (0x51d643-ish).  Tail 0x51d649-64:
m_pListGrid [+0x4], m_pathBegin [+0x10] = 0, m_nPathNodes [+0x14 word] = 0,
m_pathCurrent [+0x16] = -1 (`movw $0xffff,0x16(%edi)` at 0x51d653),
m_pathSmooth [+0x0] = 1.

FIX to ours found while building this case: ours' ctor wrote
`m_pathCurrent = 0` (dword store of 0 at +0x14, 0x6b28b9, covering both
shorts and never writing 0xffff); corrected to -1 citing exe 0x51d653.

Stub plan:
  CUtil::UtilAssert -- COMPARED, cdecl nargs 4 pop 0, noreturn,
    arg_masks [0,0,0,None] per c7bf7d0/c77efd0 (line/expr/file are source
    metadata literals; ours line 0x44 vs exe 0x70).
  CChitin::GetIniFileName -- COMPARED thiscall nargs 0 pop 0 via the fake
    vtable page (c4282c0 pattern: one zeroed 0x100 blk allocated first,
    slot 0xA0 = the stub trigger, chitin vptr = page).  Exe trigger is the
    nop padding 0x51D66A after the ctor's `ret $0x4` (never executed);
    ours' trigger is the real CBaldurChitin::GetIniFileName body.
  GetPrivateProfileIntA -- COMPARED but arg_masks [0,0,None,0]: the two
    string literals and the ini pointer live at per-binary addresses; the
    default value (arg 2) and the return drive MAXNODES.  Exe: IAT slot
    0x847310 (stdcall pop 16); ours: the compat shim
    ?GetPrivateProfileIntA@@YAIPBD0H0@Z (cdecl pop 0).
  operator new -- inline_ok on both sides: the exe asks for n*30 bytes,
    ours for n*32 (sizeof(CPathNode) 0x1E vs 0x20), so the size argument
    legitimately differs.  Exe 0x7FC95B cdecl pop 0; ours ??2@YAPAXI@Z.
    Returns a shared PRE-ZEROED 0x80000-byte block: both sides zero-fill
    it (exe 29 of every 30 bytes, ours the 8 fields of every 0x20-stride
    node -- gaps are already zero), so heap state matches.

Static lanes (m_nInstances / m_nodeList / m_nNodeList / CSearchRequest
MAXNODES/MINNODES/MAXNODESBACK/MINNODESBACK) live at per-binary image
addresses, and image-region writes stay in the write-seq but in no final
state, so the sets compare as EQUAL(state) by design (Task 124 precedent:
the write sequences differ in store granularity and order).  Since task
259 the seven statics are watched by run.py's image-globals lane and
compared byte for byte after each run (CASE['image'], below): the
first-instance sets now assert MAXNODES, MINNODES, MAXNODESBACK,
MINNODESBACK, m_nodeList and m_nNodeList, which they never did.  The
member writes themselves are the assertion: m_openList +0x8 dword,
m_openListLevel/m_nOpenList word vs dword store granularity, and the tail
m_pathCurrent word = 0xffff.  s1 exercises the second-instance skip (no
stubs fire), s2 the null-grid assert (noreturn), s3/s4/s5 the
first-instance arm with GPP 8000 (no clamp), 500000 (clamped to 32000,
m_nNodeList = 16000), and operator new returning NULL; s6 a wrapped
instance count (0xFFFF -> 0, not the first), s7 the assert with the
count at 0, s8 4000 (kept: 2000 nodes, MINNODES 1000, MAXNODESBACK 2000,
MINNODESBACK 400), s9 3999, s10 400001 and s11 -1 (each clamped to
32000), s12 4003 (the remainders: 1000, 2001, 400).  Not reachable here:
the 102400 clamp of m_nNodeList (0x51D5D9/0x51D5ED) -- 204802 and more
asks for a block of 102400 nodes, 0x190000 bytes in our layout, more
than the scratch heap has past the parking spot.
"""

import struct

CASE = {
    'name': 'CPathSearch::CPathSearch',
    'short': 'PathSearch::ctor',
    'exe': 0x51D520,
    'ours': ('map', '??0CPathSearch@@QAE@PAPAVCPathNode@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CPathSearch',
    'this_size': 0x18,
    'members': ('m_pathSmooth', 'm_pListGrid', 'm_openList',
                'm_openListLevel', 'm_nOpenList', 'm_pathBegin',
                'm_nPathNodes', 'm_pathCurrent'),
    'field_mapped': False,
    'extra': {
        'mninst_orig': 0x8DE064,
        'mninst_ours': ('map', '?m_nInstances@CPathSearch@@2FA'),
        'nodelist_orig': 0x8DE068,
        'nodelist_ours': ('map', '?m_nodeList@CPathSearch@@2PAVCPathNode@@A'),
        'nnodelist_orig': 0x8DE06C,
        'nnodelist_ours': ('map', '?m_nNodeList@CPathSearch@@2HA'),
        'maxnodes_orig': 0x8AE1DC,
        'maxnodes_ours': ('map', '?MAXNODES@CSearchRequest@@2HA'),
        'minnodes_orig': 0x8AE1D8,
        'minnodes_ours': ('map', '?MINNODES@CSearchRequest@@2HA'),
        'maxback_orig': 0x8AE1E4,
        'maxback_ours': ('map', '?MAXNODESBACK@CSearchRequest@@2HA'),
        'minback_orig': 0x8AE1E0,
        'minback_ours': ('map', '?MINNODESBACK@CSearchRequest@@2HA'),
        'gpc_orig': 0x8CF6DC,
        'gpc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'inifn_orig': 0x51D66A,
        'inifn_ours': ('map', '?GetIniFileName@CBaldurChitin@@UAEPBDXZ'),
        'gpp_orig': 0x847310,
        'gpp_ours': ('map', '?GetPrivateProfileIntA@@YAIPBD0H0@Z'),
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
    },
    'returns': 'ptr',
}

# The statics, read back after each run and compared byte for byte (run.py's
# image-globals lane).  Until task 259 the first-instance sets were
# EQUAL(state) only: the write sequences differ in store granularity and
# order (exe two word stores +0xC/+0xE, ours one dword store +0xC; exe
# MAXNODES stored raw 0x51D593 and again on the clamp 0x51D5A5), and image
# writes are in no final state, so the values of MAXNODES, MINNODES,
# MAXNODESBACK, MINNODESBACK, m_nodeList and m_nNodeList were never compared.
# Second read, listing 0x51D520-0x51D664 against the source: same -- the
# null-grid assert, the member inits, `++m_nInstances == 1` on a word
# (0x51D54F-0x51D561), GetIniFileName through the chitin's slot 0xA0,
# GetPrivateProfileIntA, MAXNODES clamped to 32000 when signed-less than
# 4000 (0x51D58D/0x51D599) or signed-greater than 400000 (0x51D59B/0x51D5A1),
# MINNODES = n/4, MAXNODESBACK = n/2, MINNODESBACK = n/10 (0x51D5AE-0x51D5E5),
# m_nNodeList = min(n/2, 102400) (0x51D5D9), new(n*30), the zero loop (7
# dwords + 1 byte per 30-byte node, 0x51D618-0x51D633, skipped for 0 nodes),
# the null arm zeroing m_nodeList and m_nNodeList, the tail.  Not compared:
# the zero loop's byte coverage (exe 8 stores per 30-byte node at 0x51D62F
# `add ecx,0x1e`, byte +0x1D of a node left alone; ours the CPathNode ctor
# 0x42197C, 9 stores per 0x20-byte node at 0x6ED2DF `add edi,0x20`):
# sizeof(CPathNode) differs, the block comes back zeroed on both sides, and
# the new[] size argument is inline_ok.  BLOCKED-LAYOUT.
# (the ours specs reuse the 'extra' entries above: the same symbols)
_X = CASE['extra']
CASE['image'] = [
    {'name': 'm_nInstances', 'orig': _X['mninst_orig'], 'ours': _X['mninst_ours'], 'size': 2},
    {'name': 'm_nodeList', 'orig': _X['nodelist_orig'], 'ours': _X['nodelist_ours'], 'size': 4},
    {'name': 'm_nNodeList', 'orig': _X['nnodelist_orig'], 'ours': _X['nnodelist_ours'], 'size': 4},
    {'name': 'MAXNODES', 'orig': _X['maxnodes_orig'], 'ours': _X['maxnodes_ours'], 'size': 4},
    {'name': 'MINNODES', 'orig': _X['minnodes_orig'], 'ours': _X['minnodes_ours'], 'size': 4},
    {'name': 'MAXNODESBACK', 'orig': _X['maxback_orig'], 'ours': _X['maxback_ours'], 'size': 4},
    {'name': 'MINNODESBACK', 'orig': _X['minback_orig'], 'ours': _X['minback_ours'], 'size': 4},
]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, HEAP_LO, HEAP_SZ, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    first = bool(inp.get('first'))
    grid = blk_alloc(0x40)
    vt = blk_alloc(0x100)
    chitin = blk_alloc(0x10)
    ini = blk_alloc(0x20)
    # the node array is far bigger than the 64KB block area: park it in the
    # 1MB scratch heap (already zero on a fresh uc), past the bump cursor
    # (c5ccd30 pattern).  Worst case s4: ours 16000*32 = 0x7D000 bytes ->
    # HEAP_LO+0x80000+0x7D000 < HEAP_LO+0x100000.
    arrblk = HEAP_LO + 0x80000 if first else 0
    assert not first or arrblk + 0x7D000 <= HEAP_LO + HEAP_SZ

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pListGrid', blk_alloc(4), 4, 'val')])
    m.set_arg('pListGrid', 0, struct.pack('<I', inp.get('grid', grid)))

    # fake CChitin: vptr -> vtable page whose slot 0xA0 is the stub trigger
    m.uc.mem_write(vt + 0xA0, struct.pack('<I', addrs['inifn_' + side]))
    m.uc.mem_write(chitin, struct.pack('<I', vt))
    m.uc.mem_write(ini, b'icewind2.ini\x00')
    m.uc.mem_write(addrs['gpc_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['mninst_' + side],
                   struct.pack('<H', inp.get('inst', 1) & 0xFFFF))

    if inp.get('asserting'):
        m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                    'addr': addrs['assert_' + side], 'conv': 'cdecl',
                    'nargs': 4, 'pop': 0, 'noreturn': True,
                    'arg_masks': [0, 0, 0, None]})
        return m

    if first:
        m.add_stub({'name': 'CChitin::GetIniFileName', 'kind': 'code',
                    'addr': addrs['inifn_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': ini}})
        m.add_stub({'name': 'GetPrivateProfileIntA',
                    'kind': 'iat' if side == 'orig' else 'code',
                    'addr': addrs['gpp_' + side],
                    'conv': 'stdcall' if side == 'orig' else 'cdecl',
                    'nargs': 4,
                    'pop': 16 if side == 'orig' else 0,
                    'arg_masks': [0, 0, None, 0],
                    'default': {'ret': inp.get('gpp', 0)}})
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0 if inp.get('newnull') else arrblk}})
    return m


SETS = {
    # second instance: only the member inits + m_nInstances++ run
    's1-second-instance-skip': dict(inst=5),
    # null grid -> UTIL_ASSERT noreturn on both sides
    's2-assert-null-grid': dict(inst=5, grid=0, asserting=1),
    # first instance: GPP 8000 inside [4000,400000] -> MAXNODES=8000,
    # m_nNodeList = 4000
    's3-first-noclamp-8000': dict(inst=0, gpp=8000, first=1),
    # first instance: GPP 500000 -> clamped to 32000, m_nNodeList = 16000
    's4-first-clamp-500000': dict(inst=0, gpp=500000, first=1),
    # first instance: operator new returns NULL -> m_nodeList/m_nNodeList 0
    's5-first-newnull': dict(inst=0, gpp=8000, first=1, newnull=1),
    # 0xFFFF + 1 wraps to 0 on the word: not the first instance
    's6-second-instance-wrap': dict(inst=0xFFFF),
    # first instance with the count at 0: the assert fires before the count
    's7-assert-null-grid-first': dict(inst=0, grid=0, asserting=1),
    # both edges of the clamp, not clamped: 2000 nodes, MINNODES 1000,
    # MAXNODESBACK 2000, MINNODESBACK 400
    's8-first-edge-4000': dict(inst=0, gpp=4000, first=1),
    # one below the low edge: clamped to 32000 (0x51D599 jl taken)
    's9-first-lowclamp-3999': dict(inst=0, gpp=3999, first=1),
    # one above the high edge: clamped to 32000 (0x51D5A1 jle not taken)
    's10-first-highclamp-400001': dict(inst=0, gpp=400001, first=1),
    # signed: -1 is less than 4000 for the exe (jl) and for ours
    's11-first-negative-1': dict(inst=0, gpp=-1, first=1),
    # the divisions' remainders: 4003 -> 1000, 2001, 400
    's12-first-remainder-4003': dict(inst=0, gpp=4003, first=1),
}
