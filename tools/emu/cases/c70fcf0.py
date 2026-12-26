"""0x70FCF0 CGameChunk::RemoveFromArea()

Unregisters a shattered/gibbed creature chunk (vtable 0x85BF10,
src/CGameChunk.cpp:211): the qualified base call CGameObject::
RemoveFromArea() (0x4C7F60, static dispatch -- both sides call it
directly, no vcall), then g_pBaldurChitin->GetObjectGame()->
GetObjectArray()->Delete(m_id, THREAD_ASYNCH, NULL, INFINITE)
(0x59A530, thiscall callee-pop 0x10).  The exe inlines the two getters
as the deref chain [0x8CF6DC] -> +0x1C54 -> +0x372C and reads the
CGameObjectArray enum constants from image bytes: THREAD_ASYNCH at
0x851873 and SUCCESS at 0x85186C are both statically initialized 0
(src/CGameObjectArray.cpp:11,32) -- ours bakes the same zero reads
against its own statics, so both sides see 0 without planting.  On
Delete != SUCCESS (byte compare) the ObjCreature.cpp:13954 assert
0x3682/0x8B7674/0x8A636C/NULL goes to CUtil::UtilAssert (0x780C00,
cdecl caller-pop 0x10) and the function returns WITHOUT deleting; on
SUCCESS `delete this` goes through vtable slot 0 = 0x70F750 (raw dword
read of 0x85BF10).

Fixture contract:
- `this` plants zero-filled, then the vtable pointer is planted
  manually (no constructor runs in this case; the exe ctor 0x70F4F0
  stores 0x85BF10, ours via its ??_7CGameChunk@@6B@ vftable): the
  `delete this` vcall (call dword ptr [esi]) reads slot 0 through it.
  m_id is set next (exe +0x5C listing literal;
  ours layout.our_offsets(pdb, 'CGameObject')['m_id'] -- CGameChunk's
  only base is CGameObject at +0, so the base-relative offset is the
  object offset).  Delete's stub consumes m_id, so nothing dereferences
  the CGameObject::RemoveFromArea aftermath (m_pArea is not read:
  the base call is stubbed compared on both sides, its internals
  scoped out).
- The Delete stub is the compared control-flow driver: default ret
  inp['delret'] (0 == SUCCESS -> delete path).  Args compare at
  declared widths: m_id/LONG full, threadNum BYTE-masked (both sides
  push the 0 constant; the mask keeps ours' sub-dword push shape from
  leaking dead high bits), ptr/timeout full (NULL/INFINITE=-1).  The
  del-fails sets flip the ret to non-SUCCESS: the UtilAssert stub must
  fire compared on both sides and the deleting-dtor stub must NOT (the
  control-flow proof).
- The assert pair is the deliberate-deviation shape: ours spells it as
  the UTIL_ASSERT(FALSE) macro (src/CUtil.h:34 -> CUtil::UtilAssert,
  CUtil.cpp:70) with OUR __LINE__/__FILE__ (CGameChunk.cpp:223 vs the
  exe's ObjCreature.cpp:13954 literals at 0x8B7674/0x8A636C) -- those
  args are masked; the pExpr string is "FALSE" on both sides and is
  compared by content (arg_cstr).  ours declares UtilAssert
  __declspec(noreturn) (src/CUtil.h:19, deliberate), so ours' build
  drops the post-assert continuation to an int3 guard where the exe
  keeps add esp,0x10/pop esi/ret (0x70FD3D-41): the stub is noreturn,
  halting BOTH machines at the call, and run_case compares the two
  terminations instead of ret/state (the c405140 divergence class;
  ours is the safe behavior).
- `delete this` is a virtual deleting-dtor vcall (push 1) on both
  sides; the compared stub fires on each side's own vtable target.
  ours may inline the empty dtor straight into operator delete
  (??3@YAXPAXI@Z) -- that stub is registered ours-side inline_ok so
  either shape absorbs.
- Offsets: exe listing literal +0x5C on orig; layout.our_offsets on
  ours (live, no ours literals).
returns 'void'.
"""
from pathlib import Path
from struct import pack

EXE_GCHITIN = 0x8CF6DC
EXE_GAME_IN_CHITIN = 0x1C54
EXE_GOA_IN_GAME = 0x372C

CASE = {
    'name': 'CGameChunk::RemoveFromArea',
    'short': 'CGameChunk::RemoveFromArea',
    'exe': 0x70FCF0,
    'ours': ('map', '?RemoveFromArea@CGameChunk@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x104,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'rmf_orig': 0x4C7F60,   # CGameObject::RemoveFromArea
        'rmf_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        'del_orig': 0x59A530,   # CGameObjectArray::Delete
        'del_ours': ('map',
                     '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'util_orig': 0x780C00,  # CUtil::UtilAssert
        'util_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'dels_orig': 0x70F750,  # vtable slot 0 of 0x85BF10
        'dels_ours': ('map', '??_ECGameChunk@@UAEPAXI@Z'),
        'vtbl_orig': 0x85BF10,  # CGameChunk vftable (exe ctor decode)
        'vtbl_ours': ('map', '??_7CGameChunk@@6B@'),
        'del3_ours': ('map', '??3@YAXPAXI@Z'),  # operator delete(ptr, size)
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, blk_alloc, Machine

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)

    this = blk_alloc(size)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x10)
    goa = game + EXE_GOA_IN_GAME

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # no ctor runs: plant the receiver's vtable pointer explicitly so
    # the `delete this` vcall (call dword ptr [esi]) can read slot 0
    m.uc.mem_write(this, pack('<I', addrs['vtbl_' + side]))

    # per-side offsets: exe decode literal on orig, layout on ours
    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        o_mid = 0x5C
        m.uc.mem_write(EXE_GCHITIN, pack('<I', chitin))
        m.uc.mem_write(chitin + EXE_GAME_IN_CHITIN, pack('<I', game))
    else:
        o_mid = layout.our_offsets(pdb, 'CGameObject')['m_id'][0]
        m.uc.mem_write(addrs['gchitin_ours'], pack('<I', chitin))
    m.uc.mem_write(this + o_mid, pack('<L', inp['mid']))

    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['rmf_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::Delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'default': {'ret': inp['delret']}})
    # Same callee name both sides (ours spells it via the UTIL_ASSERT
    # macro).  line/file/text are per-image literals (exe pushes
    # ObjCreature.cpp:13954, ours CGameChunk.cpp:223) -- masked; the
    # expression string is "FALSE" on both sides, compared by content.
    # ours' UtilAssert is __declspec(noreturn) (src/CUtil.h:19), so
    # ours' build compiles the post-assert continuation away to an
    # int3 guard where the exe keeps add esp/pop/ret (0x70FD3D-41):
    # noreturn halts both machines AT the call and the terminations
    # are compared instead of ret/state (c405140 divergence class).
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['util_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0xFFFF, 0],
                'arg_cstr': [False, False, True, False],
                'noreturn': True, 'default': {'ret': 0}})
    m.add_stub({'name': 'deleting dtor', 'kind': 'code',
                'addr': addrs['dels_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines the getters (deref chain above); ours calls them
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': goa}})
        # ours may inline the empty deleting dtor and call operator
        # delete (2-arg form) directly; absorb either shape
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del3_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


def _s(**kw):
    base = dict(mid=0x2A, delret=0)
    base.update(kw)
    return base


SETS = {
    # base: Delete returns SUCCESS (0) -> delete this through vtable
    # slot 0 on both sides
    'base': _s(),
    # the flip: non-SUCCESS -> ObjCreature.cpp:13954 assert path, no
    # delete (control-flow proof, both stub callees compared)
    'del-fails': _s(delret=1),
    'del-fails-ff': _s(delret=0xFF),
    # m_id boundaries at LONG width
    'mid-zero': _s(mid=0),
    'mid-neg': _s(mid=0x80000000),
    'mid-max': _s(mid=0x7FFFFFFF),
}
