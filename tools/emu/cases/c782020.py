"""0x782020 CDimm::~CDimm(void) -- member-dtor order + the key-table free.

exe body (0x782020..0x782195, disassembled for this case; EH frame
0x782020..0x78203e, handler 0x8437ed):
    edi = ecx (this); ebx = 0
  phase A (0x782042..0x782088), INLINED m_lDirectories.RemoveAll:
    walk ebp = [this+0x27c] (head); per node
    `lea eax,[ebp+8]; push 1; push eax; call 0x7fafc7` -- CString
    release helper (stdcall ret 8; internally loops the CString dtor
    0x7fcc1a over the node's data); then zeros [esi+0xc/0x10/8/4]
    (count/pNodeFree/tail/head), ecx = [esi+0x14] (plex blocks),
    call 0x7fb7c8 (CPlex::FreeDataChain), [esi+0x14] = 0
  0x782082: lea ecx,[this+0x298]; call 0x7fcc1a -- the
    m_sCDSwitchDriveLetter CString dtor
  phase B (0x782095..0x7820d1), the m_lDirectories MEMBER dtor:
    [esi] = 0x85dbf8 (vtable, zapped by vptr_norm); same walk on the
    now-empty list; same zeros; FreeDataChain again
  THE FREE ARM (0x7820d4..0x7820e7), the m_cKeyTable member-dtor slot
  (after m_lDirectories, BEFORE cResCache):
    eax = [this+0x250]; if non-null: push; call 0x7e9689 (CRT free,
    cdecl); [this+0x250] = 0
  cache teardown (0x7820ed..0x782195), INLINED ~CResCache (ebp =
    this+0xf0): EnterCriticalSection([this+0x234]) via IAT 0x8472cc;
    walk esi = [this+0x21c] (m_lEntries head): per node -- eax = node,
    esi = [node] (next), ebx = [node+8] (entry); call 0x7fb3e3
    (CPtrList::RemoveAt, which calls FreeNode 0x7fbe35 at 0x7fb411);
    0x782128: ecx = [0x8cf6d8] (g_pChitin) -- gate [chitin+0x78e]
    (m_bInitialized) && [entry] (nIndex) < [chitin+0x796]
    (m_nResFiles) && edx = [chitin+0x792] (bDrives table) ->
    `and word [table + nIndex*12 + 0xa], 0xfdff`; then call 0x7fc984
    (operator delete thunk -> CRT free); tail: eax = [this+0x20c]
    (m_nCacheSize); [this+0x214] = 0 (m_nEntries); [this+0x210] = eax
    (m_nAvailableCacheSize); LeaveCriticalSection via 0x8472c8;
    DeleteCriticalSection via 0x8472d0
  0x78219a: call 0x7fb298 (~CObList on the cache list -- EH prolog,
    vtable 0x85f9a0 (zapped), RemoveAll); then the +0x10c/+0x108 cache
    CStrings via 0x7fcc1a and seven ~CObList calls for the
    [this+0xb2..0xa] member lists (all empty here).

ours (src/CDimm.cpp ~CDimm + src/CDimmKeyTable.h ~CDimmKeyTable, fix
668ce5d87): m_lDirectories.RemoveAll() (real call to
CList<CString>::RemoveAll: per node the CString dtor + operator
delete), the member ~CList<CString> dtor for the same list, then the
~CDimmKeyTable free (guarded free(m_pResFileNameEntries) through the
free IAT + NULL store) emitted at the member-dtor slot, then the real
~CResCache (EnterCriticalSection wrapper, same node loop with inline
unlink + operator delete + count dec, the same g_pChitin bDrives gate
through ?g_pChitin@@3PAVCChitin@@A, the m_nEntries/m_nAvailableCacheSize
tail, Leave/Delete wrappers, ~CObList on m_lEntries), the +0x298
CString dtor and the six member ~CObList calls.  The free used to sit
in the ~CDimm body before the member-dtor slot; fix 668ce5d87 moved it
(no observable delta -- the pointer is dead by then -- which is why
this case pins the stream, not a value).

Stub plan (names match across sides where the stream is compared):
  Enter/Leave/DeleteCriticalSection -- exe kind 'iat' on the IAT slots
    0x8472cc/0x8472c8/0x8472d0 (stdcall, pop 4); ours kind 'code' on
    the ?...CriticalSection@@YAXPAUCRITICAL_SECTION@@@Z wrappers.
    COMPARED: they pin the CS bracket around the cache walk.
  free -- exe kind 'code' on CRT free 0x7e9689 (the raw 0x7820df
    call); ours kind 'iat' on the free import (~CDimmKeyTable).
    COMPARED: [free?, Enter, Leave, Delete] pins the member-dtor
    ORDER -- the whole point of the fix.
  CString::~CString 0x7fcc1a / ??1CString@@QAE@XZ, inline-ok, plain --
    stubbing ours suppresses its singleton re-seat + free IAT call.
  CString::Release 0x7fafc7, exe-only, inline-ok, plain (stdcall
    ret 8) -- one-sided vs ours' stubbed dtor + inline-ok operator
    delete; stubbing plain also suppresses its internal per-element
    0x7fcc1a loop.
  operator delete 0x7fc984 / ??3@YAXPAXI@Z, inline-ok, action 'free'
    (retval only) -- suppresses each thunk's internal CRT free (a real
    free would walk the CRT heap on fixture memory and crash).
  CList::FreeNode tail-skip, exe-only 0x7fbe44, inline-ok, plain,
    thiscall pop 4: RemoveAt calls FreeNode 0x7fbe35 at 0x7fb411;
    entering at the jne keeps FreeNode's own `dec [ecx+0xc]`
    (0x7fbe3e) but skips the m_pNodeFree park (0x7fbe41, a this-write
    ours' inline loop never makes) and the count==0 RemoveAll
    re-entry (0x7fbe46, writes 0s over 0s).  Same fixture-machinery
    shape as c5549d0's count hook.
Native and safe on seeded fixtures (NOT stubbed): RemoveAt 0x7fb3e3
  (pure unlink), FreeDataChain 0x7fb7c8 (`test ecx,ecx; je ret`),
  ~CObList 0x7fb298 + the seven 0x7fbe0c calls (vtable stores zapped,
  RemoveAll no-ops on empty), and the whole ours-side list teardown.

Fixture: this = blk of max(0x2a8, our_end).  g_pChitin planted through
the real global slots (exe literal 0x8cf6d8, ours
?g_pChitin@@3PAVCChitin@@A) pointing at a zeroed chitin blk; s07 seeds
+0x78e m_bInitialized = 1, +0x796 m_nResFiles = 4, +0x792 = the
bDrives table blk (6 stride-12 rows, word at row+0xa seeded 0xffff so
the `and ...,0xfdff` clears something).  Cache list: node blks
{pNext,pPrev,entry}, entry blks 0x18 with [entry] = nIndex, linked
head/tail/count through the LIVE nested offsets (exe literals in
_EXE_NEST vs layout.nested_offset on ours' PDB -- no hard-coded ours
offsets).  m_nCacheSize seeded 0x31337 on every set (makes the
[this+0x210] copy observable); m_nEntries seeded 0x41 (makes its
zeroing observable); s03 links one {0,0,NULL} directories node;
m_pResFileNameEntries seeded 0 except the two free sets.  Seeds are
build-time writes -- not part of the compared baseline.

Sets drive: the all-empty baseline (s01), the key-table free and its
stream position (s02 -- THE order pin), one directories node (s03),
one cache node with the bDrives gate skipped via m_bInitialized = 0
(s04), free + cache combined (s05), a two-node cache walk (s06), and
the bDrives arm driven with both nIndexes inside m_nResFiles (s07 --
the cleared words land in blk memory, invisible to state; the point is
exercising the exe arm without a crash next to ours' identical arm).

Undriven arms, by design: the +0x10c/+0x108 cache-CString dtors and
the seven member-list teardowns always run empty (a fully constructed
CDimm is out of scope for a dtor differential -- the empty-list path
they take is what every set drives); the count==0 RemoveAll re-entry
inside FreeNode is skipped by the tail-skip stub and would only write
0s over 0s.
"""

import struct

_EXE_NEST = {
    ('cResCache', 'm_nCacheSize'): 0x20C,
    ('cResCache', 'm_nAvailableCacheSize'): 0x210,
    ('cResCache', 'm_nEntries'): 0x214,
    ('cResCache', 'm_lEntries', 'm_pNodeHead'): 0x21C,
    ('cResCache', 'm_lEntries', 'm_pNodeTail'): 0x220,
    ('cResCache', 'm_lEntries', 'm_nCount'): 0x224,
    ('m_lDirectories', 'm_pNodeHead'): 0x27C,
    ('m_lDirectories', 'm_pNodeTail'): 0x280,
    ('m_lDirectories', 'm_nCount'): 0x284,
    ('m_cKeyTable', 'm_pResFileNameEntries'): 0x250,
}

CASE = {
    'name': 'CDimm::~CDimm',
    'short': 'CDimm::dtor',
    'exe': 0x782020,
    'ours': ('map', '??1CDimm@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x2A8,
    'members': ('cResCache', 'm_cKeyTable', 'm_lDirectories',
                'm_sCDSwitchDriveLetter'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'enter_orig': 0x8472CC,
        'enter_ours': ('map',
                       '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'leave_orig': 0x8472C8,
        'leave_ours': ('map',
                       '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'delcs_orig': 0x8472D0,
        'delcs_ours': ('map',
                       '?DeleteCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'free_ours': ('import', 'free'),
        'cstring_dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}

SETS = {
    's01-empty': {},
    # THE order pin: free fires BEFORE the cache phase's Enter
    's02-keytable-free': dict(keytable=0xDEADBEEF),
    's03-dirs-one-node': dict(dirs=1),
    # chitin zeroed -> m_bInitialized arm skipped
    's04-cache-one-node': dict(cache_nodes=1, nindex=[5]),
    's05-cache-plus-free': dict(cache_nodes=1, nindex=[7],
                                keytable=0xCAFEBABE),
    's06-cache-two-nodes': dict(cache_nodes=2, nindex=[3, 7]),
    # bDrives arm driven: both nIndexes < m_nResFiles=4
    's07-bdrives-arm': dict(cache_nodes=2, nindex=[2, 3], chitin=True),
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx['our_end'])
    this = blk_alloc(size)

    # fixed-order block allocation -> identical addresses on both sides
    dnode = blk_alloc(0xC)                       # s03 directories node
    nodes = [blk_alloc(0xC) for _ in range(inp.get('cache_nodes', 0))]
    entries = [blk_alloc(0x18) for _ in nodes]
    chitin = blk_alloc(0x800)
    btable = blk_alloc(6 * 12)                   # bDrives rows, stride 12

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')

        def N(*path):
            return layout.nested_offset(pdb, CASE['this_class'], path)
    else:
        def N(*path):
            return _EXE_NEST[path]

    # g_pChitin -> chitin blk (build-time plant, not a compared write)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    if inp.get('chitin'):
        m.uc.mem_write(chitin + 0x78E, struct.pack('<I', 1))
        m.uc.mem_write(chitin + 0x796, struct.pack('<I', 4))
        m.uc.mem_write(chitin + 0x792, struct.pack('<I', btable))
    for row in range(6):
        m.uc.mem_write(btable + row * 12 + 0xA, b'\xff\xff')

    # cache m_lEntries links + entries
    n = len(nodes)
    head = nodes[0] if n else 0
    tail = nodes[-1] if n else 0
    for i, node in enumerate(nodes):
        m.uc.mem_write(node, struct.pack(
            '<III',
            nodes[i + 1] if i + 1 < n else 0,
            nodes[i - 1] if i else 0,
            entries[i]))
    for i, entry in enumerate(entries):
        m.uc.mem_write(entry, struct.pack('<I', inp['nindex'][i]))

    for path, val in (
        (('cResCache', 'm_nCacheSize'), 0x31337),
        (('cResCache', 'm_nEntries'), 0x41),
        (('cResCache', 'm_lEntries', 'm_pNodeHead'), head),
        (('cResCache', 'm_lEntries', 'm_pNodeTail'), tail),
        (('cResCache', 'm_lEntries', 'm_nCount'), n),
        # s03: one {0, 0, NULL} directories node (dnode is zeroed)
        (('m_lDirectories', 'm_pNodeHead'),
         dnode if inp.get('dirs') else 0),
        (('m_lDirectories', 'm_pNodeTail'),
         dnode if inp.get('dirs') else 0),
        (('m_lDirectories', 'm_nCount'), 1 if inp.get('dirs') else 0),
        (('m_cKeyTable', 'm_pResFileNameEntries'), inp.get('keytable', 0)),
    ):
        m.set_this(N(*path), struct.pack('<I', val))

    if side == 'orig':
        for name, addr in (('EnterCriticalSection', addrs['enter_orig']),
                           ('LeaveCriticalSection', addrs['leave_orig']),
                           ('DeleteCriticalSection', addrs['delcs_orig'])):
            m.add_stub({'name': name, 'kind': 'iat', 'addr': addr,
                        'conv': 'stdcall', 'nargs': 1, 'pop': 4,
                        'action': 'plain', 'ret': 0})
        m.add_stub({'name': 'free', 'kind': 'code', 'addr': 0x7E9689,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'action': 'free', 'ret': 0})
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': 0x7FCC1A, 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'action': 'plain', 'ret': 0,
                    'inline_ok': True})
        m.add_stub({'name': 'CString::Release', 'kind': 'code',
                    'addr': 0x7FAFC7, 'conv': 'stdcall', 'nargs': 2,
                    'pop': 8, 'action': 'plain', 'ret': 0,
                    'inline_ok': True})
        m.add_stub({'name': 'CList::FreeNode tail-skip', 'kind': 'code',
                    'addr': 0x7FBE44, 'conv': 'thiscall', 'nargs': 1,
                    'pop': 4, 'action': 'plain', 'ret': 0,
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': 0x7FC984, 'conv': 'cdecl', 'nargs': 1,
                    'pop': 0, 'action': 'free', 'ret': 0,
                    'inline_ok': True})
    else:
        for name, key in (('EnterCriticalSection', 'enter_ours'),
                          ('LeaveCriticalSection', 'leave_ours'),
                          ('DeleteCriticalSection', 'delcs_ours')):
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                        'action': 'plain', 'ret': 0})
        m.add_stub({'name': 'free', 'kind': 'iat',
                    'addr': addrs['free_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free', 'ret': 0})
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['cstring_dtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0,
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['opdel_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free', 'ret': 0,
                    'inline_ok': True})
    return m
