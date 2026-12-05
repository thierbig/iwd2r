"""0x4FB060 CMessageContainerAddItem::UnmarshalMessage(BYTE*, DWORD).

    UTIL_ASSERT(pData != NULL);                        (never fires here)
    playerId = *(int*)(pData + 3);  objectId = *(int*)(pData + 7);
    if (game->remoteObjectArray.Find(playerId, objectId, &local) != 1)
        return FALSE;                                  (members stay poisoned)
    m_targetId = local;                                (this +4)
    m_slotNum = *(short*)(pData + 0xB);                (this +0xFA exe / +0xFC ours)
    m_bCompressContainer = pData[0xD];                 (this +0xFC exe / +0xFE ours)
    len = pData[0xE];                                  (BYTE resref length)
    copy(len bytes wire -> 9-byte scratch);            (vanilla: UNBOUNDED
                                                        rep movsd+movsb; port:
                                                        bounded, P4-10 domain
                                                        0..8)
    CItem temp(CResRef(scratch), u1, u2, u3, wear, flags);
        u1 = *(word*)(pData + 0xF + len)               (stack arg slots)
        u2 = *(word*)(pData + 0xF + len + 2)
        u3 = *(word*)(pData + 0xF + len + 4)
        wear = *(word*)(pData + 0xF + len + 6)
        flags = *(int*)(pData + 0xF + len + 8)
        (CResRef temp is constructed IN the outgoing arg slot and passed
        to the CItem ctor BY VALUE -- 7 stack slots = 28 bytes; the CItem
        ctor retval IS used: `mov esi, eax` then `lea edx,[esi+0xc]`
        re-derives &temp.cResRef for the SetResRef source)
    m_item.SetResRef(temp.cResRef, TRUE);              (this +0xC, stubbed)
    m_item.m_useCount1..m_flags = temp.+0x18..+0x20    (five copies; the CItem
        internal offsets +0x18/+0x1A/+0x1C/+0x1E/+0x20 match both sides)
    ~CItem(temp);                                      (scope block end)
    UTIL_ASSERT(cnt == dwSize);                        (cnt = 0x1B + len =
                                                        dwSize; never fires)
    return TRUE;                                       (mov eax,1)

exe sizeof(CItem) is 0xEE (m_slotNum at this+0xFA = 0xC + 0xEE), ours 0xF0,
so ours m_slotNum/m_bCompressContainer sit 2 bytes higher -- field_mapped
absorbs the shift.  The CItem-internal field offsets the five copies use
(+0x18 uses, +0x1E wear, +0x20 flags) are identical on both sides, so those
writes compare at equal member-relative offsets; cResRef sits at exe +0xC
vs ours +0x8 but SetResRef is stubbed and cResRef bytes stay poisoned.

Sets stay inside the agreed wire-valid domain (resrefLen 0..8): past that
vanilla's rep movs copies up to 255 bytes into the 9-byte stack buffer
while ours bounds the copy -- the recorded P4-10 waiver (NOTE in
src/CMessage.cpp, "The original copies the wire byte (up to 255) ...").

The whole temp-object family (CResRef ctor, CItem ctor, SetResRef, ~CItem)
is stubbed, so the wire layout is pinned by the compared CALL cursors
(Find's out-param, SetResRef's arg pair) and the five member copies land in
the state comparison.  The CItem ctor retval is consumed by the exe
(`mov esi, eax`), so its stub returns ECX -- exactly what a real ctor does.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`
(src/CMessage.h): FALSE only on the Find miss.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern).  The hand pins this case
# carried before (m_pObjectGame 0x17EC, m_cRemoteObjectArray 0x36D4) were
# right for the 2026-12-03 build but rotted when main landed the CChitin
# pack(2) (532e51c32) and MFC-order CList (ae989a6df) fixes: ours' real
# offsets moved (m_pObjectGame to 0x1C54 -- now IDENTICAL to the exe's --
# m_cRemoteObjectArray to 0x370C) and the stale seeds zeroed ours' game
# pointer, so the Find arg came out the bare immediate.  layout.our_offsets
# with the max-index-wins PDB pick (c552f532a) returns exactly the linked
# codegen's immediates and self-heals future layout work.
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageContainerAddItem::UnmarshalMessage',
    'short': 'ContainerAddItem::Unmarshal',
    'exe': 0x4FB060,
    'ours': 'CMessageContainerAddItem::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageContainerAddItem',
    'this_size': 0x100,                     # vptr + m_targetId + CItem(0xEE)
                                            # + SHORT + BOOLEAN, align 4
    'members': ('m_targetId', 'm_item', 'm_slotNum', 'm_bCompressContainer'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'resrefctor_orig': 0x78A990,
              'resrefctor_ours': ('map', '??0CResRef@@QAE@PAE@Z'),
              'itemctor_orig': 0x4E7E90,
              'itemctor_ours': ('map',
                                '??0CItem@@QAE@VCResRef@@GGGHI@Z'),
              'setresref_orig': 0x4E8350,
              'setresref_ours': ('map',
                                 '?SetResRef@CItem@@QAEXABVCResRef@@H@Z'),
              'itemdtor_orig': 0x4E8180,
              'itemdtor_ours': ('map', '??1CItem@@QAE@XZ'),
              # our rebuild may import memcpy for the wire reads; vanilla
              # inlines movs loops.
              'memcpyiat_ours': ('import', 'memcpy'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_rarray = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
    else:
        chitin_game, game_rarray = CHITIN_GAME_ORIG, GAME_RARRAY_ORIG
    BLK_PTR[0] = BLK_LO
    rl = len(inp['resref'])
    wire_len = 0x1B + rl                   # closing assert: cnt == dwSize
    this = blk_alloc(0x100)
    pdata = blk_alloc(0x40)               # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x100,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    # m_item span to the end of the object: the CItem internals the stubbed
    # ops would touch stay poison on both sides (covers m_slotNum and
    # m_bCompressContainer too -- member-aligned compare sees 0x99 on both).
    m.uc.mem_write(this + off['m_item'],
                   b'\x99' * (0x100 - off['m_item']))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<H', inp['slotNum'] & 0xFFFF))
    m.uc.mem_write(pdata + 0xD, struct.pack('<B', inp['compress']))
    m.uc.mem_write(pdata + 0xE, struct.pack('<B', rl))
    m.uc.mem_write(pdata + 0xF, inp['resref'])
    m.uc.mem_write(pdata + 0xF + rl,
                   struct.pack('<HHHHI', inp['u1'], inp['u2'], inp['u3'],
                               inp['wear'], inp['flags'] & 0xFFFFFFFF))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    # ret 'ecx': the exe builds the CResRef temp directly in the outgoing
    # arg slot and never reads the retval, but OURS copies the temp by value
    # through the ctor retval (push [eax+4]; push [eax] -- ours VA 0x6a3691),
    # so the stub must hand back the this-pointer ECX already holds, exactly
    # what a real ctor does.
    m.add_stub({'name': 'CResRef::CResRef(BYTE*)', 'kind': 'code',
                'addr': addrs['resrefctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 'ecx'})
    # ret 'ecx': the exe consumes the ctor retval (`mov esi, eax` ->
    # `lea edx,[esi+0xc]` as the SetResRef source); a real ctor returns this.
    m.add_stub({'name': 'CItem::CItem(CResRef,WORD,WORD,WORD,SHORT,DWORD)',
                'kind': 'code', 'addr': addrs['itemctor_' + side],
                'conv': 'thiscall', 'nargs': 7, 'pop': 28, 'ret': 'ecx',
                # the exe loads the four sub-dword params with 16-bit moves
                # (`mov ax/cx/dx/si`) into registers that still hold wire
                # cursors, then pushes the FULL 32-bit registers -- the upper
                # halves are unspecified ABI garbage (wear's stale ESI holds
                # the wire source pointer); ours codegen pushes its own stale
                # uppers (u1 as 0x00018000).  Compare the four WORD params at
                # WORD width (raw indices 3..6 = u1,u2,u3,wear); flags and
                # the two by-value CResRef dwords are clean full-width.
                'arg_masks': [None, None, None,
                              0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF]})
    m.add_stub({'name': 'CItem::SetResRef', 'kind': 'code',
                'addr': addrs['setresref_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CItem::~CItem', 'kind': 'code',
                'addr': addrs['itemdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    if side == 'ours':
        # the wire reads vanilla inlines (movs loops); defensive -- dropped
        # if ours inlines them too.
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    # Find hit: full decode, plain 6-byte resref
    'set1-hit-full': dict(playerId=0xAAAA, objectId=0x3333, localId=0x777,
                          findRet=1, slotNum=5, compress=1,
                          resref=b'AR3000', u1=2, u2=3, u3=4, wear=6,
                          flags=0x2A),
    # Find miss: FALSE, every member keeps its poison
    'set2-first-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                            localId=0x777, findRet=0, slotNum=5, compress=1,
                            resref=b'AR3000', u1=2, u2=3, u3=4, wear=6,
                            flags=0x2A),
    # empty resref: length byte 0, no copy iterations, all-zero ids/fields
    'set3-empty-resref': dict(playerId=0, objectId=-1, localId=-1,
                              findRet=1, slotNum=0, compress=0, resref=b'',
                              u1=0, u2=0, u3=0, wear=0, flags=0),
    # odd length 7 exercises the movsb tail (vanilla); negative slotNum,
    # half-width fields
    'set4-odd-length': dict(playerId=0x99, objectId=0x7F001, localId=-2,
                            findRet=1, slotNum=0xFFFE, compress=0x7F,
                            resref=b'ODDNAME', u1=0x8000, u2=1, u3=0xFFFE,
                            wear=0x7FFF, flags=0x80000000),
    # boundary length 8 (two full movsd, no tail) with full-width fields
    'set5-boundary-fullwidth': dict(playerId=-5, objectId=0, localId=0,
                                    findRet=1, slotNum=0x8000, compress=0xFF,
                                    resref=b'12345678', u1=0xFFFF,
                                    u2=0xFFFF, u3=0xFFFF, wear=0xFFFF,
                                    flags=0xFFFFFFFF),
}
