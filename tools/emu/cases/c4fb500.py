"""0x4FB500 CMessageContainerItems::MarshalMessage(BYTE** pData, DWORD* dwSize).

    UTIL_ASSERT(pData && dwSize);                      (never fires)
    do { rc = GetShare(m_targetId, 0, &pObject, -1); }
    while (rc == SHARED(4) || rc == DENIED(5));
    if (rc != SUCCESS(0)) { *dwSize = 0; return; }     (0x4FB4B4, no ReleaseShare)
    wire[0] = pObject->m_remotePlayerID;               (+0x62 vanilla / +0x6C ours)
    wire[4] = pObject->m_remoteObjectID;               (+0x66 / +0x70)
    ReleaseShare(m_targetId, 0, -1);
    *dwSize = 0xC;
    for i in [0, m_nItems):                            (size pass, holes skipped)
        if m_pItems[i]: *dwSize += 2 + (resref_len & 0xff) + 0xD
    UTIL_ASSERT(STATICBUFFERSIZE >= *dwSize);          (never fires)
    wire[8]  = (WORD) m_nItems;                        (this+0xC both sides)
    wire[10] = (SHORT) present_count;
    off = 0xC;
    for i in [0, m_nItems):                            (wire pass)
        if m_pItems[i]:
            wire[off] = (WORD) i;
            wire[off+2] = (BYTE) len;                  (tmp.CopyToString(&cstr);
              exe copies pItem->cResRef item+0xC into a stack temp via ctor
              0x78A960 + operator= 0x78AC30 -- NATIVE, stack writes dropped;
              ours assigns the copy with no call token, waiver w121-msg2.
              CopyToString is inline_ok: exe `this` is the stack temp, ours'
              is pItem+8 -- location bookkeeping, the observed bytes come
              from the stub's per-entry rdata script)
            memcpy(wire+off+3, cstr.GetBuffer(len), len);   (vanilla inline
              rep movsd+movsb; ours: GetBuffer + imported memcpy IAT)
            wire[off+3+len]  = (WORD) pItem->GetUsageCount(0);   (stub ECX =
              pItem both sides; three scripted answers per entry)
            wire[off+5+len]  = (WORD) pItem->GetUsageCount(1);
            wire[off+7+len]  = (WORD) pItem->GetUsageCount(2);
            wire[off+9+len]  = (WORD) pItem->m_wear;   (item+0x1E vanilla /
              item+0x1A ours -- read unobserved, seeded per side)
            wire[off+11+len] = pItem->m_flags;         (item+0x20 / item+0x1C)
            off += 0xC + len;
    UTIL_ASSERT(off == *dwSize);                       (never fires)
    ~cstr()

Evidence 4FB500.md; test tests/test_message_container.cpp (three-slot list
with the middle slot NULL).  Size formula 0xC + sum over present slots of
(0xD + resref length); an unresolved target writes *dwSize = 0 and nothing
else.  CopyToString/GetBuffer are scripted in CALL order: the size pass
consumes one CopyToString per present entry first, then the wire pass
repeats the same writes, so the write script is per-entry twice and the
GetBuffer script once.  this is allocated 0x20 both sides (exe ends 0x12,
ours 0x14).  Item blocks and the m_pItems array are heap blocks allocated
in the same order both sides, so pItem addresses are identical; the exe's
native CResRef::operator= reads pItem+0xC unobserved.

Returns 'void' -- EAX is not part of the contract.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern).  The hand pins this case
# carried before (m_pObjectGame 0x17EC, m_cObjectArray 0x3690) were right
# for the 2026-12-03 build but rotted when main landed the CChitin pack(2)
# (532e51c32) and MFC-order CList (ae989a6df) fixes: ours' real offsets
# moved (m_pObjectGame to 0x1C54 -- now IDENTICAL to the exe's --
# m_cObjectArray to 0x36DC) and the stale seeds zeroed ours' game pointer.
# layout.our_offsets with the max-index-wins PDB pick (c552f532a) returns
# exactly the linked codegen's immediates and self-heals future layout
# work.
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER = {'orig': 0x62, 'ours': 0x6C}
POBJ_OBJECT = {'orig': 0x66, 'ours': 0x70}
ITEM_CRESREF = {'orig': 0xC, 'ours': 0x8}
ITEM_WEAR = {'orig': 0x1E, 'ours': 0x1A}
ITEM_FLAGS = {'orig': 0x20, 'ours': 0x1C}

CASE = {
    'name': 'CMessageContainerItems::MarshalMessage',
    'short': 'CMessageContainerItems::Marshal',
    'exe': 0x4FB500,
    'ours': 'CMessageContainerItems::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageContainerItems',
    'this_size': 0x20,                      # exe ends 0x12, ours 0x14
    'members': ('m_targetId', 'm_sourceId', 'm_nItems', 'm_pItems'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'copytostring_orig': 0x78A9F0,
              'copytostring_ours': ('map',
                                    '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
              'getusage_orig': 0x4E84B0,
              'getusage_ours': ('map', '?GetUsageCount@CItem@@QAEGH@Z'),
              'getbuffer_orig': 0x7FCFFE,
              'getbuffer_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
              'ctor_ours': ('map', '??0CString@@QAE@XZ'),
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
              'memcpyiat_ours': ('import', 'memcpy'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_array = layout.our_offsets(
            pdb, 'CInfGame')['m_cObjectArray'][0]
        game_shift = GAME_ARRAY_ORIG - game_array
    else:
        chitin_game, game_array = CHITIN_GAME_ORIG, GAME_ARRAY_ORIG
        game_shift = 0
    BLK_PTR[0] = BLK_LO
    slots = inp['slots']
    present = [(i, it) for i, it in enumerate(slots) if it is not None]
    buf_need = 0x20 + 0xC + sum(0xD + len(it['resref']) for _, it in present)
    this = blk_alloc(0x20)
    ppdata = blk_alloc(max(0x40, buf_need))
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    pobj = blk_alloc(0x78)
    arr = blk_alloc(max(4, 4 * len(slots)))          # m_pItems target
    items = [blk_alloc(0x30) for _ in present]       # one CItem per entry
    rblks = [blk_alloc(8 + len(it['resref'])) for _, it in present]
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x20,
                [('ppData', ppdata, max(0x40, buf_need), 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.set_this(off['m_nItems'], struct.pack('<H', len(slots)))
    m.set_this(off['m_pItems'], struct.pack('<I', arr))
    for iblk, (_, it) in zip(items, present):   # same addresses both sides
        m.uc.mem_write(iblk + ITEM_CRESREF[side], b'\x99' * 8)
        m.uc.mem_write(iblk + ITEM_WEAR[side], struct.pack('<H', it['wear']))
        m.uc.mem_write(iblk + ITEM_FLAGS[side],
                       struct.pack('<I', it['flags'] & 0xFFFFFFFF))
    for (i, it), iblk in zip(present, items):
        m.uc.mem_write(arr + 4 * i, struct.pack('<I', iblk))
    for (i, it), rblk in zip(present, rblks):
        m.uc.mem_write(rblk, struct.pack('<I', len(it['resref'])))
        m.uc.mem_write(rblk + 8, it['resref'])
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + POBJ_PLAYER[side], struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pobj + POBJ_OBJECT[side], struct.pack('<i', inp['objectId']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    hit = {'writes': [(2, [pobj])], 'ret': 0}
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['getshare_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'default': hit if inp['hit'] else {'ret': 2},
                'arg_masks': [None, None, 0xFF, None, None]})
    if inp['retry']:
        m.add_stub({'name': 'CGameObjectArray::GetShare retry', 'kind': 'code',
                    'addr': addrs['getshare_' + side], 'conv': 'thiscall',
                    'nargs': 4, 'pop': 16, 'rets': [5], 'default': hit,
                    'arg_masks': [None, None, 0xFF, None, None]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})
    # CopyToString fires once per present entry in the size pass, then once
    # more per entry in the wire pass: script per-entry writes twice.
    per_entry = [(0, [rblk + 8]) for rblk in rblks]
    cts = {'name': 'CResRef::CopyToString', 'kind': 'code',
           'addr': addrs['copytostring_' + side], 'conv': 'thiscall',
           'nargs': 1, 'pop': 4, 'default': {'ret': 0},
           'inline_ok': True}
    if rblks:
        cts['default']['writes'] = [(0, [rblks[-1] + 8])]
        cts['rets_writes'] = [list(per_entry), list(per_entry)]
        cts['rets'] = [0] * (2 * len(rblks))
    m.add_stub(cts)
    m.add_stub({'name': 'CItem::GetUsageCount', 'kind': 'code',
                'addr': addrs['getusage_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'rets': [u for it in (it for _, it in present)
                         for u in (it['u0'], it['u1'], it['u2'])],
                'arg_masks': [0xFFFFFFFF]})
    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                'addr': addrs['getbuffer_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'rets': [rblk + 8 for rblk in rblks]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


def _slot(resref, u0=0x1111, u1=0x2222, u2=0x3333, wear=0x5A5A,
          flags=0x0BADF00D):
    return dict(resref=resref, u0=u0, u1=u1, u2=u2, wear=wear, flags=flags)


SETS = {
    # three slots, middle NULL: header counts + both present entries
    'set1-sparse': dict(slots=[_slot(b'AMUL03'), None, _slot(b'SW01')],
                        targetId=0x1234, playerId=0xAAAA, objectId=0x3333,
                        hit=True, retry=False),
    # miss: *dwSize = 0, immediate return, no ReleaseShare / wire writes
    'set2-miss': dict(slots=[_slot(b'AMUL03')], targetId=0x1234,
                      playerId=0xBEEF, objectId=-700, hit=False, retry=False),
    # DENIED once then SUCCESS
    'set3-retry-denied': dict(slots=[_slot(b'AB')], targetId=-2,
                              playerId=0x7FFFFFFF, objectId=-0x80000000,
                              hit=True, retry=True),
    # every slot NULL: size 0xC, header only, present count 0
    'set4-all-holes': dict(slots=[None, None, None, None], targetId=0x99,
                           playerId=-5, objectId=0x7F001, hit=True,
                           retry=False),
    # zero-slot container: same header-only shape
    'set5-no-slots': dict(slots=[], targetId=0, playerId=0, objectId=-1,
                          hit=True, retry=False),
    # empty + odd + full-width resrefs across the entries
    'set6-lengths': dict(slots=[_slot(b''), None, _slot(b'ODD'),
                                _slot(b'AX1X2X3X')],
                         targetId=0x11, playerId=0x2222, objectId=-3,
                         hit=True, retry=False),
}
