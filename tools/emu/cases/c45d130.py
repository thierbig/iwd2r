"""0x45D130 CGameAIBase::RemoveFromArea() -> void.

Detach-and-free: CGameObject::RemoveFromArea() runs first (DIRECT call
on both sides -- exe 0x45d133 call 0x4c7f60; ours 0x4D8413 call, the
base implementation called non-virtually), then
g_pBaldurChitin -> m_pObjectGame -> m_cObjectArray receives
Delete(m_id, THREAD_ASYNCH, NULL, INFINITE) (exe 0x45d138-0x45d15a:
chitin 0x8cf6dc, +0x1c54, m_id [esi+0x5c], THREAD_ASYNCH byte static
0x851873 zero-extended into ecx, pushes -1/0/ecx/edx, lea ecx,[eax+
0x372c], call 0x59a530; ours 0x4D8418-0x4D843A same shape through
accessor thunks).  Delete's BYTE return compares against the static
CGameObjectArray::SUCCESS byte (exe cmp al,[0x85186c] 0x45d15f; ours
cmp al,[0xc58af4] 0x4D843F -- both 0):

- SUCCESS -> `delete this` through vtable slot 0, the scalar deleting
  dtor with flag 1 (exe 0x45d182-0x45d18c test esi,esi / push 1 /
  call [eax]; ours 0x4D8447-0x4D844D) -- the case poisons a fake
  vtable's slot 0 so the dispatch lands on a recorded stub.
- anything else -> UtilAssert(0x1ae6, file, "FALSE", 0) (exe
  0x45d167-0x45d178, cdecl; ours 0x4D8451-0x45d8462 pushes
  0 / "FALSE" / __FILE__ / __LINE__ then call) and RETURNS -- the exe
  falls through to pop esi; ret 0x45d181 (dead code, the real dialog
  never returns), ours' __declspec(noreturn) (src/CUtil.h:12) merges
  the arm into an int3 tail 0x4D8467.  The stub is noreturn on both
  sides: the run ends AT the call and run_case's terminated-compare
  gives EQUAL (c7af060 precedent).

ARG MASKS: __LINE__ (exe 0x1ae6 vs ours' 0xa7b) is a compile artifact
and file/#cond/text point into per-image string data, so the UtilAssert
stub masks all four args to 0 -- call presence plus count pins the arm
(c7af060 arg_masks [0,0,0,0]).  Delete's THREAD_ASYNCH argument is a
BYTE parameter compared at the byte (arg_masks index 2 = 0xFF): the exe
zero-extends the static into ecx (0x45d146 xor ecx,ecx) while ours does
`mov dl,[0xc58afb]` 0x4D842A into the post-thunk edx whose upper bits
are unspecified -- the exact shape _rec_args' mask note describes.
m_id is seeded per side through field_mapped (ours' compiled push
[esi+0x5c] 0x4D8437 happens to match the exe's +0x5c, but the fixture
reads it live, don't assume).
"""

import struct

VT_DTOR = 0x0           # fake vtable slot 0 (scalar deleting dtor):
                        # `call [eax]` after `mov eax,[esi]` reads [vt+0]

_GEO = {}               # side -> {'game': chitin m_pObjectGame,
                        #          'arr': CInfGame m_cObjectArray}


def _geo(side, pe):
    """m_pObjectGame / m_cObjectArray per side: exe from the src
    /* XXXX */ comments (vanilla literals, never rot); ours live from
    the build PDB so a main-side layout move fails loudly."""
    if side not in _GEO:
        from pathlib import Path
        import layout
        src = Path(__file__).resolve().parents[3] / 'src'
        if side == 'orig':
            _GEO[side] = {'game': layout.exe_offsets_dir(
                'CBaldurChitin', src)['m_pObjectGame'],
                'arr': layout.exe_offsets_dir(
                    'CInfGame', src)['m_cObjectArray']}
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            _GEO[side] = {'game': layout.our_offsets(
                pdb, 'CBaldurChitin')['m_pObjectGame'][0],
                'arr': layout.our_offsets(
                    pdb, 'CInfGame')['m_cObjectArray'][0]}
    return _GEO[side]


CASE = {
    'name': 'CGameAIBase::RemoveFromArea',
    'short': 'AIBase::RemoveFromArea',
    'exe': 0x45D130,
    'ours': 'CGameAIBase::RemoveFromArea',
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x5A0,
    'members': ('m_id',),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'rfa_orig': 0x4C7F60,
              'rfa_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
              'del_orig': 0x59A530,
              'del_ours': ('map',
                           '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    geo = _geo(side, pe)
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x4000)
    objarray = blk_alloc(0x40)
    vt = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    # chitin -> m_pObjectGame -> m_cObjectArray at each side's own live
    # offsets (exe 0x45d13d +0x1c54 / 0x45d154 +0x372c).
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + geo['game'], struct.pack('<I', game))
    m.uc.mem_write(game + geo['arr'], struct.pack('<I', objarray))
    # fake vtable, slot 0 poisoned: `delete this` dispatches to a
    # recorded stub (flag 1, scalar deleting dtor) on both sides.
    m.uc.mem_write(this, struct.pack('<I', vt))
    m.uc.mem_write(vt + VT_DTOR, struct.pack('<I', STUB_PAGE + VT_DTOR))
    m.set_this(off['m_id'], struct.pack('<i', inp['m_id']))

    # base implementation, DIRECT (non-virtual) on both sides.
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['rfa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # Delete(m_id, THREAD_ASYNCH, NULL, INFINITE) -> BYTE rc in al;
    # flag arg byte-masked (see docstring).
    m.add_stub({'name': 'CGameObjectArray::Delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'default': {'ret': inp['del_rc']}})
    m.add_stub({'name': 'CGameAIBase::`scalar deleting dtor`', 'kind': 'code',
                'addr': STUB_PAGE + VT_DTOR, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    # UtilAssert: all four args masked (compile artifacts / per-image
    # string data); noreturn -- run ends at the call on both sides.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'arg_masks': [0, 0, 0, 0],
                'default': {'ret': 0}, 'noreturn': True})
    return m


SETS = {
    # 1. SUCCESS -> slot-0 deleting dtor fires with flag 1
    's01-delete-success-dtor': dict(del_rc=0, m_id=0x1234),
    # 2. non-SUCCESS -> UtilAssert noreturn on both sides
    's02-delete-fail-assert': dict(del_rc=2, m_id=0x1234),
    # 3. another failure byte -- same assert arm
    's03-delete-fail-rc3': dict(del_rc=3, m_id=0x1234),
    # 4. negative m_id: full-dword push through Delete
    's04-id-negative': dict(del_rc=0, m_id=-1),
    # 5. zero m_id
    's05-id-zero': dict(del_rc=0, m_id=0),
}
