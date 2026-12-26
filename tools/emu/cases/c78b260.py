"""Differential emu case: CDimmKeyTable::ExtendTable (exe 0x78B260).

thiscall, no stack args (exe `ret` 0x78b408; ours `ret` after epilogue).
Shape per the exe listing (0x78b260-0x78b408) and ours' src
(CDimmKeyTable.cpp:137): guards m_pEntries==NULL (je 0x78b26e) /
m_nEntries<=0 (jle 0x78b279) -> FALSE with nothing touched; then
BuildNewTable(m_nEntries + 0x80) runs REAL both sides (exe call 0x78b285;
ours real call) -> its allocation is stubbed with the same bump_new
action as c78b0c0 (exe _malloc 0x7E9772, ours operator new[]
??_U@YAPAXI@Z) so the new table lands at identical bump addresses and
BuildNewTable's whole init write-stream compares byte for byte; NULL ->
FALSE (0x78b3ff, no writes).

Per old entry (stride 0x18): pEntry NULL skip (je 0x78b2ac); both sides
temporarily swap m_nEntries = m_nNewEntries around the Hash call (exe
0x78b2b7/0x78b2c7) and call Hash REAL both sides (exe 0x78b650, ours
real -- inputs identical: same bump entry ptr, zero-extended word
nResType).  Probe loop compares m_pNewEntries[slot].resRef against the
empty CResRef with operator== REAL on the exe (0x78abb0 vs static
0x8c5cf8) and ours' inlined `== ""` compare -- unstubbed, no compared
record.  Insert copies all six entry fields into the new slot (exe
field-by-field dwords/words 0x78b308-0x78b36c; ours one struct
assignment -- granularity may differ in the write SEQ, final state
equal -> EQUAL(state) family per the Task 124 rep-stosd precedent).  If
the new slot's pRes has m_pDimmKeyTableEntry ([pRes+0x10]) non-NULL it
is RELINKED to the new slot address (exe 0x78b370-0x78b386) -- compared,
same bump addresses both sides.  Tail: free old table (inline_ok
no-action stub both sides -- exe cdecl _free 0x7e9689 vs ours sized
delete ??3@YAXPAXI@Z via ILT, Task 130 lesson), swap
m_pEntries/m_nEntries, m_pNewEntries=m_nNewEntries=NULL, return TRUE.

The "bFull == FALSE" UtilAssert arm (0x78b388) needs every new slot
occupied; real BuildNewTable zeroes all slots, so with capacity
n+0x80 > n entries it is structurally unreachable -- not driven.

Sets: guards (null table / zero / negative count, plants untouched),
oom (BuildNewTable alloc fails -> FALSE), plain3 with two entries
sharing resRef+nResType to force a probe collision (second insert walks
to the next slot), withres2 (relink vs NULL back-pointer), mixed4
(bUpdated variety survives the copy -- ExtendTable copies regardless of
bUpdated, unlike RemoveNonUpdatedEntries).
"""

import struct

CASE = {
    'name': 'CDimmKeyTable::ExtendTable',
    'short': 'KeyTable::ExtendTable',
    'exe': 0x78B260,
    'ours': 'CDimmKeyTable::ExtendTable',
    'convention': 'thiscall',
    'this_class': 'CDimmKeyTable',
    'this_size': 0x24,
    'members': ('m_nEntries', 'm_pEntries', 'm_nNewEntries', 'm_pNewEntries'),
    'field_mapped': False,
    'extra': {
        'nw': 0x7E9772,                 # exe _malloc (BuildNewTable alloc)
        'nw_ours': ('map', '??_U@YAPAXI@Z'),
        'free': 0x7E9689,               # exe _free (old table)
        'free_ours': ('map', '??_V@YAXPAX@Z'),
    },
    'returns': 'u32',
}

ENTRY = struct.Struct('<8sIiHHi')  # resRef, pRes, nID, field_10, nResType, bUpdated


def _entry(rr, pres, nid, f10, ty, upd):
    return ENTRY.pack(rr[:8].ljust(8, b'\x00'), pres, nid, f10, ty, upd)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    entries = inp['entries']
    n = inp['n']

    # Identical order both sides keeps table/pRes addresses equal; the
    # new table allocated by the real BuildNewTable continues the same
    # bump sequence on both sides.
    this = blk_alloc(0x24)
    tbl = blk_alloc(0x18 * max(n, 1))
    res = [blk_alloc(0x50) if e['pres'] else 0 for e in entries]

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24, [])

    # BuildNewTable's allocation: same bump_new action both sides so the
    # new-table address and its init write-stream compare.  oom sets
    # ret 0 -> BuildNewTable FALSE -> ExtendTable FALSE.
    stub = {
        'name': 'alloc', 'kind': 'code', 'addr': a('nw'),
        'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
        'action': 'bump_new',
    }
    if inp['oom']:
        stub['default'] = {'ret': 0}
    m.add_stub(stub)

    # Old-table free: flavors differ (exe _free vs ours sized delete),
    # inline_ok keeps it out of the compared stream (Task 130 lesson).
    m.add_stub({'name': 'free', 'kind': 'code', 'addr': a('free'),
                'conv': 'cdecl', 'nargs': 1 if side == 'orig' else 2,
                'pop': 0, 'arg_masks': [None, None][:1 if side == 'orig' else 2],
                'default': {'ret': 0}, 'inline_ok': True})

    for i, e in enumerate(entries):
        pres = res[i]
        m.uc.mem_write(tbl + i * 0x18,
                       _entry(e['rr'], pres, e['nid'], e['f10'],
                              e['ty'], e['upd']))
        if pres:
            # e['back'] = value for [pRes+0x10] m_pDimmKeyTableEntry:
            # 'old0' -> the OLD table slot 0 address (relinked to the new
            # slot), or a raw int (0 = no relink).
            back = tbl if e['back'] == 'old0' else e['back']
            m.uc.mem_write(pres + 0x10, struct.pack('<I', back))
            m.uc.mem_write(pres + 0x40, struct.pack('<i', e['demands']))

    m.set_this(off['m_pEntries'], struct.pack('<I', tbl if inp['has_tbl'] else 0))
    m.set_this(off['m_nEntries'], struct.pack('<i', n))
    return m


def _make(entries, n, has_tbl=True, oom=False):
    return {'entries': entries, 'n': n, 'has_tbl': has_tbl, 'oom': oom}


def _e(rr, pres, nid, f10, ty, upd, back=0, demands=0):
    return {'rr': rr.encode()[:8], 'pres': pres, 'nid': nid, 'f10': f10,
            'ty': ty, 'upd': upd, 'back': back, 'demands': demands}


SETS = {
    # Guards: nothing touched (BuildNewTable never reached).
    'null-table': _make([], 0, has_tbl=False),
    'zero-count': _make([_e('ZERORES', False, 7, 0x11, 1, 0)], 0),
    'neg-count': _make([_e('NEGRES', False, 9, 0x22, 2, 0)], -2),
    # BuildNewTable allocation failure: FALSE, m_pNewEntries/m_nNewEntries
    # untouched (BuildNewTable resets its own fields before failing).
    'oom': _make([_e('OOMRES1', False, 1, 0x11, 1, 0),
                  _e('OOMRES2', False, 2, 0x22, 2, 0),
                  _e('OOMRES3', False, 3, 0x33, 3, 1)], 3, oom=True),
    # Success, no pRes: e0/e1 share resRef+nResType -> same hash, the
    # second insert probes to the next slot (operator== vs empty).
    'plain3': _make([_e('COLLIDE1', False, 1, 0x11, 5, 0),
                     _e('COLLIDE1', False, 2, 0x22, 5, 1),
                     _e('PLAIN3C', False, -3, 0x33, 0xFFFF, 0)], 3),
    # pRes relink: e0's back-pointer points at old slot 0 -> rewritten to
    # the NEW slot address; e1's is NULL -> untouched.
    'withres2': _make([_e('WITHRES1', True, 4, 0x11, 1, 0, back='old0',
                          demands=3),
                       _e('WITHRES2', True, 5, 0x22, 2, 1, back=0,
                          demands=-1)], 2),
    # Mixed arms: bUpdated survives, mixed-case resRefs hash as planted,
    # nResType variety (0xFFFF included).
    'mixed4': _make([_e('MIXUPPER', False, 1, 0x11, 1, 1),
                     _e('MiXlOwEr', True, -7, 0x22, 2, 0),
                     _e('MIXNULLR', False, 3, 0x33, 0xFFFF, 0),
                     _e('MIXLAST', True, 4, 0x44, 7, 1)], 4),
}
