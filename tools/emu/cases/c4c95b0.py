"""0x4C95B0 CGameSound::RemoveFromArea -- release the array slot, delete this.

exe 0x4C95B0: CGameObject::RemoveFromArea (0x4C7F60, direct); then
the chitin seam: eax = [0x8CF6DC] (g_pBaldurChitin), +0x1C54 ->
CInfGame, edx = m_id [esi+0x5C], cl = byte [0x851873]
(THREAD_ASYNCH), args (-1, 0, cl, edx), receiver lea ecx,[eax+0x372C]
(m_cObjectArray) -> CGameObjectArray::Delete 0x59A530 (0x4C95DA);
`cmp al,[0x85186C]` (SUCCESS, 0x4C95DF) -> else UtilAssert(FALSE,
line 0x15A, NOT stubbed and unreachable here: the Delete stub always
returns SUCCESS, c4f9590 precedent -- ours' UTIL_ASSERT is noreturn
while the exe falls through, so this arm must not fire on either
side); then `test esi,esi` (0x4C9602) and the vtable slot-0 scalar
deleting dtor with the flag 1 pushed (0x4C960C).

ours: the same port (CGameObject::RemoveFromArea(); Delete via
g_pBaldurChitin->GetObjectGame()->GetObjectArray(); delete this).

Fixture: the c405f60/c4f9590 chitin->game seam (chitin blob +
game blob; receiver == game + 0x372C on BOTH sides -- exe array
offset frozen, ours' resolved live from the PDB with game_pad =
exe_off - ours_off).  SUCCESS/THREAD_ASYNCH are static bytes seeded
per side (0 / 4).  The deleting dtor rides a fake vtable planted at
this+0 (slot 0, STUB_PAGE): receiver COMPARED -- proves ours deletes
`this` like the exe does, not some other object.  m_id is the
per-set flip; the Delete stub's arg1 (id) and the byte mask on the
thread arg keep the call shape honest.

Returns 'void' -- `void RemoveFromArea()` (src/CGameSound.h); exe
`ret` (0x4C960F).
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CGameSound::RemoveFromArea',
    'short': 'CGameSound::RemoveFromArea',
    'exe': 0x4C95B0,
    'ours': 'CGameSound::RemoveFromArea',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1B8,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'rfa_orig': 0x4C7F60,
        'rfa_ours': ('map', 'CGameObject::RemoveFromArea'),
        'del_orig': 0x59A530,
        'del_ours': ('map', 'CGameObjectArray::Delete'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
}

EXE_CHITIN_GAME = 0x1C54     # CBaldurChitin::m_pObjectGame
EXE_ARRAY_OFF = 0x372C       # CInfGame::m_cObjectArray


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)

    BLK_PTR[0] = BLK_LO
    DELV = STUB_PAGE + 0x200

    if side == 'orig':
        off_id, game_in_chitin, game_pad = 0x5C, EXE_CHITIN_GAME, 0
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_id = layout.our_offsets(pdb, 'CGameObject')['m_id'][0]
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        game_pad = EXE_ARRAY_OFF - array_off

    this = blk_alloc(0x1B8)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)
    vt = blk_alloc(0x40)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    m.uc.mem_write(this + 0, struct.pack('<I', vt))       # fake CGameSound vt
    m.uc.mem_write(vt + 0, struct.pack('<I', DELV))       # slot 0 deleting dtor
    m.uc.mem_write(this + off_id, struct.pack('<I', inp['id'] & 0xFFFFFFFF))

    # globals + chitin seam (c405f60 pattern)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin, struct.pack('<I', game + game_pad))
    m.uc.mem_write(addrs['suc_' + side], bytes([0]))      # SUCCESS
    m.uc.mem_write(addrs['ta_' + side], bytes([4]))       # THREAD_ASYNCH

    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['rfa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::Delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'default': {'ret': 0}})                   # SUCCESS, always
    m.add_stub({'name': 'CGameSound::scalar deleting dtor', 'kind': 'code',
                'addr': DELV, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    return m


SETS = {
    # plain: base RemoveFromArea, Delete(id, ASYNCH, NULL, -1), delete this
    'set1-plain': dict(id=0x1234),
    # id edge 1 (first valid slot)
    'set2-id-one': dict(id=1),
    # id high bit pattern (negative LONG)
    'set3-id-neg': dict(id=-2),
    # id 0 (unset object -- still deleted, arg compared)
    'set4-id-zero': dict(id=0),
}
