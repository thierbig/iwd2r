"""0x4FAE00 CMessageContainerAddItem::MarshalMessage(BYTE** pData, DWORD* dwSize).

    UTIL_ASSERT(pData && dwSize);                      (never fires)
    do { rc = GetShare(m_targetId, 0, &pObject, -1); }
    while (rc == SHARED(4) || rc == DENIED(5));
    if (rc != SUCCESS(0)) { *dwSize = 0; return; }     (0x4fb05c, no ReleaseShare)
    wire[0] = pObject->m_remotePlayerID;               (+0x62 vanilla / +0x6C ours)
    wire[4] = pObject->m_remoteObjectID;               (+0x66 / +0x70)
    ReleaseShare(m_targetId, 0, -1);
    CResRef tmp = m_item.cResRef;                      (exe: ctor 0x78A960 +
        operator= 0x78AC30 into a stack temp -- runs NATIVE, its writes are
        stack writes which machine.py drops; ours performs the same copy
        without a call token, per parity waiver w121-msg2)
    tmp.CopyToString(&cstr);                           (callee stubbed; exe's
        `this` is the stack temp, ours' is m_item.cResRef this+0x14 -- a
        location-bookkeeping drift, inline_ok; the resref bytes+length the
        body actually observes are driven by the stub's rdata write)
    len = cstr.GetLength();                            ([rdata-8])
    *dwSize = (len & 0xff) + 0x18;                     (assert STATICBUFFERSIZE)
    wire[8:0xA] = (WORD) m_slotNum;                    (this+0xFA exe / +0xF8 ours)
    wire[0xA]  = (BYTE) m_bCompressContainer;          (this+0xFC / +0xFA)
    wire[0xB]  = (BYTE) len;
    memcpy(wire+0xC, cstr.GetBuffer(len), len);        (vanilla: inline rep
        movsd+movsb; ours: GetBuffer + imported memcpy IAT thunk)
    wire[len+0xC]     = (WORD) m_item.GetUsageCount(0);
    wire[len+0xE]     = (WORD) m_item.GetUsageCount(1);   (stub rets script the
        three answers; recorded `this` = this+0xC both sides)
    wire[len+0x10]    = (WORD) m_item.GetUsageCount(2);
    wire[len+0x12]    = (WORD) m_item.m_wear;          (this+0x2A exe / +0x26
        ours -- CItem interior drift, seeded per side)
    wire[len+0x14]    = m_item.m_flags;                (this+0x2C / +0x28)
    UTIL_ASSERT(len + 0x18 == *dwSize);                (never fires)
    ~cstr()

Evidence 4FAE00.md; test tests/test_message_container.cpp.  The miss path
writes *dwSize = 0 and NOTHING else (no ReleaseShare, no wire touch).
this is allocated 0x100 on BOTH sides: the exe object ends at 0xFD
(m_bCompressContainer at +0xFC), ours at 0xFB (+0xFA) -- the exe never
touches [0xFD,0x100), ours never touches [0xFB,0x100).  CItem interior
seeds use per-side absolute offsets (exe cResRef item+0xC -> this+0x18,
ours item+0x8 -> this+0x14; m_wear exe item+0x1E / ours item+0x1A;
m_flags exe item+0x20 / ours item+0x1C -- PDB layout dump); only the
reads of m_wear/m_flags land there and reads are unobserved, so the
drift cannot reach the verdict.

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
# CItem-interior offsets relative to `this` (m_item at this+0xC both sides)
ITEM_CRESREF = {'orig': 0x18, 'ours': 0x14}
ITEM_WEAR = {'orig': 0x2A, 'ours': 0x26}
ITEM_FLAGS = {'orig': 0x2C, 'ours': 0x28}

CASE = {
    'name': 'CMessageContainerAddItem::MarshalMessage',
    'short': 'CMessageContainerAddItem::Marshal',
    'exe': 0x4FAE00,
    'ours': 'CMessageContainerAddItem::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageContainerAddItem',
    'this_size': 0x100,                     # exe 0xFD / ours 0xFB, see docstring
    'members': ('m_targetId', 'm_sourceId', 'm_item', 'm_slotNum',
                'm_bCompressContainer'),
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
    buf_need = 0x20 + 0x18 + len(inp['resref'])
    this = blk_alloc(0x100)                  # exe 0xFD / ours 0xFB: alloc the
    ppdata = blk_alloc(max(0x40, buf_need))  # max BOTH sides so the bases
    dwsize = blk_alloc(4)                    # align; Machine gets 0x100 (the
    chitin = blk_alloc(0x1C58)               # exe never touches [0xFD,0x100))
    game = blk_alloc(0x3900)                 # one base, carved per side
    pobj = blk_alloc(0x78)                   # m_remote*ID on both layouts
    rblk = blk_alloc(8 + len(inp['resref']))  # fake CString data: len at -8
    rdata = rblk + 8
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x100,
                [('ppData', ppdata, max(0x40, buf_need), 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.uc.mem_write(this + ITEM_CRESREF[side], b'\x99' * 8)  # stub's this
    m.uc.mem_write(this + ITEM_WEAR[side], struct.pack('<H', inp['wear']))
    m.uc.mem_write(this + ITEM_FLAGS[side],
                   struct.pack('<I', inp['flags'] & 0xFFFFFFFF))
    m.set_this(off['m_slotNum'], struct.pack('<H', inp['slotNum']))
    m.set_this(off['m_bCompressContainer'], struct.pack('<B', inp['compress']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(rblk, struct.pack('<I', len(inp['resref'])))
    m.uc.mem_write(rdata, inp['resref'])
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + POBJ_PLAYER[side], struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pobj + POBJ_OBJECT[side], struct.pack('<i', inp['objectId']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit if inp['hit'] else {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    if inp['retry']:
        gs['rets'] = [5]                  # DENIED once, then SUCCESS
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    m.add_stub({'name': 'CResRef::CopyToString', 'kind': 'code',
                'addr': addrs['copytostring_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'writes': [(0, [rdata])], 'ret': 0},
                'inline_ok': True})   # exe `this` is the stack temp CResRef,
                                      # ours' is m_item.cResRef (see docstring)
    m.add_stub({'name': 'CItem::GetUsageCount', 'kind': 'code',
                'addr': addrs['getusage_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'rets': [inp['use0'], inp['use1'], inp['use2']],
                'arg_masks': [0xFFFFFFFF]})   # INT nAbility
    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                'addr': addrs['getbuffer_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'rets': [rdata]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    if side == 'ours':
        # vanilla inlines the local CString's default construction; our
        # rebuild may call the imported ctor on a reused stack slot.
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
    # hit: both ids from the object, distinct slot/compress/usages/wear/flags
    'set1-hit': dict(targetId=0x1234, playerId=0xAAAA, objectId=0x3333,
                     slotNum=0x2C, compress=1, use0=0x0111, use1=0x2222,
                     use2=0x03F3, wear=0x5A5A, flags=0x0C0DE001,
                     hit=True, retry=False, resref=b'AMUL03'),
    # miss: *dwSize = 0, immediate return, no ReleaseShare / wire writes
    'set2-miss': dict(targetId=0x1234, playerId=0xBEEF, objectId=-700,
                      slotNum=0x1234, compress=0, use0=0x1111, use1=0x2222,
                      use2=0x3333, wear=0x5A5A, flags=0xFFFFFFFF,
                      hit=False, retry=False, resref=b'AMUL03'),
    # DENIED once then SUCCESS (loop back to GetShare)
    'set3-retry-denied': dict(targetId=-2, playerId=0x7FFFFFFF,
                              objectId=-0x80000000, slotNum=0xFFFF,
                              compress=0xFF,
                              use0=-2, use1=-3, use2=-4, wear=0x7F7F,
                              flags=0x80000000, hit=True, retry=True,
                              resref=b'AB'),
    # empty resref: *dwSize = 0x18, length byte zero, counts at wire+0xC
    'set4-empty-resref': dict(targetId=0, playerId=0, objectId=-1,
                              slotNum=0, compress=0, use0=0, use1=0, use2=0,
                              wear=0, flags=0, hit=True, retry=False,
                              resref=b''),
    # odd length exercises the movsb tail (vanilla) vs memcpy (ours)
    'set5-odd-length': dict(targetId=0x99, playerId=-5, objectId=0x7F001,
                            slotNum=0x7FFE, compress=0x7F, use0=0x7FFF,
                            use1=0x8000, use2=0x8001, wear=0x0102,
                            flags=0x12345678, hit=True, retry=False,
                            resref=b'ODD'),
    # full-width 8-byte resref: every resref byte on the wire
    'set6-full-resref': dict(targetId=0x11, playerId=0x2222, objectId=-3,
                             slotNum=0x4444, compress=0x55, use0=0x6666,
                             use1=0x7777, use2=0x8888, wear=0x9900,
                             flags=0xAABBCCDD, hit=True, retry=False,
                             resref=b'AX1X2X3X'),
}
