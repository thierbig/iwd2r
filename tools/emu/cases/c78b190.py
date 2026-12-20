"""0x78B190 CDimmKeyTable::DestroyTable(this, CDimm* dimm).

Tears the synthetic key table down: guard on m_pEntries != NULL and
m_nEntries > 0 (signed), then per entry reset resRef = "" (exe INLINES the
CResRef op= with its lowercase->uppercase loop @0x78b1xx; ours CALLS
CResRef::operator=(const char*) ??4CResRef@@QAE?AV0@PBD@Z via ILT 0x407347
-- real code both sides, both write the same bytes, so no stub there and
the unstubbed call adds no compared record), and when pRes != NULL:
CDimm::Dump(pRes, 1, 0) (exe direct call 0x785c10; ours direct via ILT
0x401dcf to ?Dump@CDimm@@QAEHPAVCRes@@HH@Z), pRes->m_pDimmKeyTableEntry
= 0 ([pRes+0x10]), then the virtual deleting destructor through vtable
slot +4 (push 1, call [eax+4] both sides).  Tail: table freed -- exe
cdecl _free 0x7e9689 (nargs 1) vs ours sized cdecl delete ??3@YAXPAXI@Z
(nargs 2, push 0x18 + ptr, ILT 0x404b33) -- the two free flavors differ in
arity and are stubbed inline_ok no-action on both sides (Task 130 lesson:
a compared free stub surfaces spurious frees; here the frees are genuinely
different CRT entry points so they are dropped and the observable claim is
the m_pEntries/m_nEntries reset, which stays compared).

dimm arrives as ONE stack arg (exe ret 4; ours
?DestroyTable@CDimmKeyTable@@QAEXPAVCDimm@@@Z) and is only ever `this` for
the Dump call, so a 4-byte never-dereffed block stands in for the CDimm.

Every pRes is a fake 0x50-byte object: [pRes] -> a 0x10-byte fake vtable
filled with 0xcc tripwire except slot +4 = the deleting-dtor stub target
(bump address, same name 'CRes::~CRes(deleting)' compared on both sides).
The planted m_pDimmKeyTableEntry ([pRes+0x10] = 0x30001) and the
mixed-case resRefs make the zeroing writes and the op= uppercase transform
observable (bUpdated is planted 1 on some entries and MUST survive:
neither side resets it -- a reset would surface as a state DIFF, which is
the finding).

The exe's per-entry pEntry NULL check (add esi,[ebp+0x10]; je) is
unreachable for a non-NULL base and is not driven; the write granularity
differs (exe two word stores field_10/nResType vs ours one fused dword
0xffff0000 @0x4bc623), so EQUAL(state) is the expected verdict shape
(Task 124 rep-stosd precedent).
"""

import struct

CASE = {
    'name': 'CDimmKeyTable::DestroyTable',
    'short': 'KeyTable::DestroyTable',
    'exe': 0x78B190,
    'ours': 'CDimmKeyTable::DestroyTable',
    'convention': 'thiscall',
    'this_class': 'CDimmKeyTable',
    'this_size': 0x24,
    'members': ('m_nEntries', 'm_pEntries'),
    'field_mapped': False,
    'extra': {
        'dump': 0x785C10,
        'dump_ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
        'free': 0x7E9689,
        'free_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
}

ENTRY = struct.Struct('<8sIiHHi')


def _entry(rr, p_res, nid, f10, ty, upd):
    return ENTRY.pack(rr[:8].ljust(8, b'\x00'), p_res, nid, f10, ty, upd)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    n = inp['n']
    this = blk_alloc(0x24)
    tbl = blk_alloc(0x18 * max(n, 1))
    dimm = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('dimm', dimm, 4, 'ref')])

    # Per-entry fake CRes objects (fixed order -> same bump addresses on
    # both sides), then stub scratch + the fake deleting-dtor target.
    res_of = {}
    vt_of = {}
    for i, e in enumerate(inp['entries']):
        if e['has_res']:
            res_of[i] = blk_alloc(0x50)
            vt_of[i] = blk_alloc(0x10)
    scratch = blk_alloc(0x40)
    dtor = blk_alloc(0x10)          # fake deleting-dtor target (never runs)

    m.add_stub({'name': 'Dump', 'kind': 'code', 'addr': a('dump'),
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None] * 3, 'default': {'ret': scratch}})
    m.add_stub({'name': 'CRes::~CRes(deleting)', 'kind': 'code', 'addr': dtor,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None], 'default': {'ret': scratch}})
    m.add_stub({'name': 'free', 'kind': 'code', 'addr': a('free'),
                'conv': 'cdecl', 'nargs': 1 if side == 'orig' else 2,
                'pop': 0, 'arg_masks': [None, None][:1 if side == 'orig' else 2],
                'default': {'ret': scratch}, 'inline_ok': True})

    for i, e in enumerate(inp['entries']):
        p_res = res_of.get(i, 0)
        m.uc.mem_write(tbl + i * 0x18,
                       _entry(e['rr'], p_res, e['nid'], e['f10'], e['ty'],
                              e['upd']))
        if p_res:
            m.uc.mem_write(res_of[i], struct.pack('<I', vt_of[i]))
            m.uc.mem_write(res_of[i] + 0x10, struct.pack('<I', 0x30001))
            m.uc.mem_write(vt_of[i], b'\xcc' * 0x10)
            m.uc.mem_write(vt_of[i] + 4, struct.pack('<I', dtor))

    m.set_this(off['m_pEntries'],
               struct.pack('<I', tbl if inp['has_tbl'] else 0))
    m.set_this(off['m_nEntries'], struct.pack('<i', n))
    return m


def _make(entries, n, has_tbl=True):
    return {'entries': entries, 'n': n, 'has_tbl': has_tbl}


SETS = {
    'null-table':
        _make([], 0, has_tbl=False),
    'zero-count':
        _make([{'has_res': False, 'rr': b'RES00001', 'nid': 0x1234,
                'f10': 7, 'ty': 0x22, 'upd': 0}], 0),
    'neg-count':
        _make([{'has_res': False, 'rr': b'RES00002', 'nid': 0x5678,
                'f10': 7, 'ty': 0x22, 'upd': 0}], -5),
    'plain3':
        _make([{'has_res': False, 'rr': b'reSrEf03', 'nid': 0x1111,
                'f10': 3, 'ty': 0x33, 'upd': 1},
               {'has_res': False, 'rr': b'RES00004', 'nid': 0x2222,
                'f10': 4, 'ty': 0x44, 'upd': 0},
               {'has_res': False, 'rr': b'MiXeD005', 'nid': 0x3333,
                'f10': 5, 'ty': 0x55, 'upd': 1}], 3),
    'withres2':
        _make([{'has_res': True, 'rr': b'RES00006', 'nid': 0x4444,
                'f10': 6, 'ty': 0x66, 'upd': 1},
               {'has_res': True, 'rr': b'rEs00007', 'nid': 0x5555,
                'f10': 7, 'ty': 0x77, 'upd': 1}], 2),
    'mixed4':
        _make([{'has_res': True, 'rr': b'RES00008', 'nid': 0x6666,
                'f10': 8, 'ty': 0x88, 'upd': 1},
               {'has_res': False, 'rr': b'RES00009', 'nid': 0x7777,
                'f10': 9, 'ty': 0x99, 'upd': 0},
               {'has_res': True, 'rr': b'mIx00010', 'nid': 0x8888,
                'f10': 10, 'ty': 0x1010, 'upd': 1},
               {'has_res': False, 'rr': b'RES00011', 'nid': 0x9999,
                'f10': 11, 'ty': 0x1111, 'upd': 0}], 4),
}
