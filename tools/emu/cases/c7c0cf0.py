"""0x7C0CF0 CVidPolyEdgeCache::~CVidPolyEdgeCache -- the static-exit
poly-edge-cache destructor: CObList base + embedded CCriticalSection.

Evidence (docs/evidence/7C0CF0.md) + exe disasm: SEH frame (push -1 /
handler 0x845C13 / fs:[0] chain); edi = this; vtable 0x85EB24; Lock via
EnterCriticalSection IAT 0x8472CC on this+0x24 (the embedded
CRITICAL_SECTION -- the CCriticalSection object sits at this+0x1C:
vptr/m_hObject/m_sect = +0x1C/+0x20/+0x24); then the entry walk --
per list node ([+0] next, [+8] entry) call the entry's virtual deleting
dtor through entry-vtable slot 0 (real entry vtable 0x85EB30, slot 0 =
0x7C1D40) with the flag arg 1; then CObList::RemoveAll (0x7FB278);
Unlock via the crit-sect vtable 0x848218 slot +0x14 (0x429710); then
store 0x848218 into this+0x1C and DeleteCriticalSection (IAT 0x8472D0)
on this+0x24, the CSyncObject base dtor tail 0x7E6C89 (stores the base
vtable 0x85FC44, conditionally deletes m_hObject -- m_hObject is 0, and
the whole tail is stubbed anyway), and CObList::~CObList 0x7FB298;
unwind; bare ret.

Ours is the anonymous-namespace CVidPolyEdgeCache dtor of src/CVidPoly.cpp
(decorated ??1CVidPolyEdgeCache@?A0x<hash>@@UAE@XZ; requested by the
build-independent friendly name -- truth._map_matches wildcards the
per-build MSVC anon-ns hash):
same body with the CList<PAX> layout instead of CObList -- head/tail/
count still +4/+8/+0xC (both listings read/write head at +4 and the
entry at node+8, byte-identical walk code), and since the 32-byte
CCriticalSection change BOTH sides embed it at this+0x1C; ours
dispatches Lock = slot +4 with a DWORD stack arg (-1) and Unlock =
slot +8 (the compiled vtable 0xc495fc hangs 0x499a10 Lock UAEHI at
+4 and 0x499bd0 Unlock UAEHX at +8 -- the functions stubbed below).
The inlined RemoveAll (node frees through ??3@YAXPAXI@Z, zeros to
+4/+8/+0xC) and the second CList base walk (head already NULL,
skipped) are ours-only detail.  Ours' tail now INLINES the
CCriticalSection teardown the exe reaches through its vtable: it
stores the crit vtable 0xc495fc at +0x1C (zapped by vptr_norm like
the exe's 0x848218 store) and operator-deletes the 0x30
CRITICAL_SECTION heap blob pointed to by +0x20 (ctor: operator
new(0x30) -> +0x20; blob seeded 0 so the call is free(0), absorbed
by the inline_ok opdel stub, symmetric to the exe's inline_ok
DeleteCriticalSection on its inline m_sect).  Ours gained three
ctor-zeroed dwords at +0x10/+0x14/+0x18 (last one 0xa) that nothing
in either dtor reads.

The compared sequence is therefore Lock -> N x entry deleting dtor ->
Unlock, identical on both sides, with the crit-sect plumbing absorbed
by masks and the one-sided tails by inline_ok: Lock (exe EnterCriticalSection
IAT 0x8472CC / ours ?Lock@CCriticalSection@@UAEHI@Z, 0x499a10 this
build) gets arg_masks [0,0] -- index 0 hides the differing this (exe
&CRITICAL_SECTION this+0x24 vs ours' crit object this+0x1C; ours is a
virtual thiscall, exe an IAT stdcall with the same 1-arg pop) and
index 1 hides the differing payload (exe &CRITICAL_SECTION vs ours'
-1 timeout); the entry deleting dtor (exe 0x7C1D40 / ours
??_GCVidPolyEdgeCacheEntry@@UAEPAXI@Z, 0x847a70 this build, seeded
into a fake per-entry vtable slot 0 on each side) masks index 0 (the
entry pointer, per-side blk) keeping the compared flag arg 1; Unlock
(exe 0x429710 via the fake crit vtable seeded at this+0x1C slot
+0x14 / ours 0x499bd0 via the fake seeded at this+0x1C slot +8)
masks index 0 (the crit-sect object address).  inline_ok one-sided stubs hide the
tails each side inlines: exe RemoveAll 0x7FB278, base dtor 0x7E6C89,
CObList::~CObList 0x7FB298, DeleteCriticalSection IAT 0x8472D0; ours
operator delete ??3@YAXPAXI@Z with action 'free' (a real CRT free would
corrupt the emulated heap; the exe's frees live inside its stubbed
RemoveAll).  'vptr_norm' True is what makes the STATE comparison work:
every executed store on either side is a vtable store whose value is
that side's image address (exe 0x85EB24 at +0 and 0x848218 at +0x1C;
ours 0xc7b948/0xc47880/0xc47874 at +0 and 0xc495fc at +0x1C) -- norm
zaps all of them to 0 on both sides -- or an explicit zero (ours'
+4/+8/+0xC), while the exe's
RemoveAll is stubbed so it never writes the list head; seeds are taken
before the init snapshots, so the reconstructed final state is
all-zeros on both sides for every set (the standing c7b0b20 seeds-
invisible mechanics).  'field_mapped' False: the verdict sought is
EQUAL(state), no offset map needed.

Five sets: empty list (loops skipped, Lock+Unlock only), 1-, 2- and
3-entry lists, and a 3-node list whose last node carries a NULL entry
(the `test ecx/ecx; je` skip arm -- node walked, dtor arm skipped,
identically on both sides).  Complete dtor: no flags arg, 'void'.
"""

import struct

CASE = {
    'name': 'CVidPolyEdgeCache::~CVidPolyEdgeCache',
    'short': 'CVidPolyEdgeCache::dtor',
    'exe': 0x7C0CF0,
    'ours': 'CVidPolyEdgeCache::~CVidPolyEdgeCache',
    'convention': 'thiscall',
    'this_class': 'CVidPolyEdgeCache',
    'this_size': 0x48,           # exe real 0x3C (crit sect ends 0x3C);
                                 # ours ~0x24 (crit +0x1C, blob ptr +0x20);
                                 # the shared block must cover the exe side
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,           # every executed store is an image vtable value
    'extra': {'lock_orig': 0x8472CC,        # EnterCriticalSection IAT slot
              'lock_ours': ('map', '?Lock@CCriticalSection@@UAEHI@Z'),
              'entrydtor_orig': 0x7C1D40,   # entry vtable 0x85EB30 slot 0
              'entrydtor_ours': ('map', '??_GCVidPolyEdgeCacheEntry@?A0x80692f3d@@UAEPAXI@Z'),
              'unlock_orig': 0x429710,      # crit vtable 0x848218 slot +0x14
              'unlock_ours': ('map', '?Unlock@CCriticalSection@@UAEHXZ'),
              'removeall_orig': 0x7FB278,
              'basedtor_orig': 0x7E6C89,
              'oblistdtor_orig': 0x7FB298,
              'delcrit_orig': 0x8472D0,     # DeleteCriticalSection IAT slot
              'opdel_ours': ['??3@YAXPAXI@Z']},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # Fake entries -- the walk is a triple indirection in both listings
    # (ecx=[node+8] entry object, edx=[ecx] vtable, call [edx] slot 0), so
    # each entry object's [+0] is a fake vtable whose slot 0 is that side's
    # entry deleting-dtor stub.  Then the node list back-to-front:
    # node = [+0] next, [+4] -, [+8] entry object.
    entries = []
    for _ in range(inp['nodes']):
        vtbl = blk_alloc(0x20)
        m.uc.mem_write(vtbl, struct.pack('<I', addrs['entrydtor_' + side]))
        ent = blk_alloc(0x10)
        m.uc.mem_write(ent, struct.pack('<I', vtbl))
        entries.append(ent)
    prev = 0
    for i, ent in enumerate(entries):
        node = blk_alloc(0xC)
        data = ent
        if inp['null'] and i == 0:      # walked LAST (head-most alloc last), skip arm
            data = 0
        m.uc.mem_write(node, struct.pack('<III', prev, 0, data))
        prev = node
    m.set_this(4, struct.pack('<I', prev))    # head
    m.set_this(8, struct.pack('<I', prev))    # tail (same node chain)
    m.set_this(0xC, struct.pack('<i', inp['nodes']))

    # Fake crit-sect object at this+0x1C on BOTH sides (exe CRITICAL_SECTION
    # embed / ours CCriticalSection embed after the 32-byte layout change):
    # exe dispatches Unlock through vtable slot +0x14, ours through slots
    # +4 Lock (BOOL arg, -1 here) / +8 Unlock (real compiled vtable
    # 0xc495fc: +4 -> 0x499a10 Lock UAEHI, +8 -> 0x499bd0 Unlock UAEHX --
    # the exact functions stubbed below).
    cvt = blk_alloc(0x20)
    if side == 'orig':
        m.uc.mem_write(cvt + 0x14, struct.pack('<I', addrs['unlock_orig']))
    else:
        m.uc.mem_write(cvt + 4, struct.pack('<I', addrs['lock_ours']))
        m.uc.mem_write(cvt + 8, struct.pack('<I', addrs['unlock_ours']))
    m.set_this(0x1C, struct.pack('<I', cvt))
    # ours' inlined CCriticalSection teardown operator-deletes the 0x30
    # heap blob whose pointer lives at this+0x20; seeded 0 so the call is
    # free(0) -- a no-op, symmetric to the exe's inline_ok
    # DeleteCriticalSection on its inline m_sect (nothing compared).
    if side == 'ours':
        m.set_this(0x20, struct.pack('<I', 0))

    # -- compared on both sides (same names) --
    m.add_stub({'name': 'CCriticalSection::Lock',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['lock_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0]})
    m.add_stub({'name': 'CVidPolyEdgeCacheEntry::~CVidPolyEdgeCacheEntry',
                'kind': 'code', 'addr': addrs['entrydtor_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0]})
    m.add_stub({'name': 'CCriticalSection::Unlock',
                'kind': 'code', 'addr': addrs['unlock_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0]})
    # -- inline-ok, exe-only (ours inlines the equivalent) --
    if side == 'orig':
        m.add_stub({'name': 'CObList::RemoveAll', 'kind': 'code',
                    'addr': addrs['removeall_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
        m.add_stub({'name': 'CCriticalSection base dtor tail', 'kind': 'code',
                    'addr': addrs['basedtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
        m.add_stub({'name': 'CObList::~CObList', 'kind': 'code',
                    'addr': addrs['oblistdtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': addrs['delcrit_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True})
    else:
        dels = addrs['opdel_ours']
        if not isinstance(dels, list):
            dels = [dels]
        for a in dels:
            m.add_stub({'name': 'operator delete', 'kind': 'code',
                        'addr': a, 'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                        'action': 'free', 'inline_ok': True})
    return m


SETS = {
    'set1-empty-list': dict(nodes=0, null=0),
    'set2-one-entry': dict(nodes=1, null=0),
    'set3-two-entries': dict(nodes=2, null=0),
    'set4-three-entries': dict(nodes=3, null=0),
    'set5-null-entry-arm': dict(nodes=3, null=1),
}
