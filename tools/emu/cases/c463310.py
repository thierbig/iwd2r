"""0x463310 CGameAIBase::PutItemGround(pItem) -> void.

Drop an item on the acting object's ground pile (src/CGameAIBase.cpp:3834):
exe 0x463310 reads pItem->m_id ([eax+0x5c], eax=this... no -- eax=this is
the AIBase, [ecx+0x5c] IS m_id; the arg pItem rides at [esp+0xc]), asks
CInfGame::GetGroundPile(m_id) 0x5b75c0 (receiver [chitin+0x1c54]), bails
when it returns INVALID_INDEX (dword ds:0x851878 == -1, exe 0x46332b je),
otherwise CGameObjectArray::GetDeny 0x599c70 (receiver lea [eax+0x372c],
exe 0x46334d; args id, THREAD_ASYNCH byte ds:0x851873, &pContainer, -1),
bails when rc != SUCCESS (byte ds:0x85186c, exe 0x46335a jne), calls
CGameContainer::PlaceItemInBlankSlot(pItem, TRUE, SHORT_MAX) 0x480760
(receiver = the out-param slot GetDeny wrote through, exe 0x463366 mov
ecx,[esp+4]), then ReleaseDeny(id, THREAD_ASYNCH, -1) 0x59a010.

Stubs (the c4052d0/c408660/c405e00 GetDeny contract): GetGroundPile /
GetDeny / ReleaseDeny / PlaceItemInBlankSlot both sides, arg_masks
[None,None,0xFF,0,None] on GetDeny (mode BYTE width; the out-param stack
slot differs per image) and [0,None] on GetGroundPile (its receiver is
the CInfGame pointer itself, which the pad seam shifts on ours).  The
GetDeny receiver is compared UNMASKED: ours' real GetObjectArray() leaf
lands on the same absolute address the exe computes (game + 0x372C)
because the planted CInfGame pointer is padded by
EXE_ARRAY_OFF - ours_offset (c4052d0 precedent).  Constants seeded
identically on both sides (SUCCESS 0 at 0x85186c / ours map symbol,
THREAD_ASYNCH 4 at 0x851873 / ours map symbol; INVALID_INDEX needs no
seed -- both images hold -1 natively).

Control drivers are the two stub ret lanes, one per gate: a set whose
GetGroundPile ret is INVALID_INDEX (-1) must make ZERO further calls,
and a set whose GetDeny rc misses SUCCESS must call NEITHER
PlaceItemInBlankSlot NOR ReleaseDeny (exe 0x463331 / 0x463360).
PutItemGround returns void on both sides (exe pops esi/ecx and rets).
"""

import struct
from pathlib import Path

EXE_ARRAY_OFF = 0x372C      # CInfGame m_cObjectArray (exe)
EXE_GAME_IN_CHITIN = 0x1C54  # CBaldurChitin m_pObjectGame (exe)


def _geo(side, pe):
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        mid = layout.our_offsets(pdb, 'CGameObject')['m_id'][0]
        return {'gic': game_in_chitin, 'array': array_off,
                'pad': EXE_ARRAY_OFF - array_off, 'mid': mid}
    return {'gic': EXE_GAME_IN_CHITIN, 'array': EXE_ARRAY_OFF,
            'pad': 0, 'mid': 0x5C}   # CGameObject m_id (exe)


CASE = {
    'name': 'CGameAIBase::PutItemGround',
    'short': 'AIBase::PutItemGround',
    'exe': 0x463310,
    'ours': 'CGameAIBase::PutItemGround',
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x5A0,
    'members': (),
    'field_mapped': False,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'ggp_orig': 0x5B75C0,
              'ggp_ours': ('map', 'CInfGame::GetGroundPile'),
              'gd_orig': 0x599C70,
              'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'pibs_orig': 0x480760,
              'pibs_ours': ('map', 'CGameContainer::PlaceItemInBlankSlot'),
              'rd_orig': 0x59A010,
              'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
              'suc_orig': 0x85186C,
              'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
              'ta_orig': 0x851873,
              'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    geo = _geo(side, pe)
    this = blk_alloc(CASE['this_size'])
    item = blk_alloc(0x80)
    container = blk_alloc(0x40)
    out_cell = blk_alloc(4)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('item', item, 4, 'val')])

    # GetGroundPile's id argument is pItem->m_id, seeded at each image's
    # own CGameObject offset (exe 0x5c).
    m.uc.mem_write(item + geo['mid'], struct.pack('<I', inp['itemId']))

    if side == 'ours':
        suc, ta = addrs['suc_ours'], addrs['ta_ours']
    else:
        suc, ta = addrs['suc_orig'], addrs['ta_orig']
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    # padded CInfGame pointer: ours' embedded array lands exactly where
    # the exe's lea [eax+0x372c] points (c4052d0 seam).
    m.uc.mem_write(chitin + geo['gic'],
                   struct.pack('<I', game + geo['pad']))
    m.uc.mem_write(suc, bytes([0]))        # SUCCESS
    m.uc.mem_write(ta, bytes([4]))         # THREAD_ASYNCH (seeded equal)

    # CInfGame::GetGroundPile: receiver is the CInfGame pointer, which
    # the pad seam shifts on ours -> mask the receiver lane only.
    m.add_stub({'name': 'CInfGame::GetGroundPile', 'kind': 'code',
                'addr': addrs['ggp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['containerId']}})
    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['deny'] == 'success':
        gd['default'] = {'writes': [(2, [container])], 'ret': 0}
    else:
        gd['default'] = {'ret': inp['deny']}
    m.add_stub(gd)
    # PlaceItemInBlankSlot: receiver = the container GetDeny wrote into
    # the out slot (same heap address both sides), args (pItem, 1,
    # 0x7fff) all image-independent.
    m.add_stub({'name': 'CGameContainer::PlaceItemInBlankSlot', 'kind': 'code',
                'addr': addrs['pibs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})
    return m


SETS = {
    # 1. full path: pile found, deny SUCCESS -> PlaceItem(pItem,1,0x7fff)
    #    then ReleaseDeny
    's01-baseline': dict(itemId=0x1234, containerId=0x4001, deny='success'),
    # 2. GetGroundPile returns INVALID_INDEX (-1): the 0x46332b je makes
    #    every downstream call disappear
    's02-pile-invalid': dict(itemId=0x1234, containerId=-1, deny='success'),
    # 3. pile id one off INVALID: passes the gate
    's03-pile-minus-two': dict(itemId=0x1234, containerId=-2, deny='success'),
    # 4. deny rc 4 != SUCCESS: neither PlaceItem nor ReleaseDeny runs
    's04-deny-busy': dict(itemId=0x1234, containerId=0x4001, deny=4),
    # 5. deny rc 2 (the retry-state miss value from c4052d0): same skip
    's05-deny-retry-state': dict(itemId=0x1234, containerId=0x4001, deny=2),
    # 6. different item id + pile id 1 (smallest sane pile)
    's06-alt-ids': dict(itemId=0x9876, containerId=1, deny='success'),
    # 7. item id 0, pile id 0x7ffffffe (just under INVALID)
    's07-id-edges': dict(itemId=0, containerId=0x7FFFFFFE, deny='success'),
}
