"""0x5154E0 CMessage105 (ours: CMessageGroup)::MarshalMessage(this,
BYTE** pData, DWORD* dwSize) -- __thiscall ret 8, vtable slot +0x10.

Evidence docs/evidence/5154E0.md; read from the vanilla disassembly
(0x5154E0-0x515670).

Shape: GetShare(m_targetId [+4]) through g_pBaldurChitin ->
m_pObjectGame -> m_cObjectArray (0x599A50), retrying SHARED/DENIED;
anything but SUCCESS stores *dwSize = 0 and returns.  On a hit the
shared object's remote PLAYER_ID (+0x62) and object id (+0x66) seed the
13-byte spec-message header, ReleaseShare 0x599E70, then
*dwSize = 13 + n * 0x59 (the exe stores 0xD first and the full size
after; ours computes the full size in one store -- EQUAL(state), the
final value agrees), a STATICBUFFERSIZE gate (UtilAssert 0x780C00), and
the wire: remotePlayerID, remoteObjectID, the list count's low byte
([this+0x14], the exe's m_nCount / ours' _Mysize at the same offset --
see the CMessageGroup header note on the VC6 allocator slot), the
0x59-byte sub-message size, then one virtual MarshalMessage call
([vptr+0x10]) per list node walking head->next from [this+0x10].  The
sub-marshal only writes *dwSize; the PARENT advances its pSubData/cnt
locals by the returned size and finally asserts cnt == *dwSize.

The per-node sub-message is black-boxed at its REAL address on both
sides (exe 0x4F8470, ours' mapped CMessageAddEffect::MarshalMessage):
the call still dispatches through each side's own vtable, so a wrong
slot lands on an unstubbed address and goes RED; the sub-body itself is
c4f8470's row.  Its stub writes 0x59 into its dwSize out-param -- the
parent's stack frame, so the write is effective in the emulator but
classifies 'stack' and stays out of the comparison on both sides.

Fixture: the chitin seam of c4f8470 (chitin pointer parked just inside
the game block, GetShare/ReleaseShare mask their receiver, each side's
own array address), a self-linked sentinel plus n list nodes
{next@0, prev@4, value@8} -- identical shapes on VC6 and MSVC2022 -- and
n 0x10 sub-message blocks sharing one fake vtable with the stub address
at slot +0x10.  Allocation order is identical per side, so the bump
addresses line up.  Ours-only stubs: the imported memcpy (vanilla
writes the header with inline movs) -- inline_ok, codegen.

MEASURED (oracle emu, 2026-12-17, fresh x86 RelWithDebInfo link of
this tree): all 4 sets EQUAL -- the empty list, one node (DENIED once
then through) and two nodes EQUAL(state,layout) (the exe stores
*dwSize = 0xD before the wire and the full size after, ours computes
the full size once; the final value agrees), and the GetShare miss
(*dwSize = 0 early-out) EQUAL(layout).
"""

import struct
from pathlib import Path

# exe side: frozen binary constants (c4f8470 seam).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER = {'orig': 0x62, 'ours': 0x62}
POBJ_OBJECT = {'orig': 0x66, 'ours': 0x66}
SUBMESSAGE_SIZE = 0x59
HEADER_SIZE = 0xD

CASE = {
    'name': 'CMessageGroup::MarshalMessage',
    'short': 'CMessageGroup::Marshal',
    'exe': 0x5154E0,
    'ours': 'CMessageGroup::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageGroup',
    'this_size': 0x18,
    'members': ('m_targetId', 'm_messages'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'subm_orig': 0x4F8470,
              'subm_ours': ('map',
                            '?MarshalMessage@CMessageAddEffect@@UAEXPAPAEPAI@Z'),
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
        off = ctx['off'][side]
        list_base = off['m_messages']       # _Myhead at +0, _Mysize at +4
    else:
        chitin_game = CHITIN_GAME_ORIG
        game_array = GAME_ARRAY_ORIG
        game_shift = 0
        list_base = 0x10                    # exe _Myhead 0x10, _Mysize 0x14
    n = inp['n']
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x18)
    ppdata = blk_alloc(8 + HEADER_SIZE + n * SUBMESSAGE_SIZE)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                # one base, carved per side
    pobj = blk_alloc(0x78)                  # shared by both GetShare hits
    vtbl = blk_alloc(0x14)                  # fake CMessage vtable, slot +0x10
    subs = [blk_alloc(0x10) for _ in range(n)]
    sentinel = blk_alloc(0xC)
    nodes = [blk_alloc(0xC) for _ in range(n)]
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x18,
                [('ppData', ppdata, 8 + HEADER_SIZE + n * SUBMESSAGE_SIZE,
                  'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    m.set_this(ctx['off'][side]['m_targetId'],
               struct.pack('<i', inp['targetId']))
    # list: self-linked sentinel, then the node chain
    m.set_this(list_base, struct.pack('<II', sentinel, n))
    m.uc.mem_write(sentinel, struct.pack(
        '<III', nodes[0] if nodes else sentinel,
        nodes[-1] if nodes else sentinel, 0))
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < n else sentinel
        prv = nodes[i - 1] if i else sentinel
        m.uc.mem_write(node, struct.pack('<III', nxt, prv, subs[i]))
        m.uc.mem_write(subs[i], struct.pack('<I', vtbl))
    m.uc.mem_write(vtbl + 0x10, struct.pack('<I', addrs['subm_' + side]))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + POBJ_PLAYER[side], struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pobj + POBJ_OBJECT[side], struct.pack('<i', inp['objectId']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'default': ({'writes': [(2, [pobj])], 'ret': 0}
                      if inp['hit'] else {'ret': 2}),
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    if inp.get('retry'):
        gs['rets'] = [5]                      # DENIED once, then the default
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    # black-boxed at the real address on both sides: writes only *dwSize
    # (the parent advances its own pSubData/cnt locals); the write lands in
    # the parent's frame -> 'stack' -> exempt from the compare, effective in
    # the emulator (the parent's cnt accounting and final assert read it).
    m.add_stub({'name': 'CMessageAddEffect::MarshalMessage', 'kind': 'code',
                'addr': addrs['subm_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'default': {'writes': [(1, [inp['subSize']])], 'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    if side == 'ours':
        # vanilla writes the 13-byte header with inline movs; ours memcpy IAT
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'copy', 'inline_ok': True})
    return m


SETS = {
    # empty list: header only, *dwSize = 0xD, no sub calls, assert passes
    's1-empty': dict(targetId=0x1234, playerId=0xAAAA, objectId=0x3333,
                     n=0, hit=True, retry=False, subSize=SUBMESSAGE_SIZE),
    # one node, DENIED once at GetShare then through
    's2-one-retry': dict(targetId=-2, playerId=0x7FFFFFFF, objectId=-1,
                         n=1, hit=True, retry=True, subSize=SUBMESSAGE_SIZE),
    # two nodes, both sub-calls run, cnt accounting closes on *dwSize
    's3-two': dict(targetId=0x5678, playerId=-0x80000000, objectId=-700,
                   n=2, hit=True, retry=False, subSize=SUBMESSAGE_SIZE),
    # GetShare miss: *dwSize = 0 early-out, no wire, no release
    's4-miss': dict(targetId=0x99, playerId=0xBEEF, objectId=0x11,
                    n=1, hit=False, retry=False, subSize=SUBMESSAGE_SIZE),
}
