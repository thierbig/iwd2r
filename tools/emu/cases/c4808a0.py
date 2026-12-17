"""0x4808A0 CGameContainer::Marshal(CAreaFileContainer** pp).

    UTIL_ASSERT(pp != NULL);                           (noreturn)
    rec = new CAreaFileContainer();                    (0xC0 bytes)
    UTIL_ASSERT(rec != NULL);
    *pp = rec; memset(rec, 0, 0xC0);                   (exe: two inline
        rep-stosd zero passes; ours: IAT memset calls, stubbed 'fill')
    if (m_nPolygon > 0) {
        pPoints = new CAreaPoint[m_nPolygon];          (exe 0x7FC95B, ours
            ??_U new[]; bump_new stub keeps addresses in step)
        UTIL_ASSERT(pPoints != NULL);
        copy each CPoint (int x/y, stride 8) to WORD x/y (stride 4);
        rec->m_pickPointStart = MarshalPtr(pPoints);   (ours handle; stubbed
            identity to keep the raw pointer, c48adc0 rule)
        rec->m_pickPointCount = m_nPolygon;
    }
    if (m_lstItems.GetCount() > 0) {
        count nodes with non-NULL data; if cnt > 0:
        pItems = new CCreatureFileItem[cnt];           (0x14 each; ours runs
            the MSVC vector-ctor helper -> CCreatureFileItem ctor memsets)
        rec->m_startingItem = MarshalPtr(pItems);
        rec->m_itemCount = cnt;
        for each non-NULL item:
            item.cResRef.GetResRef(entry.m_itemId);    (stub writes 8 bytes)
            3 x entry.m_usageCount = item.GetUsageCount(0..2);
            entry.m_wear = item.m_wear (+0x1E);
            entry.m_dynamicFlags = item.m_flags (+0x20);
    }
    bounding rect: WORD left/top/right-1/bottom-1; containerType; walkTo x/y;
    scriptRes (2 dwords); strncpy(scriptName, this->m_scriptName, 0x20);
    lockDifficulty, dwFlags, trap detection/removal/activated/detected,
    trap origin x/y (WORDs), triggerRange, strncpy(ownedBy, 0x20),
    breakDifficulty, GetResRef(rec->m_keyType).

Layout notes (per-side offsets from ctx, not mapped):
  * The exe CGameContainer is 2-packed: m_lstItems +0x5AE, containerType
    +0x5CA, walkTo +0x5CC, scriptRes +0x864, lock +0x88C, trap +0x892,
    trapOrigin +0x89A, triggerRange +0x8A2, ownedBy +0x8A4, keyType +0x8C4,
    break +0x8CC.  Ours' PDB record drifts (+2 at m_lstItems, +4 at
    walkTo, m_scriptRes at +0x867, tail -0x18).
  * exe::Marshal reads the 32-byte container script name at this+0x86C
    (an unannotated SCRIPTNAME slot between m_scriptRes and m_lockDifficulty
    in the original layout); ours compiles CGameAIBase::m_scriptName at
    this+0x554.  The fixture plants the script-name bytes at each side's
    compiled source offset (0x86C exe / live-PDB ours), the same per-side
    offset convention as the rest of the fixture; the body still writes
    the same record bytes.
  * MarshalPtr is stubbed identity (ret arg0) so the record stores the raw
    points/items pointers the exe stores; the real handle table is out of
    scope for the emulator (same decision as c48adc0).

Fixture list: MFC/compat CList node layout is identical (pNext/pPrev/data
at +0/+4/+8, m_pNodeHead at m_lstItems+4, m_nCount at m_lstItems+0xC);
nodes are planted directly, with NULL data entries skipped by both sides.
Stubs: operator new/op new[] (bump_new), ours memset (fill), strncpy both
sides (IAT ours / code exe, action copy, source masked per side), GetResRef
(scripted 8-byte writes), GetUsageCount (scripted per ability), MarshalPtr,
UtilAssert.  exe _strncpy and ours strncpy both go through the same copy
stub so the record bytes and call args compare directly.

Returns 'void'.  Sets: full, zero-counts, polygon-only, item-holes,
all-null-items (count > 0, present 0), edge-values (full-width 32-byte
names, resrefs, wrap around right/bottom), pp-null (assert).
"""

import struct
from pathlib import Path

from layout import nested_offset, our_offsets

EXE_SCRIPTNAME = 0x86C      # exe container's own script-name slot
EXE_GETRESREF = 0x78AEB0
EXE_GETUSAGE = 0x4E84B0
EXE_NEW = 0x7FC95B
EXE_STRNCPY = 0x7E83A0
EXE_ASSERT = 0x780C00

CASE = {
    'name': 'CGameContainer::Marshal',
    'short': 'Container::Marshal',
    'exe': 0x4808A0,
    'ours': 'CGameContainer::Marshal',
    'convention': 'thiscall',
    'this_class': 'CGameContainer',
    'this_size': 0x900,
    'members': ('m_rBounding', 'm_pPolygon', 'm_nPolygon', 'm_lstItems',
                'm_containerType', 'm_ptWalkToUse', 'm_scriptRes',
                'm_lockDifficulty', 'm_dwFlags', 'm_trapDetectionDifficulty',
                'm_trapRemovalDifficulty', 'm_trapActivated', 'm_trapDetected',
                'm_posTrapOrigin', 'm_triggerRange', 'm_ownedBy',
                'm_keyType', 'm_breakDifficulty', 'm_scriptName'),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'new_orig': EXE_NEW,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'newarr_ours': ('map', '??_U@YAPAXI@Z'),
        'marshalptr_ours': ('map', '?MarshalPtr@iwd2r@@YAIPBX@Z'),
        'memset_ours': ('import', 'memset'),
        'strncpy_orig': EXE_STRNCPY,
        'strncpy_ours': ('import', 'strncpy'),
        'getresref_orig': EXE_GETRESREF,
        'getresref_ours': ('map', '?GetResRef@CResRef@@QBEXPAE@Z'),
        'getusage_orig': EXE_GETUSAGE,
        'getusage_ours': ('map', '?GetUsageCount@CItem@@QAEGH@Z'),
        'assert_orig': EXE_ASSERT,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}


def _dwords(data):
    data = bytes(data).ljust(8, b'\0')[:8]
    return [struct.unpack_from('<I', data, 0)[0],
            struct.unpack_from('<I', data, 4)[0]]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = our_offsets(pdb, 'CGameContainer')
        off = {n: o for n, (o, _s) in oo.items()}
        o_scriptname = off['m_scriptName']
        size = max(CASE['this_size'], ctx.get('our_end') or 0)
    else:
        off = ctx['off']['orig']
        o_scriptname = EXE_SCRIPTNAME
        size = CASE['this_size']

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(size)
    pp = blk_alloc(4)
    srcpts = blk_alloc(0x200)
    slots = inp['items']
    nodes = [blk_alloc(12) for _ in slots]
    itemblks = [blk_alloc(0x100) for _ in slots]

    null_pp = bool(inp.get('nullPP'))
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pContainerObject', pp, 4, 'val' if null_pp else 'ref')])
    if null_pp:
        pass                              # zeroed block -> val pushes NULL
    else:
        m.uc.mem_write(pp, struct.pack('<I', 0xEEEEEEEE))

    # --- this fields, per-side offsets -----------------------------------
    m.set_this(off['m_rBounding'],
               struct.pack('<iiii', *inp['bounding']))
    pts = inp['points']
    m.set_this(off['m_pPolygon'],
               struct.pack('<I', srcpts if pts else 0))
    m.set_this(off['m_nPolygon'], struct.pack('<H', len(pts)))
    for i, (x, y) in enumerate(pts):
        m.uc.mem_write(srcpts + i * 8,
                       struct.pack('<ii', x, y))

    lst = off['m_lstItems']
    m.set_this(lst + 0x4, struct.pack('<I', nodes[0] if nodes else 0))
    m.set_this(lst + 0x8, struct.pack('<I', nodes[-1] if nodes else 0))
    m.set_this(lst + 0xC, struct.pack('<I', len(slots)))

    present = [(i, it) for i, it in enumerate(slots) if it is not None]
    for i, it in enumerate(slots):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prev = nodes[i - 1] if i else 0
        data = itemblks[i] if it is not None else 0
        m.uc.mem_write(nodes[i], struct.pack('<III', nxt, prev, data))
    for (i, it), iblk in zip(present, [itemblks[i] for i, _ in present]):
        m.uc.mem_write(iblk + 0x0C, bytes(it['resref']).ljust(8, b'\0')[:8])
        m.uc.mem_write(iblk + 0x1E, struct.pack('<H', it['wear'] & 0xFFFF))
        m.uc.mem_write(iblk + 0x20,
                       struct.pack('<I', it['flags'] & 0xFFFFFFFF))

    m.set_this(off['m_containerType'],
               struct.pack('<H', inp['containerType'] & 0xFFFF))
    wx, wy = inp['walkTo']
    m.set_this(off['m_ptWalkToUse'], struct.pack('<ii', wx, wy))
    m.set_this(off['m_scriptRes'],
               bytes(inp['scriptRes']).ljust(8, b'\0')[:8])
    m.set_this(o_scriptname,
               bytes(inp['scriptName']).ljust(0x20, b'\0')[:0x20])
    m.set_this(off['m_lockDifficulty'],
               struct.pack('<H', inp['lockDifficulty'] & 0xFFFF))
    m.set_this(off['m_dwFlags'],
               struct.pack('<I', inp['dwFlags'] & 0xFFFFFFFF))
    m.set_this(off['m_trapDetectionDifficulty'],
               struct.pack('<H', inp['trapDetection'] & 0xFFFF))
    m.set_this(off['m_trapRemovalDifficulty'],
               struct.pack('<H', inp['trapRemoval'] & 0xFFFF))
    m.set_this(off['m_trapActivated'],
               struct.pack('<H', inp['trapActivated'] & 0xFFFF))
    m.set_this(off['m_trapDetected'],
               struct.pack('<H', inp['trapDetected'] & 0xFFFF))
    tx, ty = inp['trapOrigin']
    m.set_this(off['m_posTrapOrigin'], struct.pack('<ii', tx, ty))
    m.set_this(off['m_triggerRange'],
               struct.pack('<H', inp['triggerRange'] & 0xFFFF))
    m.set_this(off['m_ownedBy'],
               bytes(inp['ownedBy']).ljust(0x20, b'\0')[:0x20])
    m.set_this(off['m_keyType'],
               bytes(inp['keyType']).ljust(8, b'\0')[:8])
    m.set_this(off['m_breakDifficulty'],
               struct.pack('<I', inp['breakDifficulty'] & 0xFFFFFFFF))

    # --- stubs -----------------------------------------------------------
    new_common = {'name': 'operator new', 'kind': 'code', 'conv': 'cdecl',
                  'nargs': 1, 'pop': 0, 'action': 'bump_new'}
    m.add_stub(dict(new_common, addr=addrs['new_orig']))
    m.add_stub(dict(new_common, addr=addrs['new_ours']))
    m.add_stub(dict(new_common, addr=addrs['newarr_ours']))
    # ours stores a MarshalPtr handle; identity keeps the raw pointer equal
    # to the exe's record field (c48adc0 fixture decision).
    m.add_stub({'name': 'iwd2r::MarshalPtr', 'kind': 'code',
                'addr': addrs['marshalptr_ours'], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'ret': 'arg0', 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    m.add_stub({'name': 'strncpy',
                'kind': 'code' if side == 'orig' else 'iat',
                'addr': addrs['strncpy_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'action': 'copy',
                # source is this+m_scriptName / this+m_ownedBy (per-side
                # offsets); destination (the record) and n are compared.
                'arg_masks': [None, 0, None]})
    # GetResRef call stream: one per present item, then this->m_keyType.
    gr_writes = [[(0, _dwords(it['resref']))] for _, it in present]
    gr_writes += [[(0, _dwords(inp['keyType']))]]
    m.add_stub({'name': 'CResRef::GetResRef', 'kind': 'code',
                'addr': addrs['getresref_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # this is the CGameContainer cResRef sub-object on the last
                # call (per-side offset); destination compares.
                'arg_masks': [0, None],
                'rets_writes': gr_writes})
    usage = [u for _, it in present for u in it['usage']]
    m.add_stub({'name': 'CItem::GetUsageCount', 'kind': 'code',
                'addr': addrs['getusage_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'rets': usage})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m


def _item(resref=b'AMUL03', usage=(1, 2, 3), wear=0x5A5A,
          flags=0x0BADF00D):
    return dict(resref=resref, usage=tuple(usage), wear=wear, flags=flags)


SETS = {
    'set1-full': dict(
        points=[(100, 200), (-5, 0x7FFF), (0x12345678, -2)],
        items=[_item(b'AMUL03', (1, 2, 3), 0x11, 0x11223344),
               _item(b'IWDAGGER', (0xFFFF, 0, 0x1234), 0xFFEE, 0x80000000),
               _item(b'', (7, 8, 9), 0, 0xFFFFFFFF)],
        bounding=(10, 20, 330, 210), containerType=4, walkTo=(123, 456),
        scriptRes=b'AR1000', scriptName=b'CONTAINER1',
        lockDifficulty=0x1234, dwFlags=0x87654321,
        trapDetection=30, trapRemoval=25, trapActivated=1, trapDetected=0,
        trapOrigin=(100, 120), triggerRange=0x4000,
        ownedBy=b'OWNER01', keyType=b'KEY00001',
        breakDifficulty=0xCAFEBABE),
    'set2-zero-counts': dict(
        points=[], items=[], bounding=(0, 0, 0, 0), containerType=0,
        walkTo=(0, 0), scriptRes=b'', scriptName=b'',
        lockDifficulty=0, dwFlags=0, trapDetection=0, trapRemoval=0,
        trapActivated=0, trapDetected=0, trapOrigin=(0, 0),
        triggerRange=0, ownedBy=b'', keyType=b'', breakDifficulty=0),
    'set3-polygon-only': dict(
        points=[(1, 2), (3, 4)], items=[], bounding=(1, 2, 3, 4),
        containerType=1, walkTo=(5, 6), scriptRes=b'POLY0001',
        scriptName=b'POLY', lockDifficulty=2, dwFlags=3,
        trapDetection=4, trapRemoval=5, trapActivated=6, trapDetected=7,
        trapOrigin=(8, 9), triggerRange=10, ownedBy=b'OWNED', keyType=b'KEY1',
        breakDifficulty=11),
    'set4-item-holes': dict(
        points=[], items=[_item(b'A1'), None, _item(b'B2B2', (4, 5, 6), 7, 8),
                          None, _item(b'C3C3C3C3', (9, 10, 11), 12, 13)],
        bounding=(100, 100, 200, 200), containerType=2, walkTo=(0, 0),
        scriptRes=b'ITEMS001', scriptName=b'ITEMHOLES',
        lockDifficulty=0, dwFlags=0x10, trapDetection=0, trapRemoval=0,
        trapActivated=0, trapDetected=0, trapOrigin=(0, 0),
        triggerRange=0, ownedBy=b'', keyType=b'', breakDifficulty=0),
    'set5-all-null-items': dict(
        points=[], items=[None, None, None], bounding=(0, 0, 0, 0),
        containerType=3, walkTo=(1, 2), scriptRes=b'NULLLIST',
        scriptName=b'NULL', lockDifficulty=0, dwFlags=0,
        trapDetection=0, trapRemoval=0, trapActivated=0, trapDetected=0,
        trapOrigin=(0, 0), triggerRange=0, ownedBy=b'', keyType=b'',
        breakDifficulty=0),
    'set6-edge-values': dict(
        points=[(-1, -1), (0xFFFF, 0), (0, 0xFFFF), (65535, 65535)],
        items=[_item(b'ABCDEFGH', (0xFFFF, 0xFFFF, 0xFFFF), 0xFFFF,
                     0xFFFFFFFF),
               _item(b'12345678', (0, 0x8000, 0x7FFF), 0, 0)],
        bounding=(-1, -1, 0, 0), containerType=0xFFFF,
        walkTo=(0xFFFF, -0x8000), scriptRes=b'\xff' * 8,
        scriptName=b'A' * 0x20, lockDifficulty=0xFFFF,
        dwFlags=0xFFFFFFFF, trapDetection=0xFFFF, trapRemoval=0xFFFF,
        trapActivated=0xFFFF, trapDetected=0xFFFF,
        trapOrigin=(-32768, 32767), triggerRange=0xFFFF,
        ownedBy=b'B' * 0x20, keyType=b'\x80' * 8,
        breakDifficulty=0x7FFFFFFF),
    'set7-pp-null': dict(
        points=[(1, 2)], items=[_item()], bounding=(0, 0, 0, 0),
        containerType=0, walkTo=(0, 0), scriptRes=b'', scriptName=b'',
        lockDifficulty=0, dwFlags=0, trapDetection=0, trapRemoval=0,
        trapActivated=0, trapDetected=0, trapOrigin=(0, 0),
        triggerRange=0, ownedBy=b'', keyType=b'', breakDifficulty=0,
        nullPP=True),
}
