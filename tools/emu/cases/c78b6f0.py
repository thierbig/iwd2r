"""0x78B6F0 CDimmKeyTable::RemoveNonUpdatedEntries (exe) vs ours.

No stack args (exe `ret` 0x78b773; ours `ret` 0x4bcba2). Guards
m_pEntries/m_nEntries (exe re-tests m_nEntries redundantly at 0x78b706;
ours tests once at 0x4bcb33 -- cosmetic, invisible). Per entry, skipping
pEntry-NULL / bUpdated!=0 / pRes-NULL, both sides then do nID = -1
(exe 0x78b723, ours 0x4bcb54) and dispatch on pRes->GetDemands() REAL on
both sides (exe 0x77E550 `mov eax,[ecx+0x40]; ret`; ours ILT 0x411d06 ->
?GetDemands@CRes@@QAEHXZ -- obj external ref, not inlined): >0 arm sets
pRes->dwFlags |= 0x100 (exe or ah,1 at 0x78b733, ours orl $0x100,[ecx+4]
at 0x4bcb67); <=0 arm calls g_pChitin->cDimm.Dump(pRes,1,0) (fake chitin:
exe [0x8CF6D8]+0x542, ours [g_pChitin]+0x542 -- ours lea 0x542(%ecx)
0x4bcb7b, the cDimm offset lives in each side's own code, no fixture
literal) and then CRes::SetID(-1) REAL on both sides (exe 0x77E630
m_nID!=0 -> [pRes+0x1c]=0 + Dump(pRes,0,0) + m_nID=arg, ret 4; ours ILT
0x403c33 -> ?SetID@CRes@@QAEXI@Z).  Unstubbed real callees add no
compared record; the only stub is CDimm::Dump (compared, thiscall 3/12),
which catches BOTH the outer Dump(pRes,1,0) and the inner Dump(pRes,0,0)
from SetID's nonzero-m_nID arm -- the int arg distinguishes them.

Sets: guards (null table / zero count / negative count with a plant that
must stay untouched), skip arms (bUpdated keeps its planted nID; pRes
NULL skipped), >0 arm (incl. already-set 0x100 idempotence), <=0 arm
(demands 0 and negative; SetID with m_nID==0 and !=0 -- the !=0 arm also
zeroes pRes+0x1c, planted 0xA5A5A5A5, and fires the inner Dump(pRes,0,0)).
"""

import struct

CASE = {
    'name': 'CDimmKeyTable::RemoveNonUpdatedEntries',
    'short': 'KeyTable::RemoveNonUpdatedEntries',
    'exe': 0x78B6F0,
    'ours': ('map', '?RemoveNonUpdatedEntries@CDimmKeyTable@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CDimmKeyTable',
    'this_size': 0x24,
    'members': ('m_nEntries', 'm_pEntries'),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'dump_orig': 0x785C10,     # CDimm::Dump(CRes*, int, int)
        'dump_ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
    },
    'returns': 'void',
}

ENTRY = struct.Struct('<8sIiHHi')  # resRef, pRes, nID, field_10, nResType, bUpdated

SCRATCH = 0x40


def _entry(rr, pres, nid, f10, ty, upd):
    return ENTRY.pack(rr[:8].ljust(8, b'\x00'), pres, nid, f10, ty, upd)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    a = lambda n: addrs[n + '_' + side]  # extras keys are stored verbatim
    entries = inp['entries']
    n = inp['n']

    # Identical allocation order both sides keeps pRes/table bump
    # addresses equal so compared Dump args match.
    this = blk_alloc(0x24)
    tbl = blk_alloc(0x18 * max(n, 1))
    res = [blk_alloc(0x50) if e['pres'] else 0 for e in entries]
    chitin = blk_alloc(0x900)   # >= 0x542 + 0x2A8 (CDimm member blob)
    scratch = blk_alloc(SCRATCH)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24, [])

    # Only stub: CDimm::Dump, compared both sides (also fired from inside
    # the real SetID on each side).
    m.add_stub({'name': 'CDimm::Dump', 'kind': 'code', 'addr': a('dump'),
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None] * 3, 'default': {'ret': 0}})

    for i, e in enumerate(entries):
        pres = res[i]
        m.uc.mem_write(tbl + i * 0x18,
                       _entry(e['rr'], pres, e['nid'], e['f10'],
                              e['ty'], e['upd']))
        if pres:
            m.uc.mem_write(pres + 0x4, struct.pack('<I', e['flags']))
            m.uc.mem_write(pres + 0x1C, struct.pack('<I', 0xA5A5A5A5))
            m.uc.mem_write(pres + 0x40, struct.pack('<i', e['demands']))
            m.uc.mem_write(pres + 0x4C, struct.pack('<I', e['mid']))

    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.set_this(off['m_pEntries'], struct.pack('<I', tbl if inp['has_tbl'] else 0))
    m.set_this(off['m_nEntries'], struct.pack('<i', n))
    return m


def _make(entries, n, has_tbl=True):
    return {'entries': entries, 'n': n, 'has_tbl': has_tbl}


def _e(rr, pres, nid, f10, ty, upd, flags=0x2200, demands=0, mid=0):
    return {'rr': RR(rr), 'pres': pres, 'nid': nid, 'f10': f10, 'ty': ty,
            'upd': upd, 'flags': flags, 'demands': demands, 'mid': mid}


RR = lambda s: s.encode().ljust(8, b'\x00')[:8]

SETS = {
    # Guards: nothing may be touched (plants would show as writes).
    'null-table': _make([], 0, has_tbl=False),
    'zero-count': _make([_e(' BAMMRES', True, 7, 0x11, 3, 0,
                            demands=5, mid=0x1234)], 0),
    'neg-count': _make([_e('ANEGRES', True, 9, 0x22, 4, 0,
                           demands=-1, mid=0x1234)], -3),
    # Skip arms + one processed entry: bUpdated keeps nID 7; pRes NULL
    # skipped; e2 goes through the >0 arm.
    'skip-updated': _make([
        _e('SUPDRES', True, 7, 0x11, 1, 1, demands=3, mid=0),
        _e('SNULRES', False, 8, 0x22, 2, 0),
        _e('SGTRES', True, 9, 0x33, 3, 0, flags=0x2200, demands=2, mid=0),
    ], 3),
    # <=0 arm: demands 0 (SetID stores -1, no inner Dump since mid=0) and
    # negative demands (mid!=0 -> pRes+0x1c cleared + inner Dump(pRes,0,0)
    # + m_nID=-1).
    'demands-le0': _make([
        _e('SLE0RES', True, 4, 0x11, 1, 0, demands=0, mid=0),
        _e('SNEGRES', True, 5, 0x22, 2, 0, demands=-2, mid=0x1234),
    ], 2),
    # >0 arm idempotence (0x100 already set) + mixed arms across entries.
    'mixed3': _make([
        _e('MID100R', True, 1, 0x11, 1, 0, flags=0x2311, demands=1, mid=0),
        _e('MIDNZ0R', True, 2, 0x22, 2, 0, demands=0, mid=0x5678),
        _e('MIDNULL', False, 3, 0x33, 3, 1),
    ], 3),
}
