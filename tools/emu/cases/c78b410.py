"""0x78B410 CDimmKeyTable::FindKey(this, const CResRef&, nResType, bWarning).

Hash-table lookup with linear probing.  Exe arms (0x78b410 listing):

- resRef == "" (operator== 0x78abb0 against the "" literal 0x8c5cf8)
  -> NULL before the hash is ever taken.
- hash = Hash(resRef, nResType) (0x78b650, real code both sides);
  probe = hash.
- Loop head 0x78b474: done flag set -> NULL (full wrap without a hit;
  the done path exits WITHOUT consulting bWarning).
- entry.nResType (WORD at +0x12, zero-extended) != nResType -> mismatch.
- else resRef dwords [+0]/[+4] differ -> mismatch (type hit, name miss).
- HIT 0x78b4ce -> &m_pEntries[probe].
- mismatch -> if entry.resRef == "" (empty slot): bWarning == 0 -> NULL;
  else the exe builds "Could Not Find Resource: ..." through
  g_pChitin->TranslateType and discards it -- our port keeps that branch
  empty (NOTE in src/CDimmKeyTable.cpp), a documented divergence absorbed
  here with inline_ok stubs on the exe-side callees only.
- probe++ with wrap to 0; probe == hash -> done -> NULL.

Layout pinned by the Task 86e/86g tests; entry = CDimmKeyTableEntry
(resRef[8], pRes, nID, field_10, nResType, bUpdated), stride 0x18.
StartEngine owns the real table, so the fixture plants a synthetic table
blob in `this` via m.uc.mem_write (c405f60 idiom; planted writes are not
recorded).  The Python _hash mirror only decides WHERE fixture entries
sit relative to the probe start; placement errors surface as ret DIFFs,
not as silent passes, because both sides execute their own real Hash.

The type-high-bits set probes a width question the source leaves open:
the exe reads the FULL 32-bit nResType (ebx) and compares it against the
zero-extended WORD (never equal for inputs > 0xFFFF) and seeds Hash with
the full dword; our port declares USHORT nResType, so the compiled code
either truncates (-> it would hit the planted match) or carries the full
width (-> NULL like the exe).  A DIFF here is the finding, not noise.
"""

import struct

CASE = {
    'name': 'CDimmKeyTable::FindKey',
    'short': 'KeyTable::FindKey',
    'exe': 0x78B410,
    'ours': 'CDimmKeyTable::FindKey',
    'convention': 'thiscall',
    'this_class': 'CDimmKeyTable',
    'this_size': 0x24,
    'members': ('m_nEntries', 'm_pEntries'),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}

ENTRY = struct.Struct('<8sIiHHi')
FILLER_RR = b'ZZZZZZZ1'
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
    rrblk = blk_alloc(8)
    a1 = blk_alloc(4)
    a2 = blk_alloc(4)
    tbl = blk_alloc(0x18 * n)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('resRef', rrblk, 8, 'ref'),
                 ('nResType', a1, 4, 'val'),
                 ('bWarning', a2, 4, 'val')])
    rr = inp['rr'][:8].ljust(8, b'\x00')
    m.set_arg('resRef', 0, rr)
    m.set_arg('nResType', 0, struct.pack('<I', inp['ty'] & 0xFFFFFFFF))
    m.set_arg('bWarning', 0, struct.pack('<I', inp['warn']))

    h = _hash(rr, inp['ty'] & 0xFFFFFFFF, n)
    for i in range(n):
        if inp['match_all']:
            e_rr, e_ty = rr, inp['ty'] & 0xFFFF
        else:
            e_rr, e_ty = FILLER_RR, FILLER_TY
        m.uc.mem_write(tbl + i * 0x18, ENTRY.pack(e_rr, 0, 0, 0, e_ty, 0))
    for o, (e_rr, e_ty) in inp['at']:
        i = (h + o) % n
        m.uc.mem_write(tbl + i * 0x18, ENTRY.pack(e_rr, 0, 0, 0, e_ty, 0))

    m.set_this(off['m_nEntries'], struct.pack('<I', n))
    m.set_this(off['m_pEntries'], struct.pack('<I', tbl))

    if side == 'orig':
        # Warning arm (0x78b4ec) is exe-only: it builds the message
        # through g_pChitin and discards it.  Plant a fake g_pChitin
        # whose vtable slot +0x4c is the call site itself (0x78b6ed) and
        # stub every callee the arm reaches (ret n verified per callee
        # in the listing); all inline_ok so the cosmetic calls drop out
        # of the comparison.
        obj = blk_alloc(4)
        vtbl = blk_alloc(0x50)
        scratch = blk_alloc(0x40)
        m.uc.mem_write(obj, struct.pack('<I', vtbl))
        m.uc.mem_write(vtbl + 0x4C, struct.pack('<I', 0x78B6ED))
        m.uc.mem_write(0x8CF6D8, struct.pack('<I', obj))
        for name, addr, conv, nargs, pop in (
                ('CString::CString',  0x7FCD57, 'thiscall', 1, 4),
                ('virtual 0x78b6ed',  0x78B6ED, 'thiscall', 2, 8),
                ('warn-cdecl-a',      0x7FCED7, 'cdecl', 3, 0xC),
                ('warn-cdecl-b',      0x7FCE63, 'cdecl', 3, 0xC),
                ('warn-cdecl-c',      0x7FCDFD, 'cdecl', 3, 0xC),
                ('warn-cmp',          0x7FCD07, 'thiscall', 1, 4),
                ('CString::~CString', 0x7FCC1A, 'thiscall', 0, 0),
                ('warn-2arg',         0x7E7A54, 'cdecl', 2, 0)):
            m.add_stub({'name': name, 'kind': 'code', 'addr': addr,
                        'conv': conv, 'nargs': nargs, 'pop': pop,
                        'default': {'ret': scratch}, 'inline_ok': True})
    return m


SETS = {
    # arg resRef "" -> NULL before hashing (bWarning irrelevant).
    'arg-empty': dict(n=17, rr=bytes(8), ty=2, warn=0, match_all=False,
                      at=()),
    # arg resRef "" with bWarning set: the early-out precedes the
    # warning arm, still NULL.
    'arg-empty-warn': dict(n=17, rr=bytes(8), ty=2, warn=1,
                           match_all=False, at=()),
    # direct hit at the hash slot (7-byte resref, NUL-terminated).
    'hit-direct': dict(n=17, rr=b'TEST', ty=2, warn=0, match_all=True,
                       at=()),
    # full 8-char resref: all eight Hash iterations run.
    'hit-full8': dict(n=17, rr=b'ABCDEFGH', ty=2, warn=0, match_all=True,
                      at=()),
    # probe 1: type mismatch (3 != 2), non-empty slot -> probe 2 hits.
    'probe-type-mismatch': dict(n=17, rr=b'TEST', ty=2, warn=0,
                                match_all=False,
                                at=[(0, (b'TEST', 3)), (1, (b'TEST', 2))]),
    # probe 1: type matches, resref differs -> probe 2 hits (the d0/d1
    # compare arm).
    'probe-resref-mismatch': dict(n=17, rr=b'TEST', ty=2, warn=0,
                                  match_all=False,
                                  at=[(0, (b'OTHERRES', 2)),
                                      (1, (b'TEST', 2))]),
    # every slot occupied and mismatching -> full wrap -> done -> NULL.
    'wrap-full': dict(n=2, rr=b'TEST', ty=2, warn=0, match_all=False,
                      at=()),
    # same, bWarning set: the done path exits WITHOUT the warning arm.
    'wrap-full-warn': dict(n=2, rr=b'TEST', ty=2, warn=1, match_all=False,
                           at=()),
    # probe lands on a zeroed (empty) slot with bWarning set: the exe
    # walks the stubbed warning arm and returns NULL; our port's branch
    # is empty and returns NULL (documented divergence, cpp NOTE).
    'miss-empty-warn': dict(n=17, rr=b'TEST', ty=2, warn=1,
                            match_all=False, at=[(0, (bytes(8), 0))]),
    # empty slot, bWarning clear -> straight NULL on both sides.
    'miss-empty-nowarn': dict(n=17, rr=b'TEST', ty=2, warn=0,
                              match_all=False, at=[(0, (bytes(8), 0))]),
    # nResType 0x10002 with a planted (TEST, 2) match at the hash slot:
    # the exe compares the full 32-bit arg (never equal) -> NULL; a
    # truncating port would hit.  DIFF here = FINDING (width).
    'type-high-bits': dict(n=17, rr=b'TEST', ty=0x10002, warn=0,
                           match_all=False, at=[(0, (b'TEST', 2))]),
}
