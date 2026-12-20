"""0x78C020 CResCache::~CResCache -- take the cache critical section,
drain m_lEntries freeing every Entry and clearing its key-file
drive-cache bit, restore m_nAvailableCacheSize from m_nCacheSize, drop
m_nEntries, then tear down the CS, the list and the two CStrings.

void CResCache::~CResCache()
thiscall; plain `ret` (0 stack args).

exe 0x78C020 (listing-verified, r13_exe.txt): SEH prolog
(push -1/push 0x84427a/fs:[0] swap 0x78c020-0x78c02e); EnterCS
`lea eax,[ebp+0x144]` 0x78c03e + IAT 0x8472cc 0x78c04d; loop head
`mov esi,[ebp+0x12c]` 0x78c053 m_lEntries.pHead, `test/je 0x78c0b7`
0x78c059 empty skip; per iteration (`ebx=&m_lEntries` 0x78c05f):
`ecx=eax=esi; esi=[esi]` next 0x78c065-0x78c069; `edi=[ecx+8]` 0x78c06c
= Entry* (node+8); `ecx=ebx; push eax; call 0x7fb3e3` 0x78c06f-0x78c071
(CPtrList::RemoveAt -- unlink then FreeNode 0x7fbe35, which per its
listing does `node+0 = old pFree; dec count; list+0x10 = node; if
count==0 call 0x7fb278 RemoveAll`); chitin arm 0x78c076-0x78c09d:
`ecx=[0x8cf6d8]` g_pChitin, `eax=[edi]` 0x78c07c = Entry.nIndex
(Entry+0), guard [ecx+0x78e] != 0 -> eax < [ecx+0x796] -> [ecx+0x792]
!= 0, then `lea eax,[eax+eax*2]; and word [ecx+eax*4+0xa],0xfdff`
0x78c09a-0x78c09d (clear bit 0x200 of entries[n].bDrives, entry stride
12, word at +0xa); `push edi; call 0x7fc984` 0x78c0a8-0x78c0a9
(operator delete, caller `add esp,4` -- frees the Entry ONLY, the node
went to FreeNode's MFC free list); loop `test esi/ jne 0x78c065`
0x78c0b1; after loop `mov eax,[ebp+0x11c]` 0x78c0b7 m_nCacheSize;
`mov [ebp+0x124],0` 0x78c0c4 m_nEntries=0; `mov [ebp+0x120],eax`
0x78c0ce m_nAvailableCacheSize=m_nCacheSize; LeaveCS IAT 0x8472c8
0x78c0d4; DeleteCS IAT 0x8472d0 0x78c0db (arg &m_criticalSection
+0x144); `lea ecx,[ebp+0x128]; call 0x7fb298` 0x78c0e1-0x78c0ec
(CPtrList dtor: vtable 0x85f9a0 -> RemoveAll 0x7fb278 which zeroes
+4/+8/+0xc/+0x10 and frees the block chain through 0x7fb7c8 -- NULL
pBlocks guarded `test ecx,ecx; je ret` 0x7fb7c8 -- then pBlocks=0);
CString dtors 0x7fcc1a on +0x10c 0x78c0fc and +0x108 0x78c10f; plain
`ret` 0x78c124.

ours 0x6eaff0 (disasm-verified, ??1CResCache@@QAE@XZ): same SEH prolog
+ cookie; EnterCS cdecl 0x4124ae 0x6eb01e (&+0x144 in ebx); loop head
`mov edi,[esi+0x12c]` 0x6eb023, `test/je 0x6eb0c1` 0x6eb02c; per
iteration: `ebx=[edi+8]` 0x6eb034 = Entry* (node+8, IDENTICAL layout),
`edx=edi; edi=[edi]` next; FULLY INLINED RemoveAt 0x6eb03b-0x6eb065
(head `cmp edx,[esi+0x12c] -> pHead=next` / else pPrev->pNext=next;
tail `cmp edx,[esi+0x130] -> pTail=pPrev` / else next->pPrev=pPrev --
same unlink shape as exe 0x7fb3e3), then `push 0xc; push edx; call
0x404b33` 0x6eb068-0x6eb06b (sized operator delete of the NODE --
exe instead recycles it to the MFC pool via FreeNode, the one
structural divergence, benign and gone by final state, below);
`dec [esi+0x134]` 0x6eb070 count--; chitin arm 0x6eb079-0x6eb0a3:
`eax=[0xecc280]`, `ecx=[ebx]` 0x6eb07e = Entry.nIndex (Entry+0,
IDENTICAL), same three guards (+0x78e/+0x796/+0x792) and
`lea eax,[ecx+ecx*2]; mov ecx,0xfdff; and word [edx+eax*4+0xa],cx`
0x6eb09b-0x6eb0a3; `push 0x18; push ebx; call 0x404b33` 0x6eb0a8-0x6eb0ab
(sized delete of the Entry -- same 0x18 count as exe's operator
delete); loop `test edi/ jne 0x6eb034` 0x6eb0b3; after loop
`mov eax,[esi+0x11c]` 0x6eb0c1; `[esi+0x124]=0` 0x6eb0c8;
`[esi+0x120]=eax` 0x6eb0d2 (IDENTICAL reset pair); LeaveCS cdecl
0x40e39f 0x6eb0d8; DeleteCS cdecl 0x414a15 0x6eb0de; `lea
ecx,[esi+0x128]; call 0x410ad2` 0x6eb0e6-0x6eb0ec (ILT ->
??1?$CList@PAXPAX@@UAE@XZ 0x46b380: walks +4 freeing 0xc-byte nodes
[empty head -> skipped] and zeroes +4/+8/+0xc -- NOT +0x10 pFree or
+0x14 pBlocks); CString dtors ILT 0x420266 -> ??1CString on +0x10c
0x6eb0f7 and +0x108 0x6eb102; plain `ret` 0x6eb118.

The MFC-pool-vs-heap node divergence dissolves by final state WITHOUT
masking: the fixture plants pFree (list+0x10 = this+0x138) and pBlocks
(+0x14 = this+0x13C) = 0 on BOTH sides, and with a single node exe's
own FreeNode hits count==0 -> calls RemoveAll 0x7fb278 which zeroes
pFree mid-dtor, then the list dtor zeroes it again; ours never writes
pFree and the planted 0 survives.  Both sides end pHead=pTail=count=
pFree=pBlocks=0, so the write-SEQUENCE differs (exe's transient node
store at this+0x138, ours' extra node free) but the final state
matches -- exactly what the EQUAL(state) verdict exists for; the
docstring keeps it honest instead of a fixture plant.

Stub policy: CS trio as IAT (exe, stdcall pop 4) vs iwd2r_platform
cdecl shims (ours, pop 0), all inline_ok -- c78a900 precedent
(DeleteCriticalSection leaf divergence documented in 5C16C45F8-era
138c work); operator delete paired stubs inline_ok (exe 0x7fc984 plain
cdecl 1-arg pop 0 vs ours ??3@YAXPAXI@Z sized 2-arg pop 0 -- 138c
precedent, the free action itself is not this function's observable
semantics); CString dtors paired stubs inline_ok because both real
bodies deref the member (fixture plants 0, not a valid CStringData
pointer) and the string teardown is not this row's target --
c4297c0 'ctd' precedent; the CPtrList/CList dtors run REAL on both
sides (exe 0x7fb298 incl. its SEH frame -- Task 124 CVidInf precedent;
ours 0x46b380 via ILT 0x410ad2).  vptr_norm: the list-vptr lane
(exe 0x85f9a0 vs ours 0xc498a8/0xc49894 double store) is per-side
image data.

Sets: 'empty' (empty list, g_pChitin NULL -> loop skipped entirely,
m_nEntries 3 -> 0, avail 0x123456 -> m_nCacheSize); 'empty-init0'
(chitin armed but [chitin+0x78e]==0 -> guard arm skipped, empty list);
'one-node' (planted node {0,0,entry} + Entry{nIndex=1}, chitin armed
bInit=1/m_nResFiles=8/entries=kt with kt[1].bDrives=0xFFFF -> cleared
to 0xFDFF in final state; count 1 -> 0); 'one-node-oob' (nIndex=9 >=
m_nResFiles=8 -> jae skip, no bit clear, delete still happens).

Precedents: c78a900 (g_pChitin ('map') pair + fixed chitin band
0x10048000 + IAT-vs-cdecl CS stub pair + ours PDB member-offset
asserts), c78bf50 (CResCache this blob shape, vptr_norm, ours
CString-compat stubs), c4297c0 (ctd = ??1CString stubbed callee).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResCache::~CResCache',
    'short': 'CResCache::~CResCache',
    'exe': 0x78C020,
    'ours': ('map', '??1CResCache@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResCache',
    'this_size': 0x168,
    'members': ('m_nCacheSize', 'm_nAvailableCacheSize', 'm_nEntries',
                'm_lEntries', 'm_criticalSection'),
    'field_mapped': False,
    # The list-vptr lane (exe 0x85f9a0 vs ours 0xc498a8/0xc49894) is
    # per-side image data; opt-in normalization per c78bf50.
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ecs_orig': 0x8472CC,      # EnterCriticalSection IAT slot
        'ecs_ours': ('map',
                     '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'lcs_orig': 0x8472C8,      # LeaveCriticalSection IAT slot
        'lcs_ours': ('map',
                     '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'dcs_orig': 0x8472D0,      # DeleteCriticalSection IAT slot
        'dcs_ours': ('map',
                     '?DeleteCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        # exe operator delete (plain cdecl 1-arg); ours' sized ??3 is a
        # ('map') spec, and the exe-side literal is fine per extras rules.
        'opdel_orig': 0x7FC984,
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
        # exe CString dtor (called twice: +0x10c then +0x108).
        'ctd_orig': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}

# nc = m_nCacheSize +0x11C; na = m_nAvailableCacheSize +0x120 (pre);
# ne = m_nEntries +0x124 (pre); node: plant the single-node walk;
# binit: chitin+0x78E bInitialized; ni: Entry.nIndex.
SETS = {
    'empty': dict(nc=0x400000, na=0x123456, ne=3),
    'empty-init0': dict(nc=0x400000, na=0x123456, ne=0, binit=0),
    'one-node': dict(nc=0x400000, na=0x123456, ne=1, node=1, binit=1,
                     ni=1),
    'one-node-oob': dict(nc=0x400000, na=0x123456, ne=1, node=1, binit=1,
                         ni=9),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    if side == 'ours':
        import layout
        oc = layout.our_offsets(pdb, 'CResCache')
        assert oc['m_nCacheSize'][0] == 0x11C, oc
        assert oc['m_nAvailableCacheSize'][0] == 0x120, oc
        assert oc['m_nEntries'][0] == 0x124, oc
        assert oc['m_lEntries'][0] == 0x128, oc
        assert oc['m_criticalSection'][0] == 0x144, oc

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [])

    # Pre-state: cache counters, two CStrings planted 0 (their dtors are
    # stubbed), the list fields, nBlockSize 0xa at list+0x18 (this+0x140),
    # pFree/pBlocks 0 both sides (see docstring convergence analysis).
    m.uc.mem_write(this + 0x11C, pack('<I', inp['nc']))
    m.uc.mem_write(this + 0x120, pack('<I', inp['na']))
    m.uc.mem_write(this + 0x124, pack('<I', inp['ne']))
    m.uc.mem_write(this + 0x138, pack('<I', 0))   # pFree
    m.uc.mem_write(this + 0x13C, pack('<I', 0))   # pBlocks
    m.uc.mem_write(this + 0x140, pack('<I', 0xa))  # nBlockSize

    if inp.get('node'):
        # CPtrList node {pNext, pPrev, data} then Entry{nIndex=+0,
        # nSize=+0xc}; single node is head AND tail, pPrev=0.
        node = blk_alloc(0xC)
        entry = blk_alloc(0x18)
        m.uc.mem_write(node + 0x0, pack('<I', 0))
        m.uc.mem_write(node + 0x4, pack('<I', 0))
        m.uc.mem_write(node + 0x8, pack('<I', entry))
        m.uc.mem_write(entry + 0x0, pack('<I', inp['ni']))
        m.uc.mem_write(entry + 0xC, pack('<I', 0x1234))
        m.uc.mem_write(this + 0x12C, pack('<I', node))   # pHead
        m.uc.mem_write(this + 0x130, pack('<I', node))   # pTail
        m.uc.mem_write(this + 0x134, pack('<I', 1))      # count

    # g_pChitin -> fixed band blob (pre-mapped by the harness, c789710
    # pattern); dtor guards: +0x78E bInitialized (dword test), +0x796
    # m_nResFiles (jae bound), +0x792 entries base; key-table entry
    # stride 12, bDrives word at +0xa, planted 0xFFFF so the 0xfdff
    # clear is observable in final state.
    if 'binit' in inp:
        chitin = 0x10048000
        kt = blk_alloc(0x100)
        m.uc.mem_write(a('gchitin'), pack('<I', chitin))
        m.uc.mem_write(chitin + 0x78E, pack('<I', inp['binit']))
        m.uc.mem_write(chitin + 0x796, pack('<I', 8))
        m.uc.mem_write(chitin + 0x792, pack('<I', kt))
        m.uc.mem_write(kt + 12 * 1 + 0xA, pack('<H', 0xFFFF))
    else:
        m.uc.mem_write(a('gchitin'), pack('<I', 0))

    def stub(name, addr, spec):
        d = {'name': name}
        d.update(spec)
        d['addr'] = addr
        m.add_stub(d)

    # CS trio: exe IAT stdcall pop 4 vs ours' iwd2r_platform cdecl
    # shims pop 0 (c78a900 pair); DeleteCS is the 138c-documented leaf
    # divergence, stubbed inline_ok on both sides.
    cs_conv, cs_pop, cs_kind = (('stdcall', 4, 'iat') if side == 'orig'
                                else ('cdecl', 0, 'code'))
    for nm in ('ecs', 'lcs', 'dcs'):
        stub(nm, a(nm), {'kind': cs_kind, 'conv': cs_conv, 'nargs': 1,
                         'pop': cs_pop, 'inline_ok': True,
                         'default': {'ret': 0}})

    # operator delete: exe plain cdecl 1-arg pop 0; ours sized 2-arg
    # pop 0 (138c paired-stub precedent: pop = bytes the CALLEE pops and
    # cdecl callees pop nothing -- the exe callers self-clean, e.g.
    # add esp,4 at 0x78C0AE and push ecx/call/pop ecx in the 0x7fb7c8
    # block walk), both inline_ok.  The exe body
    # also reaches 0x7fc984 from RemoveAll's block-chain free, but the
    # fixture plants pBlocks=0 so that path stays behind its guard.
    if side == 'orig':
        stub('opdel', a('opdel'), {'kind': 'code', 'conv': 'cdecl',
                                   'nargs': 1, 'pop': 0,
                                   'inline_ok': True,
                                   'default': {'ret': 0}})
    else:
        stub('opdel', a('opdel'), {'kind': 'code', 'conv': 'cdecl',
                                   'nargs': 2, 'pop': 0,
                                   'inline_ok': True,
                                   'default': {'ret': 0}})

    # CString dtors (x2 each side, +0x10c then +0x108): stubbed since
    # the planted 0 is not a CStringData pointer (c4297c0 'ctd').
    stub('ctd', a('ctd'), {'kind': 'code', 'conv': 'thiscall',
                           'nargs': 0, 'pop': 0, 'inline_ok': True,
                           'default': {'ret': 0}})

    # The list dtors run REAL: exe 0x7fb298 (vtable -> RemoveAll ->
    # NULL-guarded block free), ours 0x46b380 via ILT 0x410ad2.
    return m
