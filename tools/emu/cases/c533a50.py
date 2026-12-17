"""emu case 0x533A50 CProjectileSprayCell::AIUpdate (ours SprayCell body).

AIUpdate() is the per-tick driver the exe FOLDS for two classes: the
spray-vtable 0x84E724 slot 0x0C (@0x84E730) and the SPBRNHND vtable
0x84E69C slot 0x0C (@0x84E6A8) both hold the same 0x533A50 body (MSVC
identical-COMDAT folding).  ours keeps the two source definitions (one
per class, CProjectileBAM.cpp).  This case traces the SprayCell entry;
the body:

  g_pBaldurChitin[0x8cf6dc] -> +m_pObjectGame (0x1c54) game;  exit when
  game.m_nTimeStop (0x4b40) != 0 AND m_nTimeStopCaster (0x4b44) !=
  this.m_id (0x5c).  Then `dec word [this+0x2a0]` (the cell lifetime,
  WORD at the base's field_2A0/field_2A1 byte pair -- SpawnSprayCells
  0x533600 copies it that way), m_animation->FrameAdvance() (m_animation
  at 0x192 is an object POINTER: mov ecx,[esi+0x192] / mov edx,[ecx] /
  call [edx] slot 0), and the SIGNED test: `jg` after
  `cmp word [this+0x2a0], 0` -- a wrapped 0xffff lifetime does NOT take
  the early return, so the teardown still runs (removed from the area,
  Delete(m_id, byte [0x851873]=THREAD_ASYNCH, NULL, INFINITE=-1) on the
  game's object array at game+0x372c, receiver lea ecx,[game+0x372c],
  and delete-this via vtable slot 0 when Delete returned SUCCESS (byte
  0x85186c = 0).

Expected verdict: EQUAL per set -- 'returns' is 'void', the measured
surface is the stub call stream (FrameAdvance / RemoveFromArea /
Delete / deleting-dtor receivers+args) plus the surviving lifetime
bytes in the this-object snapshot.

Waivers (all listing-verified under /tmp/t106c):

 1. Real vtables, not fake pockets: this's vptr is seeded with each
    side's REAL CProjectileSprayCell vtable (exe 0x84e724 / ours
    ??_7CProjectileSprayCell@@6B@) and the stubs sit at the REAL
    resolved slot targets -- slot 0 deleting dtor (exe 0x533910 / ours
    ??_ECProjectileSprayCell@@UAEPAXI@Z) and slot 0x48 RemoveFromArea
    (exe 0x4c7f60 / ours CGameObject::RemoveFromArea; ours' hierarchy
    adds no override, CGameObject.h declares it at the same /* 0048 */
    slot).  The vcalls therefore also pin ours' slot contents against
    the exe's.  The ONE exception stays two-level: m_animation is an
    object pointer -- [this+anim] = VT_ANIM (object), [VT_ANIM] =
    VT_ANIMVT (its vtable), [VT_ANIMVT] = P_FRAME (exe 0x533a8c..0x533a95).
    Pocket stubs sit at fixed STUB_PAGE addresses; VT_ANIM/VT_ANIMVT
    are STACK-region values (writes dropped from the kept-write set).

 2. Member-offset divergence (kept class-size packing family): the exe
    decs the WORD at this+0x2a0; ours composes the base's field_2A0 /
    field_2A1 bytes at the PDB-read offsets (per-side plants; asserted
    adjacent), the whole body otherwise re-derives game/ts/caster/anim/
    mid per side.  this grows via ctx['our_end'] (size = max(0x2a2,
    our_end)); reconciled by field_mapped=True.  ours keeps the two
    duplicated AIUpdate definitions where the exe folded one COMDAT --
    same source-level shape as the 0x533AE0 AddVisualToArea pair.

 3. Object-array alignment: exe reaches the CGameObjectArray at
    game+0x372c, ours at game+m_cObjectArray (0x372c, PDB-asserted);
    game = A_obj - arr and chitin = game - m_pObjectGame (0x1c54,
    PDB-asserted) PER SIDE with the per-side global planted (exe
    0x8cf6dc / ours g_pBaldurChitin, [chitin+0x1c] planted too per the
    0x52ec80 case).  ours' GetObjectGame / GetObjectArray accessors
    execute natively (un-stubbed callees are never recorded).

 4. Zero-value neutrality: the image statics are byte-identical in
    both binaries and read from each side's own image, no plants --
    SUCCESS / THREAD_ASYNCH bytes 0x00 (exe 0x85186c/0x851873, ours
    0xc528e8/0xc528ef).

 5. Delete's BYTE threadNum parameter: exe xor edx,edx / mov dl,
    [0x851873] reads clean upper bits, ours' codegen mov dl,[flag]
    keeps pointer garbage in edx[31:8] -- arg_masks [None,None,0xFF,
    None,None], the documented _rec_args BYTE-width case (0x52ec80).

 6. ours calls its helpers through ILT thunks; stubs placed at the
    map-resolved real bodies fire when the thunk jmp lands (Delete ->
    ?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z; the vcall
    targets above are resolved map symbols reached through the real
    vtable, no ILT hop).
"""

import struct
from pathlib import Path

import layout

STUB_PAGE = 0x61000000          # machine.STUB_PAGE
P_FRAME = STUB_PAGE + 0x300     # [VT_ANIMVT + 0x00] FrameAdvance

STACK_LO = 0x10000000           # machine.STACK_LO
VT_ANIM = STACK_LO + 0x100      # m_animation object pointer
VT_ANIMVT = STACK_LO + 0x120    # its vtable (slot 0 = FrameAdvance)
A_OBJ = 0x12008000              # BLK_LO + 0x8000 -> 'sent:anim'

MID_V = 1                       # m_id; time-stop caster owner value

# exe literals (CProjectileSprayCell / shared game chain)
EXE_MID = 0x5C                  # CGameObject::m_id
EXE_ANIM = 0x192                # CProjectileBAM::m_animation
EXE_LIFE = 0x2A0                # base field_2A0/field_2A1 WORD lifetime
EXE_TS = 0x4B40                 # CInfGame::m_nTimeStop
EXE_CASTER = 0x4B44             # CInfGame::m_nTimeStopCaster
EXE_ARR = 0x372C                # CInfGame::m_cObjectArray
EXE_POG = 0x1C54                # CBaldurChitin::m_pObjectGame
EXE_VPTR = 0x84E724             # SprayCell vtable (slot 0x0C = this body)
EXE_DTOR = 0x533910             # slot 0 deleting dtor
EXE_RFA = 0x4C7F60              # slot 0x48 CGameObject::RemoveFromArea

CASE = {
    'name': 'CProjectileSprayCell::AIUpdate',
    'short': 'ProjSprayCellAIUpdate',
    'exe': 0x533A50,
    'ours': ('map', '?AIUpdate@CProjectileSprayCell@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileSprayCell',
    'this_size': 0x2A2,         # exe extent 0x2a0 + WORD; ours via ctx
    'members': (),
    'field_mapped': True,
    'vptr_norm': False,
    'extra': {
        'del_orig': 0x59A530,
        'del_ours': ('map', '?Delete@CGameObjectArray@@QAEEHEPAPAV'
                            'CGameObject@@I@Z'),
        'dtor_orig': EXE_DTOR,
        'dtor_ours': ('map', '??_ECProjectileSprayCell@@UAEPAXI@Z'),
        'rfa_orig': EXE_RFA,
        'rfa_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        'vptr_orig': EXE_VPTR,
        'vptr_ours': ('map', '??_7CProjectileSprayCell@@6B@'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

_GEO = {}


def _geo(side, pe):
    if side == 'orig':
        assert EXE_LIFE + 2 == 0x2A2
        assert EXE_CASTER == EXE_TS + 4
        return {'mid': EXE_MID, 'anim': EXE_ANIM, 'a0': EXE_LIFE,
                'a1': EXE_LIFE + 1, 'ts': EXE_TS, 'caster': EXE_CASTER,
                'arr': EXE_ARR, 'pog': EXE_POG}
    pdb = Path(pe.path).with_suffix('.pdb')
    tr = layout.our_offsets(pdb, 'CProjectileSprayCell')
    ig = layout.our_offsets(pdb, 'CInfGame')
    ch = layout.our_offsets(pdb, 'CBaldurChitin')
    assert tr['m_id'][0] == EXE_MID
    # m_animation DIVERGES (ours 0x1ac vs exe 0x192 -- the BAM trail
    # members shifted the base); planted live per side, never asserted
    assert tr['field_2A1'][0] == tr['field_2A0'][0] + 1
    assert ig['m_cObjectArray'][0] == EXE_ARR
    assert ch['m_pObjectGame'][0] == EXE_POG
    return {'mid': tr['m_id'][0], 'anim': tr['m_animation'][0],
            'a0': tr['field_2A0'][0], 'a1': tr['field_2A1'][0],
            'ts': ig['m_nTimeStop'][0],
            'caster': ig['m_nTimeStopCaster'][0],
            'arr': ig['m_cObjectArray'][0], 'pog': ch['m_pObjectGame'][0]}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    geo = _geo(side, pe)

    # this-object state (waiver 1: real vptr; waiver 2: per-side
    # lifetime storage -- exe one WORD, ours the field_2A0/field_2A1
    # byte pair)
    m.uc.mem_write(this, struct.pack('<I', addrs['vptr_' + side]))
    m.uc.mem_write(this + geo['anim'], struct.pack('<I', VT_ANIM))
    m.uc.mem_write(this + geo['mid'], struct.pack('<I', MID_V))
    life = inp.get('life', 3)
    m.uc.mem_write(this + geo['a0'], struct.pack('<B', life & 0xFF))
    m.uc.mem_write(this + geo['a1'], struct.pack('<B', (life >> 8) & 0xFF))

    # m_animation double seed (waiver 1): object -> its vtable -> slot 0
    m.uc.mem_write(VT_ANIM, struct.pack('<I', VT_ANIMVT))
    m.uc.mem_write(VT_ANIMVT, struct.pack('<I', P_FRAME))

    # chitin -> game -> object-array alignment (waiver 3)
    game = A_OBJ - geo['arr']
    chitin = game - geo['pog']
    assert BLK_LO <= chitin < A_OBJ, hex(chitin)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + geo['pog'], struct.pack('<I', game))
    m.uc.mem_write(chitin + 0x1C, struct.pack('<I', game))
    m.uc.mem_write(game + geo['ts'], struct.pack('<I', inp.get('ts', 5)))
    m.uc.mem_write(game + geo['caster'],
                   struct.pack('<I', inp.get('caster', MID_V)))

    # FrameAdvance pocket (waiver 1): receiver VT_ANIM recorded
    m.add_stub({'name': 'FrameAdvance(m_animation)', 'kind': 'code',
                'addr': P_FRAME, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': 'plain', 'ret': 0, 'arg_masks': [None]})

    # real vtable slot targets (waiver 1): slot 0 deleting dtor
    # (delete this pushes 1), slot 0x48 RemoveFromArea
    m.add_stub({'name': 'delete this', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0,
                'arg_masks': [None, None]})
    m.add_stub({'name': 'RemoveFromArea', 'kind': 'code',
                'addr': addrs['rfa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0,
                'arg_masks': [None]})

    # object-array walk (waivers 3/5)
    dele = {'name': 'CGameObjectArray::Delete', 'kind': 'code',
            'addr': addrs['del_' + side], 'conv': 'thiscall',
            'nargs': 4, 'pop': 16, 'action': 'plain', 'ret': 0,
            'arg_masks': [None, None, 0xFF, None, None]}
    dele['rets'] = [inp.get('delret', 0)]
    m.add_stub(dele)
    return m


SETS = {
    # time-stop active, other caster -> straight exit (no dec, no
    # FrameAdvance)
    'timestop-blocked': dict(caster=99),
    # ts == 0 -> no block even for a foreign caster -> dec 3 -> 2
    'timestop-off': dict(ts=0, caster=99),
    # canonical survivor: lifetime 3 -> 2, FrameAdvance, no teardown
    'lifetime-dec-survivor': dict(),
    # lifetime expires but Delete fails -> RemoveFromArea + Delete, no
    # delete-this
    'lifetime-expire-delete-fail': dict(life=1, delret=1),
    # full teardown: 1 -> 0, RemoveFromArea, Delete SUCCESS, delete-this
    'lifetime-expire-delete-success': dict(life=1, delret=0),
    # wrap pins the SIGNED jg: 0 -> 0xffff; an unsigned compare would
    # early-return here, the signed one runs the teardown
    'lifetime-wrap-signed': dict(life=0, delret=1),
}
