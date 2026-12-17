"""0x56D9B0 CGameObject84F0DC::RemoveFromArea -- the fireball/area
object teardown: base RemoveFromArea, then Delete(id, THREAD_ASYNCH,
NULL, INFINITE) on the game's CGameObjectArray; SUCCESS -> `delete
this` through vtable slot 0, any other rc -> UtilAssert(FALSE) (the
IcewindCGameFireball.cpp __LINE__ 493 site, present as a comment in
ours' source) and no delete.

exe end (listing): 0x56d9b0 push esi/mov esi,ecx; call 0x4c7f60 (base
CGameObject::RemoveFromArea); id [esi+0x5c]; flags cl=[0x851873]
(THREAD_ASYNCH); push -1/0/ecx/edx; lea ecx,[game+0x372c] where game
= [[0x8cf6dc]+0x1c54]; call 0x59a530 (Delete); cmp al,[0x85186c]
(SUCCESS) je 0x56da02; fail: push 0/0x8a636c/0x8af1e8/0x1ed, call
0x780c00 (UtilAssert, cdecl cleanup add esp,0x10 -- dead: never
returns live), pop esi/ret; success 0x56da02: test esi,esi / je /
mov eax,[esi] / push 1 / mov ecx,esi / call [eax] (scalar deleting
dtor, flag 1) / pop esi / ret.  ours src/CGameObject84F0DC.cpp:445;
compiled 0x59ab10 -- same shape with these deviations: modern MSVC
tail `jmp`-free direct base call via ILT 0x41f519, accessor chain
GetObjectGame/GetObjectArray as unwatched leaves (ILT 0x40ca40 /
0x40934f), NO null-guard on the delete tail (exe's test esi,esi is
dead with a non-null this), assert branch inverted (jne to the fail
block at 0x59ab51, line constant 0x1c8 with ours' own file strings --
args masked), and UtilAssert __declspec(noreturn) (src/CUtil.h) so
the fail path ends in int3 padding.

The noreturn asymmetry is modeled c487d10-style: BOTH UtilAssert
stubs carry noreturn=True, so on the fail sets both runs stop at 'ua'
with equal masked args -- faithful, because the exe's post-assert
cleanup (add esp,0x10 / pop esi / ret) only runs if a fatal assert
returned, which never happens in a live process, and ours' compiled
`return;` never emits code there at all.

Stubbed (identical names both sides):
  CGameObject::RemoveFromArea -- exe 0x4c7f60 / ours map
    ?RemoveFromArea@CGameObject@@UAEXXZ (the base body is its own
    measured surface; here it is a boundary the override calls once).
  CGameObjectArray::Delete 0x59a530 / ours map ?Delete@... -- default
    {'ret': 0}; fail sets pin 5 (DENIED) / 2 via default={'ret': ...}
    (plain-stub pins go through default, never a top-level 'ret').
    arg_masks [None,None,0xFF,None,None] (flags low byte; the &ppObj
    slot is the literal 0 on both sides).
  CUtil::UtilAssert 0x780c00 / ours map ?UtilAssert@CUtil@@SAXHPBD00@Z
    -- noreturn, all four stack args masked (exe line 0x1ed + exe
    strings vs ours line 0x1c8 + ours strings; the name+count is the
    compared surface, per c487d10 finding 3).
  CGameObject84F0DC::scalar deleting dtor -- planted vtable slot 0
    (STUB_PAGE+0x1A0), thiscall pop 4, flag arg 1 unmasked; same
    planted address on both sides so the calls_eq name matches.

Layout: no field_map -- ours' m_id sits at the same +0x5c (verified
in the compiled body: push [esi+0x5c]); the only seam is the chitin
-> game -> array chain, reconciled c405f60-style: exe
[0x8cf6dc]+0x1c54 then +0x372c frozen, ours g_pBaldurChitin /
CBaldurChitin.m_pObjectGame / CInfGame.m_cObjectArray resolved live
from the build PDB with game_pad = 0x372c - array_off so both sides
compute the same absolute Delete `this`; SUCCESS/THREAD_ASYNCH exe
0x85186c/0x851873 frozen, ours via map symbols
?SUCCESS/?THREAD_ASYNCH@CGameObjectArray planted 0/4.

Undriven arms, by design: null-this into `delete this` (the main
call target is always non-null; exe's guard is dead), Delete-forever
retry loops (Delete is a terminal single call here, unlike GetDeny).

Precedents: c405f60 (same objarray seam + Delete stub shape),
c487d10 (noreturn UtilAssert modeling, finding 3).

Expected verdict: EQUAL per set -- 'returns' is 'void', the bodies
write nothing to `this` (the dtor call is stubbed inert), and every
measured call (base, Delete, dtor / base, Delete, assert) has the
same name and count on both sides.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameObject84F0DC::RemoveFromArea',
    'short': 'CGameObject84F0DC::RemoveFromArea',
    'exe': 0x56D9B0,
    'ours': 'CGameObject84F0DC::RemoveFromArea',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'extra': {
        'base_orig': 0x4C7F60,
        'base_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        'del_orig': 0x59A530,
        'del_ours': ('map', '?Delete@CGameObjectArray@@QAEEHEPAPAV'
                     'CGameObject@@I@Z'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
    'returns': 'void',
}

DTOR_ADDR = None  # set from STUB_PAGE in build(); kept None at import.


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    dtor = STUB_PAGE + 0x1A0
    this = blk_alloc(0x100)
    vt = blk_alloc(0x10)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # Per-image seam: both sides must compute the same absolute
    # Delete `this` (game + 0x372c).  exe frozen; ours live from PDB.
    EXE_ARRAY_OFF = 0x372C
    EXE_GAME_IN_CHITIN = 0x1C54
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        game_pad = EXE_ARRAY_OFF - array_off
    else:
        game_in_chitin, game_pad = EXE_GAME_IN_CHITIN, 0

    # this: vtable (slot 0 = scalar deleting dtor) + m_id at +0x5c,
    # identical offset both sides (verified in ours' compiled body).
    m.uc.mem_write(vt, struct.pack('<I', dtor))
    m.uc.mem_write(this, struct.pack('<I', vt))
    m.uc.mem_write(this + 0x5C, struct.pack('<I', inp['id'] & 0xFFFFFFFF))

    # Chitin -> game seam (c405f60): plant the game pointer so ours'
    # unwatched GetObjectGame/GetObjectArray leaves land on the exe's
    # absolute array address.
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + game_pad))

    # SUCCESS / THREAD_ASYNCH constants (compare reads the low byte).
    if side == 'orig':
        suc, ta = 0x85186C, 0x851873
    else:
        suc, ta = addrs['suc_ours'], addrs['ta_ours']
    m.uc.mem_write(suc, bytes([0]))
    m.uc.mem_write(ta, bytes([4]))

    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})

    d = {'name': 'CGameObjectArray::Delete', 'kind': 'code',
         'addr': addrs['del_' + side], 'conv': 'thiscall',
         'nargs': 4, 'pop': 16,
         # flags slot compared on the low byte; &ppObj is literal 0.
         'arg_masks': [None, None, 0xFF, None, None],
         'default': {'ret': 0}}
    if inp['rc'] != 'ok':
        d['default'] = {'ret': inp['rc'] & 0xFF}
    m.add_stub(d)

    # noreturn on BOTH sides (c487d10 finding 3): ours' compiler marks
    # UtilAssert noreturn (fail path ends in int3); the exe's tail
    # cleanup is dead code once the fatal assert is stubbed terminal.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, 0, 0, 0],
                'default': {'ret': 0}, 'noreturn': True})

    m.add_stub({'name': 'CGameObject84F0DC::scalar deleting dtor',
                'kind': 'code', 'addr': dtor, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})

    return m


W = dict(id=0x1234, rc='ok')

SETS = {
    # SUCCESS (0): base RemoveFromArea + Delete + vtable dtor (flag 1).
    'ok': dict(W),
    # A second id pinned through the unmasked Delete arg compare
    # (both sides read +0x5c, so the plumbing must agree raw).
    'ok-id7f23': dict(W, id=0x7F23),
    # Delete returns 5: assert fires on both sides; both stubs are
    # noreturn so both runs stop at 'ua' with the name+count equal.
    'fail-denied': dict(W, rc=5),
    # Delete returns 2: same arm, different non-SUCCESS byte.
    'fail-two': dict(W, rc=2),
}
