"""0x57E710 CProjectileSpellHit::Fire(pArea, source, target, targetPos, height, nType).

Lives-everywhere spell-hit projectile registration.  Exe (listing
/tmp/task-89-t3b2/x57e710.txt): two assert gates on the looping flags --
0x57e729 fires UtilAssert(0x6b2, file, "!(itsLoopingSequenceFlag &&
itsPickRandomSequenceFlag)", 0) when +0x2af && +0x2b8, 0x57e756 fires
line 0x6b3 "...itsDestroyOnEndOfSequenceFlag" when +0x2af && +0x2b9 --
then DeliverEffects through vtable slot 0x78 (0x57e773), sequence pick
(count = GetNumberSequences(0) & 0xff; when +0x2b8==1 and count > 1 the
count==0 push at 0x57e79c is dead code behind `jle` and the live arm is
rand()%count, else 0; SequenceSet), position: m_pos.x = targetPos.x,
y = targetPos.y - 0x64 when +0x2ae==1 else +1, m_pArea +0xea = pArea,
then the g_pBaldurChitin 0x8CF6DC -> +0x1c54 game -> game+0x372c array
inline chain into CGameObjectArray::Add(&m_id +0x5c, this, -1)
(0x59a0f0).  Add's byte rc is compared against the SUCCESS byte
[0x85186c] (0x57e801, reads 0x0): equal -> AddToArea(pArea, &m_pos, 0,
LIST_FRONT [0x84c50c] = 0) 0x4c7be0 + PlaySound(m_fireSoundRef +0x152/
+0x156 by value, m_loopFireSound +0x15a, 0) 0x52a4e0; different ->
deleting dtor vtable slot 0 with arg 1 (0x57e81c) and return; both
paths pop 3 + ret 0x1c.  Ours (src/CProjectileSpellHit.cpp, listing
/tmp/task-89-t3b2/o57e710.txt, Fire at 0x6e6af0) is the same shape at
the drifted layout (+0xe: looping +0x2bd, random +0x2c8, destroy
+0x2c9, draw-behind +0x2bc, m_pos +8, m_pArea +0xfc, m_id +0x64,
m_animation +0x1a8, fire sound +0x164/+0x168/+0x16c): the assert arms
fall through each other into int3 (our UtilAssert is __declspec
(noreturn)) so they are driven as noreturn sets on BOTH sides; the
rand remainder keeps the BYTE movzx eax,dx where the exe pushes edx --
for positive rand() the upper bits are zero either way (the negative
remainder shape is unreachable: iwd2r_rand never returns negative);
ours reaches the object array through REAL accessor calls
(CBaldurChitin::GetObjectGame / CInfGame::GetObjectArray, inlined in
the exe) -- stubbed 'inline_ok' on ours only, the exact inline_ok use.

Stub waivers (arg_masks / placement), none hiding a semantic diff:
- UtilAssert line/file/expr masked to 0: ours' port places the asserts
  in a different source file at different lines with renamed flag text
  (source-placement diagnostics); which assert fires is carried by the
  trigger flags in SETS (assert-random vs assert-destroy), arg4 (0)
  compared, and the noreturn termination compare covers both sides.
- GetNumberSequences/SequenceSet unmasked: the seeded m_animation
  VALUE is the same fixture address on both sides (blk order is
  deterministic), so the CVidCell this pointer compares equal; the
  count/sequence args are the compared value path.
- Add `this` (the array) masked: exe computes game+0x372c inline,
  ours gets a fixture back from the stubbed accessor.  Add &m_id
  masked: member drift +0x5c / +0x64 -- the stub writes THROUGH the
  pointer so final state still proves the right slot (field_map
  attests ours' m_id offset from the PDB independently).
- AddToArea &m_pos masked (drift +6 / +8, same lea of the same member
  on both sides); the LIST_FRONT byte compares clean (both movzx).
- deleting dtor: the exe vtable slot points at 0x57E85C (the next
  function start -- a hookable mapped address; the stub never executes
  the bytes there), ours at the real ??_ECProjectileSpellHit@@UAEPAXI@Z;
  the stub is a NORMAL stub (arg 1 compared, both sides continue to
  pops + ret 0x1c), so the delete-this failure path is fully compared.
- DeliverEffects via fake vtable slot 0x1e: exe 0x57A670 (its own row),
  ours the mapped 0x6e0bf0, name-matched, arg = this only.
"""

import struct
from pathlib import Path

EXE_OFF = {'m_pArea': 0xEA, 'gchitin': 0x8CF6DC, 'game_in_chitin': 0x1C54}
OURS_OFF = {'m_pArea': 0xFC}

CASE = {
    'name': 'CProjectileSpellHit::Fire',
    'short': 'ProjSpellHit::fire',
    'exe': 0x57E710,
    'ours': 'CProjectileSpellHit::Fire',
    'convention': 'thiscall',
    'this_class': 'CProjectileSpellHit',
    'this_size': 0x2D0,
    'members': ('m_pos', 'm_id', 'm_animation', 'm_fireSoundRef',
                'm_loopFireSound', 'm_bDrawBehind', 'm_bLoopingSequence',
                'm_bPickRandomSequence', 'm_bDestroyOnEndOfSequence'),
    'field_mapped': True,
    'extra': {'ua_orig': 0x780C00,
              'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              'gns_orig': 0x7ADF40,
              'gns_ours': ('map', '?GetNumberSequences@CVidCell@@QAEFE@Z'),
              'ss_orig': 0x7AE290,
              'ss_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
              'rand_orig': 0x7E8160,
              'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
              'add_orig': 0x59A0F0,
              'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
              'ata_orig': 0x4C7BE0,
              'ata_ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
              'ps_orig': 0x52A4E0,
              'ps_ours': ('map', '?PlaySoundA@CProjectile@@QAEXVCResRef@@HH@Z'),
              'de_orig': 0x57A670,
              'de_ours': ('map', '?DeliverEffects@CProjectile850DDC@@UAEXXZ'),
              'dtor_orig': 0x57E85C,
              'dtor_ours': ('map', '??_ECProjectileSpellHit@@UAEPAXI@Z'),
              'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ')},
    'returns': 'void',
}


def _base(v):
    return v[0] if isinstance(v, tuple) else v


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    if side == 'orig':
        off = dict(EXE_OFF)
    else:
        # ours: g_pBaldurChitin from the build map, the CInfGame member
        # offset from the live PDB -- both relink-sensitive, never literals
        import layout
        off = dict(OURS_OFF, gchitin=addrs['gchitin_ours'],
                   game_in_chitin=layout.our_offsets(
                       Path(pe.path).with_suffix('.pdb'),
                       'CBaldurChitin')['m_pObjectGame'][0])
    # identical alloc order on both sides -> identical blk addresses
    aarea = blk_alloc(4)
    asrc = blk_alloc(4)
    atgt = blk_alloc(4)
    ax = blk_alloc(4)
    ay = blk_alloc(4)
    aheight = blk_alloc(4)
    antype = blk_alloc(4)
    this = blk_alloc(0x2D0)
    area = blk_alloc(0x10)      # CGameArea* VALUE passed and stored
    vidcell = blk_alloc(0x10)   # CVidCell* value (stubs never deref it)
    vt = blk_alloc(4 * 32)      # fake vtable: slot 0 dtor, slot 0x78 Deliver
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2D0,
                [('pArea', aarea, 4, 'val'), ('source', asrc, 4, 'val'),
                 ('target', atgt, 4, 'val'), ('tpx', ax, 4, 'val'),
                 ('tpy', ay, 4, 'val'), ('nHeight', aheight, 4, 'val'),
                 ('nType', antype, 4, 'val')])
    m.set_arg('pArea', 0, struct.pack('<I', area))
    m.set_arg('source', 0, struct.pack('<I', 0x11111111))
    m.set_arg('target', 0, struct.pack('<I', 0x22222222))
    m.set_arg('tpx', 0, struct.pack('<i', inp.get('x', 100)))
    m.set_arg('tpy', 0, struct.pack('<i', inp.get('y', 200)))
    m.set_arg('nHeight', 0, struct.pack('<I', 0x33333333))
    m.set_arg('nType', 0, struct.pack('<I', 0x44444444))

    def O(name):
        return _base(ctx['off'][side][name])

    def seed(name, fmt, *vals):
        m.set_this(O(name), struct.pack(fmt, *vals))

    # members seeded with the SAME values at the drifted offsets; the
    # m_pArea/m_id starts are sentinels (both are written by Fire/Add)
    seed('m_pos', '<ii', inp.get('px', 0), inp.get('py', 0))
    m.set_this(off['m_pArea'], struct.pack('<I', 0xDEADBEEF))
    seed('m_animation', '<I', vidcell)
    seed('m_fireSoundRef', '<II', 0x11223344, 0x55667788)
    seed('m_loopFireSound', '<I', 0x2A)
    m.set_this(O('m_bDrawBehind'), bytes([inp.get('behind', 0)]))
    m.set_this(O('m_bLoopingSequence'), bytes([inp.get('loop', 0)]))
    m.set_this(O('m_bPickRandomSequence'), bytes([inp.get('rand', 0)]))
    m.set_this(O('m_bDestroyOnEndOfSequence'), bytes([inp.get('destroy', 0)]))

    # fake vtable + g_pBaldurChitin -> chitin -> game chain
    m.uc.mem_write(vt, struct.pack('<I', addrs['dtor_' + side]))
    m.uc.mem_write(vt + 0x78, struct.pack('<I', addrs['de_' + side]))
    m.set_this(0, struct.pack('<I', vt))
    m.uc.mem_write(off['gchitin'], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off['game_in_chitin'], struct.pack('<I', game))

    # assert gates: noreturn on BOTH sides (ours' compiled arms fall
    # through into int3 with no epilogue); termination-only compare.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'noreturn': True,
                'arg_masks': [0, 0, 0, None]})
    m.add_stub({'name': 'CProjectile850DDC::DeliverEffects', 'kind': 'code',
                'addr': addrs['de_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::GetNumberSequences', 'kind': 'code',
                'addr': addrs['gns_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp.get('count', 3)}})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['ss_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    rrets = inp.get('rrets')
    m.add_stub({'name': 'iwd2r_rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'default': {'ret': rrets[-1] if rrets else 0},
                **({'rets': list(rrets)} if rrets else {})})
    m.add_stub({'name': 'CGameObjectArray::Add', 'kind': 'code',
                'addr': addrs['add_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                # see docstring: array fixture drift, &m_id member drift
                # (write-through + field_map prove the slot).
                'arg_masks': [0, 0, None, None],
                'writes': [(0, [0x76543210])],
                'default': {'ret': inp.get('addrc', 0)}})
    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': addrs['ata_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::PlaySound', 'kind': 'code',
                'addr': addrs['ps_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectileSpellHit::~CProjectileSpellHit',
                'kind': 'code', 'addr': addrs['dtor_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines the chitin->game->array chain; ours calls the real
        # accessors (inline_ok: recorded, excluded from the comparison)
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
    return m


SETS = {
    # assert arms (noreturn termination compare; looping gates both)
    'assert-random': dict(loop=1, rand=1),
    'assert-destroy': dict(loop=1, rand=0, destroy=1),
    # main flow: Add rc 0 -> AddToArea + PlaySound, draw-behind 0 (y+1)
    'main': dict(),
    # draw-behind 1 -> y-0x64 arm
    'draw-behind': dict(behind=1),
    # rand arm: random flag, count 3, rand 7 -> seq 7%3 = 1
    'rand-seq': dict(rand=1, count=3, rrets=[7]),
    # random flag but count 1 -> no rand, seq 0 (exe jle / ours jbe)
    'count1': dict(rand=1, count=1),
    # random flag but count 0 -> no rand, seq 0
    'count0': dict(rand=1, count=0),
    # Add rc 1 != SUCCESS 0 -> deleting dtor (arg 1), no AddToArea
    'add-fail': dict(addrc=1),
    # negative target position through both y arms
    'neg-pos': dict(x=-50, y=-1),
    'neg-pos-behind': dict(x=-50, y=-1, behind=1),
}
