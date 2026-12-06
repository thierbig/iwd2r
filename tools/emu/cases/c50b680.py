"""0x50B680 CMessageSpriteEquipment::MarshalMessage(BYTE** pData, DWORD* dwSize).

    UTIL_ASSERT(pData && dwSize);                      (never fires)
    do { rc = GetShare(m_targetId, 0, &pObject, -1); }
    while (rc == SHARED(4) || rc == DENIED(5));
    if (rc != SUCCESS(0)) { *dwSize = 0; return; }     (no ReleaseShare)
    wire[0:4]   = pObject->m_remotePlayerID;           (pobj+0x62 exe / +0x6C ours)
    wire[4:8]   = pObject->m_remoteObjectID;           (pobj+0x66 / +0x70)
    ReleaseShare(m_targetId, 0, -1);
    count = 0; *dwSize = 0xE;
    for slot in 0..50:                                 (size loop)
        if m_items[slot] (this+0xC+4*slot):
            count++; *dwSize += 2;
            CResRef tmp = item->cResRef                (exe: ctor 0x78A960 +
                operator= 0x78AC30 into a stack temp -- runs NATIVE, its writes
                are stack writes which machine.py drops; ours reads item.cResRef
                (item+0xC exe / +0x8 ours) in place -- location drift, see
                CopyToString inline_ok)
            tmp.CopyToString(&cstr);                   (stubbed both sides; exe
                `this` = stack temp, ours' = item.cResRef; the resref bytes and
                length the body actually observes are driven by the stub's
                per-item rdata write -- len lives at rdata-8)
            *dwSize += (cstr.GetLength() & 0xff) + 0xD;   ([rdata-8])
    UTIL_ASSERT(STATICBUFFERSIZE >= *dwSize);          (never fires)
    wire[8:0xA]  = (short) count;
    wire[0xA]    = (BYTE) m_equipment.m_selectedWeapon;   (this+0xD8 BOTH)
    wire[0xB:0xD]= (WORD) m_equipment.m_selectedWeaponAbility; (this+0xDA BOTH)
    wire[0xD:0xF]= (ushort)(BYTE) m_nWeaponSet;        (exe stores a WORD at
        0xD -- byte 0xE := 0; ours stores only the BYTE at 0xD
        (src/CMessage.cpp). Layout drift: exe m_nWeaponSet sits at this+0xE0
        inside the CGameSpriteEquipment interior gap, ours at this+0x138
        (header comment 00E0 = exe truth, PDB = ours); field_mapped bridges.)
    cursor = 0xE;
    for slot in 0..50:                                 (wire loop)
        if m_items[slot]:
            *(ushort*)(wire+cursor) = slot;
            CopyToString again; len = cstr.GetLength();   (full, unmasked)
            wire[cursor+2] = (BYTE) len;
            memcpy(wire+cursor+3, cstr.GetBuffer(len&0xff), len&0xff);
                (vanilla: inline rep movsd+movsb; ours: inline
                `operator const char*` + imported memcpy IAT thunk; the exe
                GetBuffer call is one-sided -- ours' TString-side conversion
                is header-inline -- inline_ok)
            cursor += 3 + len;                         (exe: FULL len, ours:
                masked BYTE -- identical for len<=255, and CResRef carries at
                most 8 chars, so the len>255 divergence is data-unreachable;
                sets keep len<=255 on purpose, do not drive it)
            wire[cursor..+6] = GetUsageCount(0/1/2) as WORDs;  (stub rets
                script the three answers, per item in slot order)
            wire[cursor+6:8]   = item->m_wear;         (item+0x1E exe / +0x1A ours)
            wire[cursor+8:0xC] = item->m_flags;        (item+0x20 / +0x1C)
            cursor += 0xC;
    UTIL_ASSERT(cursor == *dwSize);                    (never fires)
    ~cstr()

Evidence 50B680.md.  14-byte header = remote id pair + count + selected
weapon byte + weapon ability word + weapon set; per item = slot word + len
byte + resref + 3 usage words + wear word + flags dword.  Zero-item runs
leave the exe's extra 0 byte at wire[0xE] (part of its WORD store at 0xD)
unmatched by ours -- state-equal, verdict EQUAL(state,layout) on purpose.

this is allocated 0x140 on BOTH sides: the exe object ends at 0x138
(m_equipment 0xC..0x138 with m_nWeaponSet in its interior gap), ours at
~0x13A (m_nWeaponSet after the equipment); each side only READS its own
fields, so the shared 0x140 base covers both.

Returns 'void' -- `virtual void MarshalMessage(BYTE**, DWORD*)`
(src/CMessage.h): EAX is not part of the contract.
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
# CItem-interior offsets, item-relative (m_items[] holds CItem* directly)
ITEM_CRESREF = {'orig': 0x0C, 'ours': 0x08}
ITEM_WEAR = {'orig': 0x1E, 'ours': 0x1A}
ITEM_FLAGS = {'orig': 0x20, 'ours': 0x1C}
THIS_SIZE = 0x140                                # see docstring
EQ_ITEMS = 0x0C                                  # m_equipment.m_items, both sides
EQ_SELWEAP = 0xD8                                # m_selectedWeapon, both sides
EQ_SELABILITY = 0xDA                             # m_selectedWeaponAbility, both
NUM_SLOT = 51

CASE = {
    'name': 'CMessageSpriteEquipment::MarshalMessage',
    'short': 'CMessageSpriteEquipment::Marshal',
    'exe': 0x50B680,
    'ours': 'CMessageSpriteEquipment::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSpriteEquipment',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_sourceId', 'm_equipment', 'm_nWeaponSet'),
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
              # our rebuild imports memcpy; vanilla inlines rep movsd+movsb.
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
    items = inp['items']
    this = blk_alloc(THIS_SIZE)
    ppdata = blk_alloc(0x100)                # wire buffer, header + 2 items
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    pobj = blk_alloc(0x78)
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('ppData', ppdata, 0x100, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    m.uc.mem_write(this + EQ_ITEMS, b'\0' * (4 * NUM_SLOT))
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.uc.mem_write(this + EQ_SELWEAP, struct.pack('<B', inp['selWeapon']))
    m.uc.mem_write(this + EQ_SELABILITY, struct.pack('<H', inp['selAbility']))
    m.set_this(off['m_nWeaponSet'], struct.pack('<B', inp['weaponSet']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(ppdata + 8, b'\0' * 0xF0)   # deterministic wire bytes
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + POBJ_PLAYER[side], struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pobj + POBJ_OBJECT[side], struct.pack('<i', inp['objectId']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    rd = []          # per-item fake-CString data pointers (len at rd-8)
    gb = []          # GetBuffer per-call rets (exe-only, wire loop)
    gu = []          # GetUsageCount per-call rets, flattened
    for (slot, resref, u0, u1, u2, wear, flags) in items:
        item = blk_alloc(0x40)
        rblk = blk_alloc(8 + len(resref))
        rdata = rblk + 8
        rd.append(rdata)
        m.uc.mem_write(this + EQ_ITEMS + 4 * slot, struct.pack('<I', item))
        m.uc.mem_write(item + ITEM_CRESREF[side], b'\x99' * 8)
        m.uc.mem_write(item + ITEM_WEAR[side], struct.pack('<H', wear & 0xFFFF))
        m.uc.mem_write(item + ITEM_FLAGS[side],
                       struct.pack('<I', flags & 0xFFFFFFFF))
        m.uc.mem_write(rblk, struct.pack('<I', len(resref)))
        m.uc.mem_write(rdata, resref)
        gb.append(rdata)
        gu += [u0, u1, u2]
    ct_r = [0] * (2 * len(rd))    # CopyToString: 2 calls per item (size+wire)
    # rets_writes exhaust in call order: size loop w0..wn-1, wire loop again
    ct_w = [[(0, [p])] for p in rd] * 2

    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit if inp['hit'] else {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    if inp['retry']:
        gs['rets'] = list(inp['retry'])   # DENIED(5)/SHARED(4) once, then hit
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    cts = {'name': 'CResRef::CopyToString', 'kind': 'code',
           'addr': addrs['copytostring_' + side], 'conv': 'thiscall',
           'nargs': 1, 'pop': 4,
           'default': {'writes': [(0, [rd[0] if rd else 0])], 'ret': 0},
           'inline_ok': True}   # exe `this` is the stack temp CResRef, ours'
                                # is item.cResRef (see docstring)
    if ct_r:
        cts['rets'] = ct_r
        cts['rets_writes'] = ct_w
    m.add_stub(cts)
    gum = {'name': 'CItem::GetUsageCount', 'kind': 'code',
           'addr': addrs['getusage_' + side], 'conv': 'thiscall',
           'nargs': 1, 'pop': 4, 'default': {'ret': 0},
           'arg_masks': [0xFFFFFFFF]}   # INT nAbility
    if gu:
        gum['rets'] = gu
    m.add_stub(gum)
    gbm = {'name': 'CString::GetBuffer', 'kind': 'code',
           'addr': addrs['getbuffer_' + side], 'conv': 'thiscall',
           'nargs': 1, 'pop': 4, 'default': {'ret': 0},
           'inline_ok': True}   # exe-only: ours reads m_pchData through the
                                # header-inline `operator const char*`
    if gb:
        gbm['rets'] = gb
    m.add_stub(gbm)
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    if side == 'ours':
        # vanilla inlines the local CString's default construction; our
        # rebuild may call the ctor on a reused stack slot.
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        # vanilla inlines the copy (rep movsd + movsb); ours imports memcpy
        # through the vcruntime140 IAT (call -> jmp dword ptr [slot]).
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': addrs['memcpyiat_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'copy', 'inline_ok': True})
    return m


SETS = {
    # hit, two items at a gapped high pair: full header + two per-item
    # records (len 6 + len 2), distinct usages/wear/flags extremes
    'set1-hit-2items': dict(
        targetId=0x1234, playerId=0xAAAA, objectId=0x3333,
        selWeapon=0x2C, selAbility=0x7F7F, weaponSet=1,
        items=[(3, b'AMUL03', 0x0111, 0x2222, 0x03F3, 0x5A5A, 0x0C0DE001),
               (50, b'AB', -2, -3, -4, 0x7F7F, 0x80000000)],
        hit=True, retry=[]),
    # miss: *dwSize = 0, immediate return, no ReleaseShare / wire writes
    'set2-miss': dict(
        targetId=0x1234, playerId=0xBEEF, objectId=-700,
        selWeapon=0x12, selAbility=0x3456, weaponSet=0,
        items=[], hit=False, retry=[]),
    # DENIED once then SUCCESS (do-while loops on rc==5)
    'set3-retry-denied': dict(
        targetId=-2, playerId=0x7FFFFFFF, objectId=-0x80000000,
        selWeapon=0xFF, selAbility=0xFFFF, weaponSet=0xFF,
        items=[(0, b'AX1X2X3X', 0x7FFF, 0x8000, 0x8001, 0x0102, 0x12345678)],
        hit=True, retry=[5]),
    # SHARED once then SUCCESS (the second do-while arm, rc==4)
    'set4-retry-shared': dict(
        targetId=0x55, playerId=-5, objectId=0x7F001,
        selWeapon=0x01, selAbility=0x8000, weaponSet=2,
        items=[(49, b'BOW01', 0x6666, 0x7777, 0x8888, 0x9900, 0xAABBCCDD)],
        hit=True, retry=[4]),
    # zero items: *dwSize = 0xE, count 0, wire loop writes nothing past the
    # header (exe's weaponSet WORD store still zeroes wire[0xE])
    'set5-zero-items': dict(
        targetId=0, playerId=0, objectId=-1,
        selWeapon=0, selAbility=0, weaponSet=0,
        items=[], hit=True, retry=[]),
    # single item with an empty resref: len byte 0, zero-byte memcpy
    'set6-empty-resref': dict(
        targetId=0x99, playerId=0x1111, objectId=-3,
        selWeapon=0x7F, selAbility=0x0102, weaponSet=3,
        items=[(1, b'', 0, 0, 0, 0, 0)],
        hit=True, retry=[]),
    # adjacent slots 0+1: back-to-back per-item cursor arithmetic
    'set7-adjacent-slots': dict(
        targetId=0x11, playerId=0x2222, objectId=-3,
        selWeapon=0x44, selAbility=0x5555, weaponSet=0x55,
        items=[(0, b'AX1X2X3X', 0x1234, 0x5678, 0x9ABC, 0xEF01, 0x23456789),
               (1, b'B2', -1, 0x7FFF, -0x8000, 0x0102, 0x76543210)],
        hit=True, retry=[]),
}
