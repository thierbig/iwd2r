"""0x4FB800 CMessageContainerItems::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                        (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;            (.data value 3)
    playerId = *(int*)(pData + cnt);                   (wire +3)
    objectId = *(int*)(pData + cnt + 4);               (wire +7)
    if (game->remoteObjectArray.Find(playerId, objectId, &localId) == TRUE)
        m_targetId = localId;                          (this +4, dword)
    else
        m_targetId = CGameObjectArray::INVALID_INDEX;  (-1; vanilla loads the
                                                        image dword 0x851878,
                                                        ours stores the -1
                                                        constant -- both -1)
    m_nItems  = *(short*)(pData + cnt + 8);            (wire +0xB -> this +0xC)
    nPresent  = *(short*)(pData + cnt + 10);           (wire +0xD)
    m_pItems = new CItem*[m_nItems];                   (vanilla calls operator
                                                        new[] 0x7FC95B, the
                                                        SAME site it uses for
                                                        single objects; ours
                                                        has distinct ??_U/??2
                                                        imports -- both ours
                                                        stubs carry the SAME
                                                        name 'operator new')
    UTIL_ASSERT(m_pItems != NULL);                     (never fires)
    zero-fill m_pItems[0 .. m_nItems);                 (vanilla unsigned jbe
                                                        loop, ours explicit
                                                        NULL loop)
    while (--nPresent >= 0)  per item:
        index   = *(short*)(wire + cnt); cnt += 2;     (this many slots ahead)
        len     = wire[cnt]; cnt += 1;
        szName[9] zeroed on the stack;
        copy len bytes wire -> szName;                 (vanilla rep movsd+movsb
                                                        UNBOUNDED -- overflows
                                                        the 9-byte buffer for
                                                        len > 8; ours bounds the
                                                        copy to 8 (P4-10) but
                                                        still advances cnt by
                                                        the wire len; every set
                                                        keeps name lengths <= 8)
        uses[0..2] = three wire shorts;                (6 bytes)
        wear  = wire short;  flags = wire dword;       (cnt += 6 + 2 + 4)
        m_pItems[index] = new CItem(CResRef(szName),   (vanilla builds the
                                        uses0,uses1,uses2,  CResRef temp IN
                                        wear, flags);       the outgoing arg
                                                        slot, sub esp,8 +
                                                        ctor 0x78A990 real on
                                                        both sides, then 5
                                                        pushes; the ctor runs
                                                        REAL on both sides so
                                                        the temp's two arg
                                                        dwords hold the same
                                                        resref bytes)
    UTIL_ASSERT(cnt == dwSize);                        (never fires; the stub
                                                        is noreturn so a one-
                                                        sided miss would DIFF)

dwSize is read once, at the final assert: every set passes the exact walked
count 15 + sum(15 + len_i) (3 header + 4 ids + 2 + 2, then 15 + len per item).

The CItem ctor (vanilla 0x4E7E90) is deep -- SEH frame, embedded CString
assigns, table init helper -- and its real body is infrastructure, not this
function's logic, so it is STUBBED on both sides with ret:'ecx' ("ctor
returns this"): vanilla then stores EAX = the new pointer into m_pItems,
ours stores its saved new pointer, and the two writes land the same raw dword
because both operator-new stubs are bump_new -- the bump cursors advance in
lockstep only while the pushed sizes agree (vanilla pushes 0xEE; ours pushes
sizeof(CItem); a drift there is a REAL layout break and must DIFF).

arg_masks pin the word parameters at their ABI width: vanilla loads
uses0/uses1/uses2/wear with 16-bit register reuse (push edi after rep movs
advanced it -- the low 16 bits are the value, the high 16 are whatever the
frame left; the emu stack zero-fills them) while ours pushes movzx'd dwords,
so indices 3..6 mask to 0xFFFF; the two CResRef temp dwords (indices 1,2)
stay full-width real content.

Count asymmetries are codegen shape, inline_ok: ours' imported memcpy
(vanilla inlines every wire read) -- expected on both the wire reads and
inside ours' real CResRef ctor.  The Find stub is verbatim c511f40: thiscall
3 args, writes the localId through the third stack arg, ret scripted per set.

The remote array sits inside the game block: vanilla addresses it at
game + 0x375A, ours at game + its live PDB offset, so ours' chitin->game
pointer is pre-shifted (game_side trick, c511f40) and both Find `this`
values land on the same address.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`
(src/CMessage.h): TRUE on every path, both sides.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern; see c511f40 for the rot this
# replaces).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageContainerItems::UnmarshalMessage',
    'short': 'ContainerItems::Unmarshal',
    'exe': 0x4FB800,
    'ours': 'CMessageContainerItems::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageContainerItems',
    'this_size': 0x40,                      # covers both sides' 16-byte object
    'members': ('m_targetId', 'm_nItems', 'm_pItems'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'new_orig': 0x7FC95B,         # one site serves new[] and new
              'newptr_ours': ('map', '??2@YAPAXI@Z'),
              'newarr_ours': ('map', '??_U@YAPAXI@Z'),
              'itemctor_orig': 0x4E7E90,
              'itemctor_ours': ('map', '??0CItem@@QAE@VCResRef@@GGGHI@Z'),
              # the CResRef(BYTE*) ctor runs REAL on both sides (no stub):
              # the temp it builds lands in the CItem ctor's outgoing arg
              # slot and must hold the same resref bytes for the masked arg
              # comparison to be honest about more than width.
              'memcpyiat_ours': ('import', 'memcpy'),
              # ours' real CResRef ctor zero-fills the resref tail through the
              # imported memset (vanilla inlines/rep stos its own); same
              # treatment as memcpy above.
              'memsetiat_ours': ('import', 'memset'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'u32',
}

# one wire item: index(2) len(1) name(len) uses0..2(2,2,2) wear(2) flags(4)
ITEM_FMT = struct.Struct('<HB')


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
    body = b''
    for it in inp['items']:
        nm = it['name']
        assert len(nm) <= 8, 'wire names must fit the 9-byte szName (P4-10)'
        body += ITEM_FMT.pack(it['idx'], len(nm)) + nm \
            + struct.pack('<HHHHI', it['u0'], it['u1'], it['u2'],
                          it['wear'], it['flags'])
    wire_len = 0xF + len(body)
    this = blk_alloc(0x40)
    pdata = blk_alloc(0x60)               # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                [('pData', pdata, 0x60, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))   # read by the assert
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    m.set_this(off['m_nItems'], struct.pack('<H', 0x5A5A))
    m.set_this(off['m_pItems'], struct.pack('<I', 0xCAFEF00D))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<H', inp['nItems']))
    m.uc.mem_write(pdata + 0xD, struct.pack('<H', len(inp['items'])))
    m.uc.mem_write(pdata + 0xF, body)
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    # the CItem ctor: ret 'ecx' = "ctor returns this" so vanilla's
    # `mov ecx,esi; call ctor; mov [edx+ecx*4], eax` stores the new pointer
    # our side stores from its saved register.  arg_masks 3..6 pin the WORD
    # params (vanilla: 16-bit register reuse; ours: movzx dwords).
    ctor = {'name': 'CItem::CItem', 'kind': 'code', 'conv': 'thiscall',
            'nargs': 7, 'pop': 28, 'ret': 'ecx',
            'arg_masks': [None, None, None, 0xFFFF, 0xFFFF, 0xFFFF,
                          0xFFFF, None]}
    ctor['addr'] = addrs['itemctor_' + side]
    m.add_stub(ctor)
    # vanilla calls ONE operator-new site for both the array and each item;
    # ours splits new[]/new -- same stub NAME so the call logs compare, and
    # bump_new so both sides' bump cursors advance in lockstep.  BOTH sides
    # are caller-cleans (vanilla: `call 0x7fc95b; add esp,4` at 4FB8AA and
    # 4FB987) so pop=0 -- a pop=4 here shifts esp for the rest of the frame
    # and every later [esp+...] read walks garbage.
    if side == 'orig':
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    else:
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['newarr_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new'})
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['newptr_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new'})
        # ours' wire reads and the real CResRef ctor may go through the
        # imported memcpy; vanilla inlines every one of them.
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memsetiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    return m


SETS = {
    # Find hit, nItems 3 with nPresent 2 and a gap: arr[1] stays NULL
    'set1-hit-gap': dict(playerId=0x2A, objectId=0x3333, localId=0x777,
                         findRet=1, nItems=3,
                         items=[dict(idx=0, name=b'ITM00001', u0=1, u1=2,
                                     u2=3, wear=4, flags=5),
                                dict(idx=2, name=b'BOW01', u0=9, u1=8,
                                     u2=7, wear=6, flags=0x100)]),
    # Find miss: m_targetId = -1; one full-width item
    'set2-miss-fullwidth': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                                localId=0x777, findRet=0, nItems=1,
                                items=[dict(idx=0, name=b'SWORD', u0=0xFFFF,
                                            u1=0, u2=0x1234, wear=0x7FFF,
                                            flags=0x89ABCDEF)]),
    # nothing at all: new(0), both loops skip, assert walks cnt == 15
    'set3-empty': dict(playerId=0, objectId=-1, localId=-1,
                       findRet=0, nItems=0, items=[]),
    # nPresent 0 with nItems 2: only the zero-fill loop drives the array
    'set4-npresent0': dict(playerId=0x55, objectId=0x66, localId=0x11,
                           findRet=1, nItems=2, items=[]),
    # name-length edges: len 0 and len 8 (the P4-10 bound), full-width rest
    'set5-name-lens': dict(playerId=-5, objectId=5, localId=-2,
                           findRet=1, nItems=2,
                           items=[dict(idx=0, name=b'', u0=0xAA, u1=0xBB,
                                       u2=0xCC, wear=0xDDDD,
                                       flags=0xEEEEEEEE),
                                  dict(idx=1, name=b'12345678', u0=0x8000,
                                       u1=0x7FFF, u2=0xFFFF, wear=0x8000,
                                       flags=0xFFFFFFFF)]),
    # out-of-order indices: arr[2], arr[0], arr[1] in that call order
    'set6-index-order': dict(playerId=0x99, objectId=0x7F001, localId=3,
                             findRet=1, nItems=3,
                             items=[dict(idx=2, name=b'AXB', u0=1, u1=1,
                                         u2=1, wear=0, flags=0),
                                    dict(idx=0, name=b'CXD', u0=2, u1=2,
                                         u2=2, wear=1, flags=2),
                                    dict(idx=1, name=b'EXF', u0=3, u1=3,
                                         u2=3, wear=2, flags=4)]),
    # hit with a negative local id; single max-length name, min/max words
    'set7-hit-negative-local': dict(playerId=-1, objectId=-2, localId=-2,
                                    findRet=1, nItems=1,
                                    items=[dict(idx=0, name=b'WQRTYUIO',
                                                u0=0x1234, u1=0x5678,
                                                u2=0x9ABC, wear=0xDEF0,
                                                flags=0x13579BDF)]),
}
