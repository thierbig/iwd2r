"""0x506A90 CMessageSetForceActionPick::Run emu case.

c5067b0 shape (SetDrawPoly::Run) minus the chitin flag and the
overload dispatch, plus a single (GetObjectType & TYPE_AIBASE) gate:

    GetDeny dance (retry SHARED(4)/DENIED(5)) -- 0x599C70
    rc == SUCCESS:
      vtbl slot+4 GetObjectType -> (ret & 1) != 0:
        pAIBase->m_forceActionPick = (uint) *(BYTE*)(this+0xC)
      ReleaseDeny -- 0x59A010     (NOT run on deny-fail)

The store: exe writes a DWORD `local_4[0x15f]` (obj+0x57C) of the
zero-extended byte (asm block 0x506A90); ours declares BOOL
m_forceActionPick at src/CGameAIBase.h:226 (4 bytes, live-offset read
below) so the store is the same width -- not a divergence.  The obj
blob is 0x600 (covers +0x57C..0x57F), the field seeded 0xCC poison
per side: store sets overwrite it, no-store sets keep it (both
compared as final state).  this_size 0x10 (default pack after the
pack(2) pop), m_forceActionPick byte at +0xC seeded per set --
0xFF proves raw copy (no booleanization) on both sides.

GetObjectType is stubbed with the ret the gate masks: 1 stores,
0x31 (sprite) stores, 0 and 2 (bit clear) do not.  Game blob 0x100
pointer-only; ours' GetObjectGame/GetObjectArray inline_ok-stubbed
per the c5065d0 trick.  Returns 'void'.

Sets: store-1 / store-0x31 / no-store-0 / no-store-2 (each gate
side), retry (SHARED 4 -> DENIED 5 -> SUCCESS -- the --verbose
flip), deny-fail (DELETED 2: poison survives, NO ReleaseDeny),
edges (id -1, fap 0xFF).
"""

import struct
from pathlib import Path

from layout import nested_offset, our_offsets

CHITIN_GAME_ORIG = 0x1C54      # exe [chitin+0x1c54] = CInfGame*
GAME_ARRAY = 0x372C            # exe CInfGame embedded CGameObjectArray
GETDENY_ORIG = 0x599C70
RELEASEDENY_ORIG = 0x59A010

O_TARGETID = 0x4               # exe CMessageSetForceActionPick::m_targetId
O_FAP = 0xC                    # exe BOOLEAN m_forceActionPick (msg side)
O_FORCE_OBJ = 0x57C            # exe CGameAIBase::m_forceActionPick (BOOL)

CASE = {
    'name': 'CMessageSetForceActionPick::Run',
    'short': 'SetForceActionPick::Run',
    'exe': 0x506A90,
    'ours': 'CMessageSetForceActionPick::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetForceActionPick',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_forceActionPick'),
    'field_mapped': False,   # offsets asserted/read per side below
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getdeny_orig': GETDENY_ORIG,
              'getdeny_ours': ('map',
                               '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGame'
                               'Object@@I@Z'),
              'releasedeny_orig': RELEASEDENY_ORIG,
              'releasedeny_ours': ('map',
                                   '?ReleaseDeny@CGameObjectArray@@QAEEHEI@'
                                   'Z'),
              'objtype_orig': 0x599A50,   # mapped-never-run anchor (c509b80)
              'objtype_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
              'getgame_ours': ('map',
                               '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame'
                               '@@XZ'),
              'getoarray_ours': ('map',
                                 '?GetObjectArray@CInfGame@@QAEPAVCGameObject'
                                 'Array@@XZ')},
    'returns': 'void',
}

SETS = {
    # TYPE_AIBASE bit set -> store 0x00000001
    'store-1': dict(id=0x1234, fap=1, obj_type=1, share=()),
    # sprite type (bit set) -> store the raw 0xFF byte, zero-extended
    'store-0x31': dict(id=0x1234, fap=0xFF, obj_type=0x31, share=()),
    # type 0: bit clear -> poison survives
    'no-store-0': dict(id=0x1234, fap=1, obj_type=0, share=()),
    # type 2: nonzero but bit clear -> poison survives
    'no-store-2': dict(id=0x1234, fap=5, obj_type=2, share=()),
    # SHARED(4) -> DENIED(5) -> SUCCESS: three GetDeny calls, one store
    'retry': dict(id=0x1234, fap=2, obj_type=1, share=(4, 5)),
    # DELETED(2): epilogue only -- poison survives, NO ReleaseDeny
    'deny-fail': dict(id=0x1234, fap=1, obj_type=1, share=(2,)),
    # boundaries: id -1, fap 0xFF
    'edges': dict(id=-1, fap=0xFF, obj_type=1, share=()),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        o_target = our_offsets(
            pdb, 'CMessageSetForceActionPick')['m_targetId'][0]
        o_fap = our_offsets(
            pdb, 'CMessageSetForceActionPick')['m_forceActionPick'][0]
        o_force = our_offsets(pdb, 'CGameAIBase')['m_forceActionPick'][0]
        ours_array = nested_offset(pdb, 'CInfGame', ('m_cObjectArray',))
        game_delta = GAME_ARRAY - ours_array
    else:
        chitin_game = CHITIN_GAME_ORIG
        o_target, o_fap, o_force = O_TARGETID, O_FAP, O_FORCE_OBJ
        assert (o_target, o_fap, o_force) == (0x4, 0xC, 0x57C)
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    obj = blk_alloc(0x600)            # covers +0x57C..0x57F (the BOOL)
    vtbl = blk_alloc(0x10)            # slot +4 only
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x100)           # pointer-only: GetDeny stubbed
    game_ptr_base = game + game_delta if side == 'ours' else game
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    m.set_this(o_target, struct.pack('<i', inp['id']))
    m.set_this(o_fap, struct.pack('<B', inp['fap']))
    m.uc.mem_write(vtbl + 4, struct.pack('<I', addrs['objtype_' + side]))
    m.uc.mem_write(obj + 0, struct.pack('<I', vtbl))
    # field poison: store sets overwrite it, no-store sets keep it
    m.uc.mem_write(obj + o_force, b'\xCC\xCC\xCC\xCC')
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_ptr_base))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    if side == 'ours':
        # ours reaches the array through its getters (inline mov chains
        # in the exe); stubbed so the chain lands on the same address.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getgame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game_ptr_base}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['getoarray_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game + GAME_ARRAY}})

    hit = {'writes': [(2, [obj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [0, None, 0xFF, None, None],
          'default': hit}
    if inp['share']:
        gs['rets'] = list(inp['share'])
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['objtype_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['obj_type']}})
    return m
