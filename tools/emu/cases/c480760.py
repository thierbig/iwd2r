"""emu case 0x480760 CGameContainer::PlaceItemInBlankSlot(pItem, bCompress, slot)
-- exe 0x480760 vs ours ?PlaceItemInBlankSlot@CGameContainer@@QAEEPAVCItem@@EF@Z
(src/CGameContainer.cpp CGameContainer::PlaceItemInBlankSlot).

Semantics (exe fully disassembled 0x480760-0x480890, ours is the port):
  UTIL_ASSERT(pItem != NULL) (line 1993) and
  UTIL_ASSERT(nRecommendedSlotNum >= 0) (line 1995) -- both fixtures valid,
  arms undriven (UtilAssert stub is noreturn; both sides compile the same
  two asserts first).
  pMsg = operator new(0xFE); the message ctor is INLINED on the exe side
  (identical shape to c464eb0's CMessageAddItem inline construction):
  CMessage base vptr 0x847b40 -> 0x848f60, m_targetId/m_sourceId (+4/+8)
  both = this->m_id ([this+0x5C] -- ours resolves m_id live from the PDB,
  0x5C today), 0x4E7840 default-ctor + 0x4E8350 copy-helper on the
  embedded m_item (+0xC) fed from &pItem->cResRef (+0xC), word copies of
  the three usage counts (+0x18/+0x1A/+0x1C/+0x1E) and the dword flags
  (+0x20), then m_slotNum (+0xFA) and m_bCompressContainer (+0xFC).
  Ours CALLS its compiled ctor ??0CMessageContainerAddItem@@QAE@ABVCItem@
  @FEHH@Z (const CItem& + short + uchar + two ints) whose CItem::operator=
  (src/CItem.cpp 0x675320-adjacent port) copies exactly {cResRef, uc1,
  uc2, uc3, wear, flags} -- the same field set the exe's inline sequence
  copies -- so both constructions land the same m_item bytes (PDB: ours
  CItem has no CString members, so no COW fixture machinery is needed).
  CMessageHandler::AddMessage([chitin+0x4980 inlined GetMessageHandler],
  pMsg, FALSE) stubbed -- the handler pointer differs per side, masked;
  CInfGame::AddDisposableItem(pItem) stubbed (game = [chitin+0x1C54]
  both sides -- ours' offset resolved live from the PDB, c511f40 drift
  note).  Returns BOOLEAN TRUE in AL ('u16').

Fixture rule -- cResRef stays EMPTY in every set (c42aba0 precedent):
  with a nonzero resref the exe's 0x4E8350 helper leaves its early-out
  (inline cmp of the two CResRef dwords at 0x4E8360) and walks real
  resource-manager machinery -- CResRef op!= 0x78ab40 / op== 0x78abb0,
  then [0x8cf6d8]+0x542 = the CChitin CResourceManager member (84u map)
  .Request(&cResRef, 1005, 1) at 0x786df0, whose resref hash faults on
  an unplanted manager (div [ecx+0xC] at 0x78b6ae) -- out of scope for
  this orchestration row.  On the empty arm both sides copy the same
  field set with zero extra calls (ours' CItem::operator= SetResRef("")
  early-outs too -- verified by the all-zero set).  m_useSound (+0x24
  dword at item+36) is copied by NEITHER side (exe caller skips it,
  ours' operator= skips it) so the fixture keeps it zero.

Stubbing shape (c464eb0 clone of the same orchestration): UtilAssert
noreturn both sides (cdecl caller-cleans, pop 0); operator new rets the
message block (the 0xFE size arg compares -- both sides agree on
sizeof(CMessageContainerAddItem)); exe's inline 0x4E7840/0x4E8350 and
ours' compiled ctor both run real, unhooked; vptr_norm normalizes the
message vptr the inline/compiled construction writes.  Undriven: both
assert arms and the operator-new fail arm (exe falls through with a
null message -- UB, unreachable in ours).

Expected verdict: all sets EQUAL.
"""

import struct
from pathlib import Path

EXE_ID = 0x5C              # CGameObject m_id
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin m_pObjectGame

CASE = {
    'name': 'CGameContainer::PlaceItemInBlankSlot',
    'short': 'Container::PlaceItemInBlankSlot',
    'exe': 0x480760,
    'ours': ('map', '?PlaceItemInBlankSlot@CGameContainer@@QAEEPAVCItem@@EF@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x200,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'alloc_orig': 0x7FC95B,
        'alloc_ours': ('map', '??2@YAPAXI@Z'),
        'addmsg_orig': 0x4F7500,
        'addmsg_ours': ('map',
                        '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'adddisp_orig': 0x5BF4B0,
        'adddisp_ours': ('map',
                         '?AddDisposableItem@CInfGame@@QAEXPAVCItem@@@Z'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'u16',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_id = layout.our_offsets(pdb, 'CGameObject')['m_id'][0]
        off_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
    else:
        off_id, off_game = EXE_ID, EXE_CHITIN_GAME

    BLK_PTR[0] = BLK_LO
    # this, item fixture, message, chitin, game, arg block -- same order
    # per side so the bump runs line up.
    this_addr = blk_alloc(0x200)
    item = blk_alloc(0x110)
    msg = blk_alloc(0x110)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x400)
    itemblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, 0x200,
                [('pItem', itemblk, 4, 'val')])
    m.set_arg('pItem', 0, struct.pack('<I', item))

    # cResRef stays 8 zero bytes (fixture rule in the docstring); the
    # varied fields are exactly the ones BOTH constructions copy.
    m.uc.mem_write(this_addr + off_id, struct.pack('<I', inp['myid']))
    m.uc.mem_write(item + 24, struct.pack('<HHHH',
                                          inp['uc1'], inp['uc2'],
                                          inp['uc3'], inp['wear']))
    m.uc.mem_write(item + 32, struct.pack('<HH', inp['flags'], inp['pad']))
    m.uc.mem_write(chitin + off_game, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    # Symmetric re-snapshot AFTER planting.
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['alloc_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'rets': [msg]})
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['addmsg_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfGame::AddDisposableItem', 'kind': 'code',
                'addr': addrs['adddisp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m


SETS = {
    # ordinary item fields, mid slot, compress on
    'normal': dict(uc1=1, uc2=2, uc3=3, wear=0x11, flags=0x22, pad=0x33,
                   slot=3, compress=1, myid=0x1111),
    # slot 0, no compression
    'slot0-nocompress': dict(uc1=1, uc2=2, uc3=3, wear=0x11, flags=0x22,
                             pad=0x33, slot=0, compress=0, myid=0x1111),
    # SHORT_MAX slot, compress on
    'slot-max': dict(uc1=1, uc2=2, uc3=3, wear=0x11, flags=0x22, pad=0x33,
                     slot=0x7FFF, compress=1, myid=0x1111),
    # full-width item fields (usage counts, wear, flags word + next word),
    # larger slot, different container id
    'alt-item': dict(uc1=0xFFFF, uc2=0, uc3=0x1234, wear=0xFFEE,
                     flags=0x8000, pad=0x7FFF, slot=250, compress=0,
                     myid=0x7654321),
    # all-zero item fixture: both constructions must land zeros
    'empty-item': dict(uc1=0, uc2=0, uc3=0, wear=0, flags=0, pad=0,
                       slot=1, compress=1, myid=0),
}
