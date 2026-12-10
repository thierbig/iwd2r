"""0x5545E0 CVisualEffectFile::GetVEF() (evidence docs/evidence/5545E0.md).

Builds a CVisualEffect from the demanded VEF resource: pRes NULL -> NULL;
Demand() NULL -> Release() + NULL; else new CVisualEffect, then one 0xE0
CVEFEvent per timed record and one per triggered record -- each event
zero-constructed, 4 header dwords copied, m_res CResRef-assigned through the
hidden-sret op=, MakeUpper()'d in place, AddTail()ed -- with BOTH loops
appending to the SAME list head (the native quirk: triggered events land on
the timed list, mirrored in our port), then header targetType/speed/duration
copied from the blob, Release(), return the effect.

LAYOUT WAIVER (documented, pre-existing): ours' CVisualEffect is 0x2CC vs
exe 0x2C2 -- the CGameObject base grew +0xA (m_remotePlayerID /
m_remoteObjectID port decision), so every effect-internal offset shifts
(lists 0x254 vs 0x24A, header stores 0x88/0x8C/0x90 vs 0x7E/0x82/0x86).
This case therefore parks the effect object at a fixture STACK address
(EFFECT = 0x10010000, low in the stack region, far below ESP0): _norm
collapses stack addresses to 'STACK*' with no offset and keep() drops stack
writes, so operator-new's ret, the ctor receiver and the AddTail receiver
all compare equal on both sides while the shifted effect-internal stores
stay out of kept state.  COST OF THE WAIVER: the effect-object contents
(vtable stamps, three CPtrList heads, terrain table, INVALID_INDEX, the
m_nSpeed/m_nDuration -1 stores, and the header targetType/speed/duration
copies) are NOT pinned -- the header values' only landing site is the
shifted effect, un-pinnable without a heap field-map lane (machine has
none); the event bodies below ARE fully pinned.

Stub plan -- identical stub NAME per side so the recorded call streams
compare:
  CResBinary::Demand (exe 0x402940 / ours ?Demand@CResBinary@@QAEPAXXZ):
    thiscall 0 args, returns the preseeded blob pointer or NULL per set.
  CRes::Release (exe 0x402980 / ours ?Release@CRes@@QAEHXZ): thiscall
    0 args, ret 1.  NAME WAIVER, not a port diff: exe 0x402980 is
    CResBinary::Release (wraps CRes::Release 0x77E5F0 and clears the demand
    count at [pRes+0x54]); ours calls plain CRes::Release -- waived in
    docs/evidence/5545E0.md parity_waiver and src/CResBinary.h.  One stub
    name both sides keeps the receiver (pRes) comparable; the stub writes
    nothing, so the waived [pRes+0x54] clear is out of scope either way.
  operator new (exe 0x7FC95B / ours ??2@YAPAXI@Z): cdecl 1 arg, NO action;
    the size literal is masked out of the record (exe 0x2C2 vs ours 0x2CC,
    the documented sizeof divergence above) and 'rets' scripts the return
    sequence [EFFECT, event0, event1, ...] with IDENTICAL numeric values on
    both sides -- the effect lands on the stack-region constant, the events
    on blk_alloc'd blocks (kept region, compared as 'blk+0x..').  No
    bump_new: the bump arena would advance 0x2C2 vs 0x2CC per effect and
    shift every later allocation; scripted rets give both sides identical
    addresses instead.  No zeroing writes are scripted: each side's loop
    writes every one of the 0xE0 event bytes (exe rep stosd + field copies;
    ours CRT memset + full struct-assign).
  CVisualEffect::CVisualEffect (exe 0x554870 / ours ??0CVisualEffect@@QAE@
    XZ): thiscall 0 args, ret 'ecx' (= the effect, c529ce0 precedent).
    OUT-OF-SCOPE SUBTREE (c529ce0 precedent): the ctor is not this row's
    subject, and its internal traffic (exe rep stosd span + CGameObject
    base ctor + three CPtrList_Construct + terrain/INVALID_INDEX stamps;
    ours memset + inline CList ctors + DEFAULT_TERRAIN_TABLE) diverges by
    the documented +0xA layout shift everywhere past the base.  Stubbing
    keeps the effect block's contents out of scope on BOTH sides
    symmetrically (see LAYOUT WAIVER above).  This also removes ours
    ctor's CRT memset (IAT 0xbc34b9) from the flow; the per-event memset
    in the GetVEF body remains and is handled below.
  CRT memset (ours only -- exe zeroes each event with inline rep stosd):
    kind 'iat', ('import', 'memset') -> VCRUNTIME140 slot 0x102FA28 (the
    only DLL importing memset), action 'fill', inline_ok=True ->
    one-sided, ignored in the call compare (c44ba90 memcpy precedent).
    Mechanism divergence, not a port diff: our build calls CRT memset
    where their build inlined rep stosd -- the zeroed bytes are the same.
  CPtrList::AddTail (exe 0x7FBE4E / ours ?AddTail@CPtrList@@QAEPAU__
    POSITION@@PAX@Z): thiscall 1 arg, ret 0 (discarded).  WAIVER, not a
    port diff: the exe's real AddTail allocates nodes from an MFC CPlex
    block pool (m_pNodeFree/m_pBlocks writes, one operator new per 10-node
    block) while ours' compat CList operator-news each 0xC node (the
    parked/clist-pool rewrite, out of scope for this run -- mfc_list is
    frozen here).  Stubbing BOTH sides keeps bodies from running; the
    receiver is 'STACK*' on every append (offset dropped -- the +0xA list
    head shift is inside the LAYOUT WAIVER) and the event argument
    ('blk+0x..') still pins which events append, in what order, and that
    BOTH loops hit the same list head (the quirk: all event args appear
    against one receiver).

Real and unwatched on both sides: CResRef default ctor / op=(const
CResRef&) / MakeUpper (pure leaf ops, c5544c0 precedent), the /GS cookie
check (image code, inert -- cookie closed over the same [0xEAC600] value,
writes nothing, leaves EAX alone).

Not driven: operator-new NULL arms (je 0x55466e / je 0x5546ce).  The exe
allocator never returns NULL and ours' throws, so the arm is dead
boilerplate on both sides; driving it would walk the exe's unchecked tail
([0+0x7E] stores, AddTail receiver 0x24A) into unmapped memory -- copying
that undefined behaviour is forbidden, so the arm stays undriven.

Expected verdict EQUAL(state), not EQUAL: store SHAPE differs -- the exe
zeroes each event with rep stosd 0x38 then copies fields while ours fills
via the memset stub and struct-assigns the whole 0xE0; the exe's op=
writes its hidden sret temp to its stack slot (excluded from kept state)
in lo-then-hi order while ours uses hi-then-lo (c5544c0 waiver); the
ours-only memset call is one-sided inline-ok.  Same final bytes for every
kept (blk/heap) address, same call stream after the one-sided drop, same
'STACK*' ret.
"""

import struct

BLOB_HDR = 0x24
EVENT_SZ = 0xE0
EFFECT = 0x10010000     # fixture stack address; see LAYOUT WAIVER

CASE = {
    'name': 'CVisualEffectFile::GetVEF',
    'short': 'CVisualEffectFile::GetVEF',
    'exe': 0x5545E0,
    'ours': ('map', '?GetVEF@CVisualEffectFile@@QAEPAVCVisualEffect@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CVisualEffectFile',
    'this_size': 0x10,      # exe sizeof (bLoading +0, pRes +4, cResRef +8);
                            # ctx['our_end'] enlarges if ours' layout grows
    'members': (),          # template base, c5544c0 precedent
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'demand_orig': 0x402940,        # frozen: CResBinary::Demand
        'demand_ours': ('map', '?Demand@CResBinary@@QAEPAXXZ'),
        'release_orig': 0x402980,       # frozen: CResBinary::Release
        'release_ours': ('map', '?Release@CRes@@QAEHXZ'),   # name waiver
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'ctor_orig': 0x554870,          # frozen: CVisualEffect::CVisualEffect
        'ctor_ours': ('map', '??0CVisualEffect@@QAE@XZ'),
        'memset_ours': ('import', 'memset'),    # VCRUNTIME140, sole importer
        'atl_orig': 0x7FBE4E,           # frozen: CPtrList::AddTail
        'atl_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
    'returns': 'ptr',       # mov eax, esi (effect or NULL) on both sides
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    fakeres = blk_alloc(0x20)              # pRes receiver; never dereferenced
    evs = [blk_alloc(EVENT_SZ) for _ in range(inp['timed'] + inp['triggered'])]

    timed = inp['timed']
    trig = inp['triggered']
    blob = bytearray(BLOB_HDR + (timed + trig) * EVENT_SZ)
    blob[8:12] = struct.pack('<I', BLOB_HDR)                       # timedOffset
    blob[12:16] = struct.pack('<I', timed)                         # timedCount
    blob[16:20] = struct.pack('<I', BLOB_HDR + timed * EVENT_SZ)   # triggeredOffset
    blob[20:24] = struct.pack('<I', trig)                          # triggeredCount
    blob[24:28] = struct.pack('<I', inp['target'])                 # targetType
    blob[28:32] = struct.pack('<I', inp['speed'])                  # speed
    blob[32:36] = struct.pack('<I', inp['duration'])               # duration
    for i in range(timed + trig):
        base = BLOB_HDR + i * EVENT_SZ
        for j in range(4):         # m_nTimeFrame/m_dwFlags/m_nRepeatRate/m_nResType
            v = 0xAA000000 | (i << 8) | j
            blob[base + 4 * j:base + 4 * j + 4] = struct.pack('<I', v)
        res = inp['res'].encode() if i == 0 else ('EVT%02d ' % i).encode()
        blob[base + 0x10:base + 0x18] = (res + b'\0' * 8)[:8]
        for k in range(0x32):      # m_specialFlags + m_pad (0x18..0xE0)
            v = 0xBB000000 | (i << 8) | k
            blob[base + 0x18 + 4 * k:base + 0x18 + 4 * k + 4] = \
                struct.pack('<I', v)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.set_this(4, struct.pack('<I', 0 if inp['nores'] else fakeres))
    blob_ptr = m.preseed_heap(len(blob), bytes(blob), 0)

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    stub('CResBinary::Demand', addrs['demand_' + side], 'thiscall', 0, 0,
         default={'ret': blob_ptr if inp['demand'] else 0})
    stub('CRes::Release', addrs['release_' + side], 'thiscall', 0, 0,
         default={'ret': 1})
    # operator new: size literal masked (0x2C2 vs 0x2CC sizeof waiver); the
    # return sequence is the effect then every event, identical both sides.
    stub('operator new', addrs['new_' + side], 'cdecl', 1, 0, masks=[0],
         rets=[EFFECT] + evs)
    stub('CVisualEffect::CVisualEffect', addrs['ctor_' + side], 'thiscall',
         0, 0, ret='ecx')
    if side != 'orig':
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    stub('CPtrList::AddTail', addrs['atl_' + side], 'thiscall', 1, 4,
         default={'ret': 0})
    return m


SET_IN = dict(target=7, speed=0x1E, duration=0x64, res='ABC12 ')

SETS = {
    # a1: pRes == NULL -> return NULL, no Demand/Release/new traffic.
    'a1-nores':       dict(SET_IN, nores=True, demand=1, timed=0,
                           triggered=0),
    # a2: Demand -> NULL -> CRes::Release(pRes) + return NULL (no new, no
    # ctor, no loops).
    'a2-demand-null': dict(SET_IN, nores=False, demand=0, timed=0,
                           triggered=0),
    # a3: zero counts both loops -> effect allocated + ctor stubbed, then
    # the header tail copies zeros, Release, return effect.
    'a3-zero-counts': dict(SET_IN, nores=False, demand=1, timed=0,
                           triggered=0),
    # a4: timed-only (2 records): loop 1 appends twice, loop 2 skipped
    # (guard on triggeredCount == 0).
    'a4-timed-only':  dict(SET_IN, nores=False, demand=1, timed=2,
                           triggered=0),
    # a5: triggered-only (1 record): loop 1 skipped, loop 2 STILL appends
    # to the same list head -- the native quirk pinned without a timed
    # record present.
    'a5-triggered-only': dict(SET_IN, nores=False, demand=1, timed=0,
                              triggered=1),
    # a6: both loops (2 + 1): events from BOTH arrays append against the
    # same receiver -- three AddTail calls, identical receiver every time
    # (quirk pinned with both loops live).
    'a6-both-quirk':  dict(SET_IN, nores=False, demand=1, timed=2,
                           triggered=1),
    # a7: 3 + 2 records with all-distinct dwords (high bits set -> negative
    # as signed): every copied field of every event pinned.
    'a7-multi':       dict(SET_IN, nores=False, demand=1, timed=3,
                           triggered=2),
    # a8: lowercase first resref 'abc12 ' -> MakeUpper pins the in-place
    # uppercase ('ABC12 '), later records stay already-upper EVTxx.
    'a8-makeupper':   dict(SET_IN, res='abc12 ', nores=False, demand=1,
                           timed=1, triggered=0),
    # not driven: operator-new NULL arms (dead boilerplate both sides, see
    # docstring) and Demand-side pRes deref (GetVEF never dereferences pRes
    # itself -- it only passes it to Demand/Release, whose receivers are
    # recorded and compared).
}
