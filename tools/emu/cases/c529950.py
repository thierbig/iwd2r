"""0x529950 CProjectile84D8B8::Fire (type-1 projectile: deliver-on-fire).

Shape (exe 0x529950-0x529986, /tmp/task97-nsb10c/a99.txt; ours 0x6ce9b0,
objdump):

    this->m_pArea              = pArea   (arg0)  exe +0xEA / ours +0x108
    this->m_sourceId           = source  (arg1)  exe +0x72 / ours +0x7C
    this->m_targetId           = target  (arg2)  exe +0x76 / ours +0x80
    this->m_callBackProjectile = -1              exe immediate
        (0x52996f mov dword [esi+0x7a],-1) / ours loads its real static
        [0xC56844] (0x6ce9ce) -- pefile-verified FFFFFFFF, byte-equal
        value: the STORED dwords compare, only the load path differs
        (c509b80 typecheck-static rule; reads are never compared).
    this->OnArrival()          -- fake vtable slot +0x70, NO stack args.
        BOTH sides dispatch to the BASE CProjectile::OnArrival: the
        exe's class vtable 0x84D8B8 slot +0x70 = 0x529FB0 = base vtable
        0x84D7B8 slot +0x70 (no override); ours' vtable 0xc61bf0 slot
        +0x70 -> ILT 0x41d9c1 -> ?OnArrival@CProjectile@@UAEXXZ (no
        override either).  84D8B8 is the deliver-on-fire projectile --
        OnArrival IS the delivery, so the stub records it and returns.
    this->~CProjectile84D8B8(1) -- fake vtable slot 0, the per-class
        SCALAR DELETING dtor with delete-flag 1 (exe push 1 at
        0x52997a, ours push $1 -- clean both sides).  Self-deleting
        Fire: the anchor is 84D8B8's own deleting dtor (exe 0x5308E0 /
        ours ??_ECProjectile84D8B8@@UAEPAXI@Z via ILT 0x41981c), NOT
        the base's.  The exe guards it with `test esi,esi / je`
        (0x529979) -- dead, esi = this was already dereferenced for the
        OnArrival call; ours has no guard.  Same calls either way.
    ret 0x1C -- six C++ args (CGameArea*, LONG, LONG, CPoint by value,
        LONG, SHORT) = 7 stack slots.  Args 3-6 (targetPos.x/.y,
        nHeight, nType) are never read by either side: 'edges' fills
        every slot with extremes + pad garbage (nType slot 0xABCD8000)
        to pin that neither side lets an unread slot leak into a store.

LAYOUT DRIFT (real finding, reconciled by field_map -- NOT waived):
m_sourceId 0x72 -> 0x7C, m_targetId 0x76 -> 0x80, m_callBackProjectile
0x7A -> 0x84 (the same +0x0A CGameObject-base drift family as
c5749a0/c574aa0), m_pArea 0xEA -> 0x108 (drift grows to +0x1E across
the effect-list/terrain members).  CASE['field_mapped'] bridges all
four (exe_only/ours_only empty; the benign m_excludedTargets warning).

Seams: ONE fake vtable on this (slot 0 dtor anchor, slot +0x70 OnArrival
anchor, rest 0xDEADBEEF; ours' anchors are its real mapped callees, so
ours' plant equals its true vtable content at the live slots).  No g2
seam -- Fire never touches the object array or any global.  Returns
'void' (callers ignore eax; the stub rets make it 0 anyway).

SETS cover:
  basic  common path: OnArrival then dtor(1); ids 0x1234/0x5678.
  zero   all-zero args: same two calls, zero field stores.
  neg    -1/-2/-3 ids and area, INT_MIN targetPos.y: sign handling.
  edges  unread slots filled with extremes + pad garbage (nType slot
         0xABCD8000 -- the SHORT arg is read as a word only, and by
         NEITHER side here).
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
}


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

    for name, val in inp.items():
        m.set_arg(name, 0, struct.pack('<I', val))

    # OnArrival(): receiver = this, no stack args
    m.add_stub({'name': 'CProjectile::OnArrival', 'kind': 'code',
                'addr': addrs['onarr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # scalar deleting dtor(delete flag): receiver = this, one stack arg
    m.add_stub({'name': '~CProjectile84D8B8', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m
