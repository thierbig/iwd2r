"""0x5102B0 CMessageStoreRemoveItem::MarshalMessage -- differential emu case.

exe: null-guard assert, *dwSize = 0x1C, static-size assert, then copy
m_store (8) + m_itemId (8) + field_1C/field_20/field_24 (ints) into
*pData via two CResRef::GetResRef() calls (0x78AA20) and three dword
loads from this+0x1C/0x20/0x24. ours is the same sequence written as
memcpys + int stores (CMessage.cpp 26219..26247).

Waivers (exe vs ours differences the case absorbs, none behavioural):
1.  CResRef::GetResRef is called by both sides (exe 0x78AA20, ours the
    map symbol) -- stubbed as the identity thiscall (ret 'ecx') on both,
    ours marked inline_ok in case RelWithDebInfo folds it; the copies
    then read the same planted m_store/m_itemId bytes.
2.  STATICBUFFERSIZE: exe reloads the file-static DAT_008ABE0C from
    memory for the dwSize guard; ours folds its 0x4000 constant at
    compile time (CMessage.cpp:49) and has no such static -- seeded
    exe-side only with the same 0x4000 both effectively compare
    against (guard passes identically).
3.  CUtil::UtilAssert stubbed both sides (noreturn, all arg masks 0):
    it must not fire -- a call is a hard failure on either side.
4.  this-field offsets: exe literals 0xC/0x14/0x1C/0x20/0x24; ours read
    live from the PDB via layout.our_offsets('CMessageStoreRemoveItem').

SETS vary every copied field (both resrefs, all three ints, plus an
all-zero shape), so the final-state compare pins each write's source
and position; the 0xDEAD dwSize witness proves the 0x1C store.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (docs/evidence/5102B0.md)
EXE_STORE = 0xC    # CMessageStoreRelease-style CResRef m_store
EXE_ITEM = 0x14    # CResRef m_itemId
EXE_F1 = 0x1C      # int field_1C
EXE_F2 = 0x20      # int field_20
EXE_F3 = 0x24      # int field_24
EXE_SBZ = 0x8ABE0C  # STATICBUFFERSIZE file-static (exe reloads it)

CASE = {
    'name': 'CMessageStoreRemoveItem::MarshalMessage',
    'short': 'store-remove-item marshal: write dwSize=0x1C then '
             'm_store, m_itemId and three ints into *pData',
    'exe': 0x5102B0,
    'ours': 'CMessageStoreRemoveItem::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageStoreRemoveItem',
    'this_size': 0x28,
    'members': ('m_store', 'm_itemId', 'field_1C', 'field_20', 'field_24'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'grr_orig': 0x78AA20,
        'grr_ours': ('map', '?GetResRef@CResRef@@QBEPBEXZ'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'sbz_orig': EXE_SBZ,
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    # BYTE** : the arg is &pData, *pData is the marshal target buffer
    pbuf = blk_alloc(0x20)
    pdata = blk_alloc(4)
    dwsize = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pData', pdata, 4, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cl = layout.our_offsets(pdb, 'CMessageStoreRemoveItem')
        store_rel = cl['m_store'][0]
        item_rel = cl['m_itemId'][0]
        f1_rel = cl['field_1C'][0]
        f2_rel = cl['field_20'][0]
        f3_rel = cl['field_24'][0]
    else:
        store_rel, item_rel = EXE_STORE, EXE_ITEM
        f1_rel, f2_rel, f3_rel = EXE_F1, EXE_F2, EXE_F3

    m.uc.mem_write(this + store_rel, inp['store'])
    m.uc.mem_write(this + item_rel, inp['item'])
    m.uc.mem_write(this + f1_rel, pack('<i', inp['i1']))
    m.uc.mem_write(this + f2_rel, pack('<i', inp['i2']))
    m.uc.mem_write(this + f3_rel, pack('<i', inp['i3']))

    # out-buffer witnesses so every marshal store is visible in
    # final state: *pData -> pbuf, pbuf filled with 'Z', *dwSize = 0xDEAD
    m.uc.mem_write(pdata, pack('<I', pbuf))
    m.uc.mem_write(pbuf, b'Z' * 0x20)
    m.uc.mem_write(dwsize, pack('<I', 0xDEAD))
    # exe reloads the file-static for its size guard (waiver 2)
    if side == 'orig':
        m.uc.mem_write(addrs['sbz_orig'], pack('<I', 0x4000))

    for nm in ('grr', 'assert'):
        if nm == 'grr':
            cfg = {'name': 'CResRef::GetResRef', 'kind': 'code',
                   'addr': addrs['grr_' + side], 'conv': 'thiscall',
                   'nargs': 0, 'pop': 0, 'arg_masks': [0],
                   'ret': 'ecx', 'inline_ok': True}
        else:
            cfg = {'name': 'CUtil::UtilAssert', 'kind': 'code',
                   'addr': addrs['assert_' + side], 'conv': 'cdecl',
                   'nargs': 4, 'pop': 0,
                   'arg_masks': [0, 0, 0, 0], 'noreturn': True}
        m.add_stub(cfg)

    return m


BASE = dict(store=b'STOR01\x00\x00', item=b'AROW01\x00\x00',
            i1=0x11111111, i2=-2, i3=0x2448)

SETS = {
    'typical': BASE,
    # every copied field zero (the empty-resref / unset-int shape)
    'zeros': dict(BASE, store=bytes(8), item=bytes(8),
                  i1=0, i2=0, i3=0),
    # distinct resref strings + sign-flipped ints: pins the memcpy
    # source binding per field
    'alt': dict(BASE, store=b'POTN10\x00\x00', item=b'RING05\x00\x00',
                i1=0x7F223344, i2=0x11, i3=-5),
}
