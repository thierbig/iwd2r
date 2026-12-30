"""0x529950 CProjectile84D8B8::Fire (type-1 projectile: deliver-on-fire).

Shape (exe 0x529950-0x529986; ours ?Fire@CProjectile84D8B8@@...,
src/CProjectile.cpp:3315-3327):

    this->m_targetId           = target  (arg2)  exe 0x52995f, +0x76
    this->m_sourceId           = source  (arg1)  exe 0x529964, +0x72
    this->m_pArea              = pArea   (arg0)  exe 0x529969, +0xEA
    this->m_callBackProjectile = -1              exe 0x52996f mov dword
        [esi+0x7a],-1 / ours loads its real static (CGameObjectArray::
        INVALID_INDEX) -- the STORED dwords compare, only the load path
        differs (reads are never compared).
    this->OnArrival()          -- virtual, fake vtable slot +0x70, NO
        stack args, exe 0x529976 call [eax+0x70].  BOTH sides dispatch
        to the BASE CProjectile::OnArrival: the exe's class vtable
        0x84D8B8 slot +0x70 = 0x529FB0 (no override); ours' real vtable
        ??_7CProjectile84D8B8@@6B@ slot +0x70 = ?OnArrival@CProjectile@
        @UAEXXZ (no override either).  84D8B8 is the deliver-on-fire
        projectile -- OnArrival IS the delivery, so the stub records it
        and returns.
    this->~CProjectile84D8B8(1) -- fake vtable slot 0, the per-class
        SCALAR DELETING dtor with delete-flag 1 (exe push 1 at
        0x52997a).  Self-deleting Fire: the anchor is 84D8B8's own
        deleting dtor (exe 0x5308E0 / ours
        ??_ECProjectile84D8B8@@UAEPAXI@Z), NOT the base's.  The exe
        guards it with `test esi,esi / je` (0x529979) -- dead: esi =
        this was already stored through at 0x52995f; ours has no guard.
        Same calls either way.
    ret 0x1C -- six C++ args (CGameArea*, LONG, LONG, CPoint by value,
        LONG, SHORT) = 7 stack slots.  Args 3-6 (targetPos.x/.y,
        nHeight, nType) are never read by either side: 'edges' fills
        every slot with extremes + pad garbage (nType slot 0xABCD8000)
        to pin that neither side lets an unread slot leak into a store.

LAYOUT: the four members sit at the SAME offsets on both sides (build()
asserts 0x72/0x76/0x7A/0xEA on each; the drift this case was written
for -- m_sourceId +0x0A, m_pArea +0x1E -- ended with the task-107
CProjectile fix).  CASE['field_mapped'] stays: the identity map is what
names the writes by member.

Seams: ONE fake vtable on this (slot 0 dtor anchor, slot +0x70 OnArrival
anchor, rest 0xDEADBEEF; both anchors are the sides' REAL vtable content
at those slots, so the plant hides no dispatch).  No g2 seam -- Fire
never touches the object array or any global.  Returns 'void' (callers
ignore eax; the stub rets make it 0 anyway).

SETS cover:
  basic  common path: OnArrival then dtor(1); ids 0x1234/0x5678.
  zero   all-zero args: same two calls, zero field stores (the write
         LIST is compared in order, so the stores of 0 are seen).
  neg    -1/-2/-3 ids and area, INT_MIN targetPos.y: sign handling.
  edges  unread slots filled with extremes + pad garbage (nType slot
         0xABCD8000 -- the SHORT arg is read as a word only, and by
         NEITHER side here).
  peek-basic / peek-neg  same as basic / neg, but the OnArrival stub
         records the four members AS THEY ARE AT THE CALL ('peek').

Second read (listing 0x529950-0x529A8F against src/CProjectile.cpp:3314-3327):
the listing is the source, store for store, call for call; the write
order is target, source, area, callback (-1), then OnArrival, then the
deleting dtor.  What the four first sets could not see: the write list
and the call list are compared apart from each other, so a store that
lands AFTER the delivery (OnArrival reading a stale m_targetId or
m_pArea) compared EQUAL with one that lands before it.  The 'peek' sets
close that: the stub's record carries the four members read at call
time.  Control: with the exe's store 0x529969 (mov [esi+0xea],edx)
NOPed the peek set reads pArea 0 on the exe side against 0x00112233 on
ours -- DIFF, as it must.  NOT TESTED here: the two stubbed callees,
CProjectile::OnArrival 0x529FB0 (the delivery: callback, arrival sound,
RemoveSelf of field_182, DeliverEffects, Delete(m_id), delete this) and
the deleting dtor 0x5308E0 -- neither has a case.  0x529990/0x5299B0,
which share this row's byte range, are the CProjectile BASE scalar
deleting thunk and complete dtor (effect list at +0x82, 0x7FB278 on
+0x7E, ~CString 0x7FCC1A on +0x17E, CSound dtor 0x7A8E20 on +0xEE,
0x7FB298 on +0x7E, CGameObject dtor 0x4C7F60) -- another function, no
case either.
"""

import struct

THIS_SIZE = 0x1B0             # ours stores through +0x10C; exe through 0xEE
VTBL_SIZE = 0x100             # live slots: 0 (dtor) and 0x70 (OnArrival)

CASE = {
    'name': 'CProjectile84D8B8::Fire',
    'short': '84D8B8::Fire',
    'exe': 0x529950,
    'ours': 'CProjectile84D8B8::Fire',
    'convention': 'thiscall',
    'this_class': 'CProjectile84D8B8',
    'this_size': THIS_SIZE,
    'members': ('m_sourceId', 'm_targetId', 'm_callBackProjectile',
                'm_pArea'),
    'field_mapped': True,
    'extra': {
        # vtable slot +0x70: exe hooks its real base OnArrival 0x529FB0
        # (= base vtable 0x84D7B8's slot -- no 84D8B8 override); ours
        # its real ?OnArrival@CProjectile@@UAEXXZ.
        'onarr_orig': 0x529FB0,
        'onarr_ours': ('map', '?OnArrival@CProjectile@@UAEXXZ'),
        # vtable slot 0: the per-class scalar deleting dtor, delete
        # flag 1 (exe 0x5308E0 = 84D8B8's real dtor; ours its real
        # ??_ECProjectile84D8B8@@UAEPAXI@Z).
        'dtor_orig': 0x5308E0,
        'dtor_ours': ('map', '??_ECProjectile84D8B8@@UAEPAXI@Z'),
    },
    'returns': 'void',
}

SETS = {
    'basic': dict(pArea=0x00112233, source=0x1234, target=0x5678,
                  tx=100, ty=200, nHeight=30, nType=1),
    'zero': dict(pArea=0, source=0, target=0,
                 tx=0, ty=0, nHeight=0, nType=0),
    'neg': dict(pArea=0xFFFFFFFD, source=0xFFFFFFFF, target=0xFFFFFFFE,
                tx=0xFFFFFFFF, ty=0x80000000, nHeight=0xFFFFFFFB,
                nType=0xFFFFFFFE),
    'edges': dict(pArea=0xBAADF00D, source=0x80000000, target=0x7FFFFFFF,
                  tx=0x7FFFFFFF, ty=0x80000000, nHeight=0x7FFFFFFF,
                  nType=0xABCD8000),
    # 'peek': the OnArrival stub records the four members as they are at
    # the call -- the write list and the call list are compared apart
    # from each other, so only this pins that all four stores precede
    # the delivery
    'peek-basic': dict(pArea=0x00112233, source=0x1234, target=0x5678,
                       tx=100, ty=200, nHeight=30, nType=1, peek=1),
    'peek-neg': dict(pArea=0xFFFFFFFD, source=0xFFFFFFFF, target=0xFFFFFFFE,
                     tx=0xFFFFFFFF, ty=0x80000000, nHeight=0xFFFFFFFB,
                     nType=0xFFFFFFFE, peek=1),
}

# m_sourceId, m_targetId, m_callBackProjectile, m_pArea -- the same on
# both sides (build() asserts the four)
PEEK_OFFS = (0x72, 0x76, 0x7A, 0xEA)


def _peek(m, raw):
    """OnArrival stub of a 'peek' set: the call record carries the four
    members read off the receiver AT THE CALL, after 'this'."""
    obj = bytes(m.uc.mem_read(raw[0] & 0xFFFFFFFF, 0xF0))
    return 0, (['this'] + ['0x%08X' % struct.unpack_from('<I', obj, o)[0]
                           for o in PEEK_OFFS])


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    # same order both sides -> same absolute addresses -> pointers compare
    this = blk_alloc(THIS_SIZE)
    vtbl = blk_alloc(VTBL_SIZE)
    # seven scalar stack slots: pArea, source, target, targetPos.x,
    # targetPos.y, nHeight, nType (the SHORT pushed as a padded dword)
    blocks = [blk_alloc(4) for _ in range(7)]
    names = ('pArea', 'source', 'target', 'tx', 'ty', 'nHeight', 'nType')
    args = [(n, b, 4, 'val') for n, b in zip(names, blocks)]

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, args)

    off = ctx['off'][side]
    if side == 'orig':
        # frozen listing offsets (a99.txt 0x52995f/64/69/6f)
        assert off['m_sourceId'] == 0x72
        assert off['m_targetId'] == 0x76
        assert off['m_callBackProjectile'] == 0x7A
        assert off['m_pArea'] == 0xEA
    else:
        # live pdb offsets; exe-aligned since the task-107 CProjectile
        # fix (field_map identity)
        assert off['m_sourceId'] == 0x72
        assert off['m_targetId'] == 0x76
        assert off['m_callBackProjectile'] == 0x7A
        assert off['m_pArea'] == 0xEA

    # fake vtable: slot 0 deleting dtor, slot +0x70 OnArrival, rest a
    # loud sentinel.  ours' anchors are its real mapped callees.
    slots = {0: addrs['dtor_' + side], 0x70: addrs['onarr_' + side]}
    for s in range(0, VTBL_SIZE, 4):
        m.uc.mem_write(vtbl + s,
                       struct.pack('<I', slots.get(s, 0xDEADBEEF)))
    m.set_this(0, struct.pack('<I', vtbl))
    m.uc.mem_write(this, struct.pack('<I', vtbl))

    for name in names:
        m.set_arg(name, 0, struct.pack('<I', inp[name]))

    # OnArrival(): receiver = this, no stack args
    onarr = {'name': 'CProjectile::OnArrival', 'kind': 'code',
             'addr': addrs['onarr_' + side], 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'default': {'ret': 0}}
    if inp.get('peek'):
        onarr['action'] = _peek
    m.add_stub(onarr)
    # scalar deleting dtor(delete flag): receiver = this, one stack arg
    m.add_stub({'name': '~CProjectile84D8B8', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m
