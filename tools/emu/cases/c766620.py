"""0x766620 CObjectMarker::CObjectMarker(), emulated against our port of
the same constructor (src/CObjectMarker.cpp CObjectMarker::CObjectMarker).

Shape (exe 0x766620..0x76665e, ours ??0CObjectMarker@@QAE@XZ): call the
base CGameObject ctor (exe 0x4c7b30, ours via the ILT at 0x4147cc into
??0CGameObject@@QAE@XZ), store the CObjectMarker vtable at [this], the
CList vtable at this+0x6e, zero the five CList fields (+0x72 head, +0x76
tail, +0x7a count, +0x7e free, +0x82 blocks), set m_nBlockSize=10 at
+0x86, and copy the TYPE_OBJECT_MARKER byte into m_objectType at +0x4
(exe reads ds:0x84c504, ours reads
?TYPE_OBJECT_MARKER@CGameObject@@2EB -- both 64).  Returns this in EAX.

Waivers, all listing-verified (exe 0x766620 listing / ours 0x6b0c50
listing):
1.  Base-ctor seam: the base CGameObject ctor is stubbed on both sides
    under the same name ('CGameObject::CGameObject', thiscall nargs 0,
    compared call) -- its body is the base class's fixture surface
    (CString m_typeAI init via exe 0x40ae80/0x40b6e0 vs ours
    0x41c882/0x414e0c, id-source globals exe 0x851878 vs ours 0xc58b00)
    and belongs to the CGameObject ctor row, not this one.  The compared
    call proves both sides call their base ctor once with this; ours'
    ILT thunk (0x4147cc, one jmp, no writes) precedes the stub hit at
    0x595590.
2.  Vtable stores normalized (vptr_norm): exe stores 0x85c1a4 at [this]
    and 0x85c210 at this+0x6e; ours stores 0xc63944 / 0xc63930.  All
    four are own-image pointers, zapped to 0 on both sides -- the
    compared property is "a vtable pointer was stored at +0 and +0x6e",
    not the address.
3.  Store ORDER: the exe zeroes the CList fields first and stores the
    two vtables afterwards; ours stores both vtables first (0x6b0c5f,
    0x6b0c65) and zeroes afterwards -- compiler scheduling of the
    inlined CList member ctor, not a semantic difference.  Every store's
    address, size and value match, so the verdict is EQUAL(state).
4.  Type-byte source: exe reads ds:0x84c504, ours reads its
    ?TYPE_OBJECT_MARKER@CGameObject@@2EB static (0xc5868c, = 64); both
    slots are seeded 64 so the m_objectType store at +0x4 compares by
    value.

The stack lane (prologue pushes, ours' [ebp-4] this backup) is dropped
by the verdict on both sides.  No ours-side offset is pinned: the
constructor writes its own fields, the fixture only plants the constant
byte.  Undriven: nothing -- the ctor has no inputs, one set covers it.
"""

CASE = {
    'name': 'CObjectMarker::CObjectMarker',
    'short': 'ctor calls the base and stamps vtables + empty id list + '
             'type byte',
    'exe': 0x766620,
    'ours': ('map', '??0CObjectMarker@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CObjectMarker',
    'this_size': 0x8A,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',       # returns this
    'extra': {
        'bc_orig': 0x4C7B30,
        'bc_ours': ('map', '??0CGameObject@@QAE@XZ'),
        'tom_orig': 0x84C504,
        'tom_ours': ('map', '?TYPE_OBJECT_MARKER@CGameObject@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # TYPE_OBJECT_MARKER source byte: exe ds:0x84c504, ours 0xc5868c
    m.uc.mem_write(addrs['tom_' + side], bytes([64]))

    # base CGameObject ctor: stubbed under one name on both sides so the
    # call compares (waiver 1); no action -- the derived ctor's own
    # stores carry the row
    m.add_stub({'name': 'CGameObject::CGameObject', 'kind': 'code',
                'addr': addrs['bc_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


W = {}

SETS = {
    'plain': dict(W),
}
