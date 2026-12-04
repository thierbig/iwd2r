"""0x78AEF0 CDimmKeyTable::AddKey(this, CResRef, USHORT nResType, RESID nID).

Linear-probing insert/update into the key table.  Exe arms (0x78aef0
listing, verified):

- nResType is masked locally at entry (and eax,0xffff @0x78af04) BEFORE
  the first Hash call (@0x78af16) -- hash, compare and the stored entry
  WORD all see the masked value.  Our USHORT parameter masks identically;
  the type-high-bits set guards the width.
- Hash FIRST (0x78b650, real code both sides), then the empty-resref
  check (operator== 0x78abb0 vs "" 0x8c5cf8) -> FALSE, no writes.
- Probe loop: slot empty -> break (insert here); slot resRef+type match
  -> break (update here); else n++ with wrap to 0; n == hash ->
  bNotFound -> ExtendTable 0x78b260: FALSE -> return FALSE (no writes);
  TRUE -> re-Hash + re-check empty resref, then probe again.
- Update arm 0x78b02e: entry.nID != nID -> if entry.resRef != "":
  entry.nID = nID; if m_bInitialized == 1 && pRes: GetDemands
  (mov eax,[ecx+0x40]; ret, real both sides) > 0 -> dwFlags |= 0x100
  (or ch,0x1 on [pRes+4] @0x78b043); else Dump(pRes,1,0) through
  g_pChitin->cDimm (lea ecx,[g_pChitin+0x542] @0x78b05c, call 0x785c10
  @0x78b062 -- stubbed both sides, the call happens before any deref of
  the zero .data pointer so nothing else needs planting) then
  CRes::SetID 0x77e630 real both sides (test [pRes+0x4c]: nonzero ->
  [pRes+0x1c]=0 + Dump(pRes,0,0) + m_nID=nID; zero -> m_nID=nID).
- Tail 0x78b074: nID, resRef, nResType, bUpdated=1 writes, ret 0x10.

ExtendTable allocates, so it is stubbed on both sides (thiscall, no
stack args): 'fail' -> default 0 (one call, FALSE); 'okfail' -> rets
[1, 0] (first call "succeeds", the unchanged full table re-probes to a
second wrap, second call fails -> FALSE, two calls).  The Dump stub is
registered on both sides and NOT inline_ok, so its call count and
arguments compare: demands-zero makes one call (pRes,1,0), the SetID
internal arm adds a second (pRes,0,0).

NEEDS-STATE (two sets): match-init1-demands-zero-dump and
setid-internal-dump reach the Dump call and differ in exactly one cell
-- the thiscall ecx.  The exe computes it as lea ecx,[edx+0x542]
(@0x78b05c): g_pChitin->cDimm sits at exe CChitin+0x542; ours compiles
the same member at +0x2f0 (PDB offsets).  Everything else matches: call
count, the (pRes,1,0)/(pRes,0,0) argument lists, and every recorded
write.  Root cause: our CChitin's member span between cImm (~0x1A8)
and cDimm (annotated /* 0542 */ in src/CChitin.h) is short by 0x252 --
CImm/CSoundMixer are smaller than the exe's and the header's
data-offset annotation block is internally inconsistent (duplicated,
out-of-order and impossible offsets), so closing the gap means
re-deriving ~0x252 bytes of CChitin member range from exe listings, a
CChitin-lane project outside this batch.  Per the brief the ecx
difference is NOT stepped around (no inline_ok on Dump, no per-side
expected args), so these two sets stay an honest DIFF until that lane
lands.  The other eleven sets gate out before the g_pChitin deref and
are unaffected.

The other layout DIFF this row surfaced -- ours' CCriticalSection was
52 bytes (vptr + std::recursive_mutex 48) against MFC's 32, drifting
every embedded-CRes member after field_20 by +0x14 -- is FIXED in
compat/mfc_sync.h (heap mutex + reserved CRITICAL_SECTION footprint);
match-init1-demands-pos (flags 0x41 -> 0x141 at [pRes+4], GetDemands
at [pRes+0x40]) flipped EQUAL with that fix.

Layout pinned by the Task 86e/86g tests; entry = CDimmKeyTableEntry
(resRef[8], pRes, nID, field_10, nResType, bUpdated), stride 0x18.
The Python _hash mirror only decides WHERE fixture entries sit relative
to the probe start; both sides execute their own real Hash, so
placement errors surface as ret/writes DIFFs, never silent passes.
"""

import struct

CASE = {
    'name': 'CDimmKeyTable::AddKey',
    'short': 'KeyTable::AddKey',
    'exe': 0x78AEF0,
    'ours': 'CDimmKeyTable::AddKey',
    'convention': 'thiscall',
    'this_class': 'CDimmKeyTable',
    'this_size': 0x24,
    'members': ('m_bInitialized', 'm_nEntries', 'm_pEntries'),
    'field_mapped': False,
    'extra': {
        'dump_orig': 0x785C10,
        'dump_ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
        'extend_orig': 0x78B260,
        'extend_ours': ('map', '?ExtendTable@CDimmKeyTable@@QAEHXZ'),
    },
    'returns': 'u32',
}

ENTRY = struct.Struct('<8sIiHHi')
FILLER_RR = b'MISMATCH'
FILLER_TY = 0x7FFF


def _hash(rr, ntype, n):
    """Mirror of Hash 0x78b650 / src/CDimmKeyTable.cpp -- fixture only."""
    v1 = 1
    v2 = (27 * ntype) & 0xFFFFFFFF
    for k in range(8):
        b = rr[k]
        if b == 0:
            break
        v3 = ((b % 47) << (3 * k)) & 0xFFFFFFFF
        v2 = (v2 + v3) & 0xFFFFFFFF
        v1 = (v1 * (v3 % n)) & 0xFFFFFFFF
    return (v1 + v2) % n


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    n = inp['n']
    this = blk_alloc(0x24)
    # CResRef goes BY VALUE: two dword stack slots.
    rr0 = blk_alloc(4)
    rr1 = blk_alloc(4)
    a1 = blk_alloc(4)
    a2 = blk_alloc(4)
    tbl = blk_alloc(0x18 * n)
    pres = blk_alloc(0x60)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('resRef0', rr0, 4, 'val'),
                 ('resRef1', rr1, 4, 'val'),
                 ('nResType', a1, 4, 'val'),
                 ('nID', a2, 4, 'val')])
    rr = inp['rr'][:8].ljust(8, b'\x00')
    m.set_arg('resRef0', 0, rr[0:4])
    m.set_arg('resRef1', 0, rr[4:8])
    m.set_arg('nResType', 0, struct.pack('<I', inp['ty'] & 0xFFFFFFFF))
    m.set_arg('nID', 0, struct.pack('<i', inp['nid']))

    # Synthetic CRes: dwFlags @+4, m_nResSizeActual @+1C, demands @+40
    # (GetDemands is mov eax,[ecx+0x40]), m_nID @+4C (SetID reads it).
    m.uc.mem_write(pres + 0x04, struct.pack('<I', inp.get('flags', 0)))
    m.uc.mem_write(pres + 0x1C, struct.pack('<I', 0xA55A5A5A))
    m.uc.mem_write(pres + 0x40, struct.pack('<I', inp.get('demands', 0)))
    m.uc.mem_write(pres + 0x4C, struct.pack('<I', inp.get('oldid', 0)))

    h = _hash(rr, inp['ty'] & 0xFFFF, n)
    if inp['fill'] == 'empty':
        filler = ENTRY.pack(bytes(8), 0, -1, 0, 0xFFFF, 0)
    else:
        filler = ENTRY.pack(FILLER_RR, 0, -1, 0, FILLER_TY, 0)
    for i in range(n):
        m.uc.mem_write(tbl + i * 0x18, filler)
    for o, (e_rr, e_ty, e_nid, e_pres) in inp.get('at', ()):
        i = (h + o) % n
        m.uc.mem_write(tbl + i * 0x18,
                       ENTRY.pack(e_rr, pres if e_pres else 0, e_nid, 0,
                                  e_ty, 0))

    m.set_this(off['m_bInitialized'], struct.pack('<I', inp['init']))
    m.set_this(off['m_nEntries'], struct.pack('<I', n))
    m.set_this(off['m_pEntries'], struct.pack('<I', tbl))

    stubs = [
        {'name': 'CDimm::Dump', 'kind': 'code',
         'addr': addrs['dump_' + side], 'conv': 'thiscall',
         'nargs': 3, 'pop': 0xC,
         'default': {'ret': 0}, 'inline_ok': False},
        {'name': 'CDimmKeyTable::ExtendTable', 'kind': 'code',
         'addr': addrs['extend_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}, 'inline_ok': False},
    ]
    if inp.get('ext') == 'okfail':
        stubs[1]['rets'] = [1, 0]
    for s in stubs:
        m.add_stub(s)
    return m


SETS = {
    # arg resRef "" -> FALSE after the (real) Hash, no probe, no writes.
    'arg-empty': dict(n=17, rr=bytes(8), ty=2, nid=7, init=0,
                      fill='empty', at=()),
    # fresh insert into an empty BuildNewTable-style slot (entry nID -1,
    # bInitialized 0): the nID-differs arm runs but the empty resRef gate
    # skips the pRes branch; tail fills the slot.
    'fresh-insert': dict(n=17, rr=b'TEST', ty=2, nid=7, init=0,
                         fill='empty', at=()),
    # empty slot but junk nID AND a live pRes with m_bInitialized 1:
    # the resRef != "" gate must precede the pRes branch -- no Dump, no
    # flag/SetID writes despite demands > 0 planted.
    'insert-junk-id': dict(n=17, rr=b'TEST', ty=2, nid=7, init=1,
                           fill='empty', demands=5, flags=0x41,
                           at=[(0, (bytes(8), 0xFFFF, 0x55AA55AA, 1))]),
    # probe hit on resRef+type with the SAME nID: the whole update arm
    # is skipped; only the tail rewrites (bUpdated 0 -> 1).
    'match-same-id': dict(n=17, rr=b'TEST', ty=2, nid=7, init=1,
                          fill='empty', demands=5, flags=0x41,
                          at=[(0, (b'TEST', 2, 7, 1))]),
    # probe hit, nID differs, bInitialized 0: nID updated, pRes branch
    # skipped (no Dump despite a live pRes with demands > 0).
    'match-new-id-init0': dict(n=17, rr=b'TEST', ty=2, nid=7, init=0,
                               fill='empty', demands=5, flags=0x41,
                               at=[(0, (b'TEST', 2, 3, 1))]),
    # probe hit, nID differs, bInitialized 1 but pRes NULL: skip.
    'match-init1-pres-null': dict(n=17, rr=b'TEST', ty=2, nid=7, init=1,
                                  fill='empty', demands=5, flags=0x41,
                                  at=[(0, (b'TEST', 2, 3, 0))]),
    # probe hit, demands > 0: dwFlags |= 0x100 (0x41 -> 0x141), no Dump,
    # no SetID (m_nID keeps its planted 0x777).
    'match-init1-demands-pos': dict(n=17, rr=b'TEST', ty=2, nid=7, init=1,
                                    fill='empty', demands=5, flags=0x41,
                                    oldid=0x777,
                                    at=[(0, (b'TEST', 2, 3, 1))]),
    # demands == 0: Dump(pRes,1,0) once (stub, compared) + real SetID
    # with old m_nID == 0 -> simple arm, m_nID = nID, no second Dump.
    'match-init1-demands-zero-dump': dict(n=17, rr=b'TEST', ty=2, nid=7,
                                          init=1, fill='empty', demands=0,
                                          flags=0x41, oldid=0,
                                          at=[(0, (b'TEST', 2, 3, 1))]),
    # demands == 0 AND old m_nID != 0: SetID's internal arm zeroes
    # m_nResSizeActual (planted 0xA55A5A5A -> 0) and Dumps AGAIN
    # (pRes,0,0) -- two stub calls with different args.
    'setid-internal-dump': dict(n=17, rr=b'TEST', ty=2, nid=7, init=1,
                                fill='empty', demands=0, flags=0x41,
                                oldid=0x777,
                                at=[(0, (b'TEST', 2, 3, 1))]),
    # nResType 0x10002: the exe masks to 2 BEFORE Hash/compare/store; our
    # USHORT parameter masks identically.  Two adjacent (TEST,2) entries:
    # a side that probed with the unmasked type would walk the full
    # filler slots and reach the OTHER match first, updating a different
    # entry -- a write-address DIFF, i.e. the finding.
    'type-high-bits': dict(n=17, rr=b'TEST', ty=0x10002, nid=7, init=0,
                           fill='full', demands=5, flags=0x41,
                           at=[(0, (b'TEST', 2, 7, 0)),
                               (1, (b'TEST', 2, 7, 0))]),
    # two mismatching occupied slots then a match: two probe steps deep.
    'probe-wrap': dict(n=3, rr=b'TEST', ty=2, nid=7, init=0,
                       fill='full', at=[(0, (b'OTHERRES', 9, 5, 0)),
                                        (1, (b'OTHERRES', 9, 5, 0)),
                                        (2, (b'TEST', 2, 3, 0))]),
    # table full of mismatches -> wrap sets bNotFound -> ExtendTable
    # fails -> FALSE after ONE stub call, no writes anywhere.
    'full-extend-fail': dict(n=2, rr=b'TEST', ty=2, nid=7, init=1,
                             fill='full', ext='fail'),
    # ExtendTable "succeeds" but the stub cannot grow the table: the
    # re-Hash + empty-resref recheck run, the same full table re-probes
    # to a second wrap, the second call fails -> FALSE after TWO calls.
    'full-extend-success-retry': dict(n=2, rr=b'TEST', ty=2, nid=7,
                                      init=1, fill='full', ext='okfail'),
}
