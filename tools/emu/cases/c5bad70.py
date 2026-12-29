"""0x5BAD70 CInfGame::SwapItemPersonalInventory, in a made-up world (tools/emu/world.py).

17 sets, found by the search in that module; they reach 163 of the 172
basic blocks of the original (the search's wider 60x400 corpus reaches
164/172 with 446 EQUAL + 2 EQUAL(assert) + 12 NULL and no DIFF; the one
block only the wider corpus sees is fired by its wCount==0 sets as
EQUAL(assert), i.e. one of the two UTIL_ASSERT(wCount != 0) push blocks
0x5bb295 (id 0x3a24, take-part) / 0x5bb372 (id 0x3a2e, stack-onto)).

Full side-by-side read 0x5bad70..0x5bb5f7 vs src/CInfGame.cpp:6873-7072:
zero divergence arm-for-arm. GetCharacterId inlined (cmp ax,[ebx+0x3846]
signed jl -> m_characterPortraits [ebx+eax*4+0x382e]; else ds:0x851878 ==
0xffffffff == CGameObjectArray::INVALID_INDEX, PE byte-read) == ours'
out-of-line 0x452FE0 (NOTE: Uninline). Slot check -> 9374 (0x249e);
GetDeny 0x599c70 SHARED/DENIED retry loop -> 9373 (0x249d). MP
client-send window 0x5bae39..0x5baebc == ours' NOTE'd InControl fold
(0x5BAE6D-0x5BAEBC cited; ADR 0002). Bag arm: GetItemType 0x4e97e0
==0x3a, AddItemToBag 0x5c7b10, then stack-decrement vs
AddDisposableItem-inline fork, UpdatePersonalItemStatus virtual
[vtable+0xec] on engine [g_pBaldurChitin+0x3c4] with m_id +0x5c,
CMessageSpriteEquipment new 0xe2 + ctor 0x50b510 + AddMessage FALSE.
Autostacking loop 18..18+PERSONAL_INVENTORY_SIZE signed movsx/jl, CResRef
two-dword == +0xc/+0x10, m_flags bit-0 test, SetUsageCount(pNewItem,
usage-max+slotUsage) + SetUsageCount(pSlotItem, max). 0x7FFF fill loop ->
17999 (0x464f). Dispatch: cannot-remove check test al,4 je / test cl,0x10
je == (flagsFile & 4) == 0 || (m_flags & 0x10) != 0; take-part arm
(assert id 0x3a24 = __LINE__ 14884; new CItem 0xee 0x4e7e90; m_flags
merge formula exact); stack-onto arm (assert id 0x3a2e = 14894; the exe
re-derives ours' redundant min() ternary at 0x5bb40f..0x5bb46e, then
overrides nMove with wCount when wCount < nMove at 0x5bb470; dispose arm
CSingleLock this+0x4a04 + list this+0x4a24 vs decrement arm); swap arm
0x5bb507 stores m_items[nSlotNum]=pNewItem then pNewItem=pSlotItem in the
same order as ours. Tail: [pSprite+0x562c]=1, ProcessEffectList 0x72de60,
ReleaseDeny 0x59a010, return bResult, ret 0x1c.

8 blocks missed by the wider corpus, all benign or by-design:
- 0x5bae6d, 0x5bae93, 0x5baeb3: the removed multiplayer client-send
  window (entry past the ids-differ test, the send 0x431560 +
  ReleaseDeny + return FALSE arm; ADR 0002, named not chased; draw-5
  pins provider=1 but connected/id conditions keep both sides on the
  local flow).
- 0x5bb020, 0x5bb303, 0x5bb58c: failed-new arms (xor eax,eax after
  call 0x7fc95b) of the two CMessageSpriteEquipment news and the
  take-part CItem news; operator new never returns NULL in emu.
- 0x5bb2b3, 0x5bb390: dead add esp,0x10 behind the noreturn UtilAssert
  0x780c00 (ids 0x3a24 line 14884 and 0x3a2e line 14894).
"""
import world

CASE = world.case(0x5BAD70, 2186, 'CInfGame', 'CInfGame::SwapItemPersonalInventory', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable'), skip=('CItem::GetUsageCount',), self='chitin.m_pObjectGame', clean=True, range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'GetUsageCount#8.ret': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 2,
        'GetDeny#0.out2.m_equipment.m_items[20].cResRef': b'',
        'arg4': 1,
    }, 'fix': {}},
    'draw-1': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'GetDeny#0.out2.m_equipment.m_items[20].GetItemType()': 58,
        'AddItemToBag#0.ret': 11,
    }, 'fix': {}},
    'draw-2': {'seed': 3, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetDeny#0.ret': 0,
        'GetDeny#0.out2.m_equipment.m_items[21]': 0,
        'GetDeny#0.out2.m_equipment.m_items[22].cResRef': b'NONE',
    }, 'fix': {}},
    'draw-3': {'seed': 34, 'set': {
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 2,
        'arg1.0x0': 0,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 2,
        'arg4': 1,
    }, 'fix': {}},
    'draw-4': {'seed': 34, 'set': {
        'GetUsageCount#8.ret': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 7,
        'GetDeny#0.out2.m_equipment.m_items[20].cResRef': b'',
        'arg4': 1,
        'GetUsageCount#16.ret': 65537,
    }, 'fix': {}},
    'draw-5': {'seed': 34, 'set': {
        'GetDeny#0.out2.m_equipment.m_items[20].GetItemType()': 58,
        'chitin.cNetwork.m_nServiceProvider': 1,
    }, 'fix': {}},
    'draw-6': {'seed': 3, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetDeny#0.ret': 0,
        'GetDeny#0.out2.m_equipment.m_items[22].cResRef': b'NONE',
    }, 'fix': {}},
    'draw-7': {'seed': 34, 'set': {
        'GetUsageCount#8.ret': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 8,
        'GetDeny#0.out2.m_equipment.m_items[20].cResRef': b'',
        'arg4': 1,
    }, 'fix': {}},
    'draw-8': {'seed': 34, 'fix': {}},
    'draw-9': {'seed': 34, 'set': {
        'GetUsageCount#8.ret': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 2,
        'GetDeny#0.out2.m_equipment.m_items[20].cResRef': b'',
        'arg4': 1,
        'GetUsageCount#16.ret': 1,
    }, 'fix': {}},
    'draw-10': {'seed': 5, 'fix': {}},
    'draw-11': {'seed': 3, 'fix': {}},
    'draw-12': {'seed': 34, 'set': {
        'GetDeny#0.out2.m_equipment.m_items[20].GetItemType()': 58,
        'AddItemToBag#0.ret': 0,
    }, 'fix': {}},
    'draw-13': {'seed': 34, 'set': {
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 2,
        'arg1.0x0': 0,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 2,
    }, 'fix': {}},
    'draw-14': {'seed': 34, 'set': {
        'GetUsageCount#8.ret': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 2,
        'GetDeny#0.out2.m_equipment.m_items[20].cResRef': b'',
    }, 'fix': {}},
    'draw-15': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'GetUsageCount#8.ret': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 2,
        'GetDeny#0.out2.m_equipment.m_items[20].cResRef': b'',
        'arg4': 1,
        'chitin.cNetwork.m_nServiceProvider': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-16': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'GetUsageCount#8.ret': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 2,
        'GetDeny#0.out2.m_equipment.m_items[20].cResRef': b'',
        'arg4': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
        'chitin.cNetwork.m_bIsHost': 1,
        'GetDeny#0.out2.m_remotePlayerID': 7,
        'chitin.cNetwork.m_idLocalPlayer': 7,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
