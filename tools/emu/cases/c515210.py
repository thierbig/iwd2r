"""0x515210 CMessageProjectileImmumityUpdate::Run(), emulated against our
port of the same method (src/CMessage.cpp CMessageProjectileImmumityUpdate::Run).

Shape (exe 0x515210..0x5152A0, scratch listing exe-515210.txt; ours at
?Run@CMessageProjectileImmumityUpdate@@UAEXXZ, scratch ours-515210.txt):
do { GetDeny(m_targetId, THREAD_ASYNCH, &object, INFINITE) } while
SHARED/DENIED (the whole chitin chain is re-derived on every retry pass,
retry target before the chain reads on both sides); on any code other
than SUCCESS exit WITHOUT ReleaseDeny; on SUCCESS vtable-dispatch
GetObjectType (slot 1) and compare against CGameObject::TYPE_SPRITE
(0x31); if equal, assign m_projectileImmunities into the sprite's
immunities member (CImmunitiesProjectile::operator=); then re-derive the
chain and ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE).  Void return,
no SEH, no cookie on either side.

Waivers, all listing-verified (exe-515210.txt / ours-515210.txt):
1.  Accessor chain: the exe inlines [g_pBaldurChitin]+0x1C54 -> game ->
    receiver game+0x372C and re-derives it before every GetDeny /
    ReleaseDeny; ours makes real out-of-line calls (GetObjectGame via
    ILT 0x40CA18, CInfGame::GetObjectArray via ILT 0x409336 -> 0x63DD20
    `lea eax,[ecx+m_cObjectArray]; ret`).  No stub events on either
    side; the chitin->game pointer is planted with game_pad = 0x372C
    minus the live m_cObjectArray offset so ours' chain lands on the
    exe's inlined receiver address, which the GetDeny stub compares for
    real (the c405a10 / c431140 / c555200 game_pad trick).  The token
    game blob is only ever address-computed, so 0x10 bytes suffice.
2.  Stats landing (per-side shifted delivery): the exe keeps the
    immunities member INLINE in the sprite and calls its operator=
    equivalent with receiver `lea ecx,[obj+0xAA8]` (0x51527E); ours
    keeps a CDerivedStats POINTER and calls the real accessors --
    GetDerivedStats (ILT 0x41E9BB -> 0x5C7050 `lea eax,[ecx+0x978];
    ret`, i.e. &m_derivedStats, live PDB offset) then
    `lea ecx,[eax+m_cImmunitiesProjectile]` (live offset, 0x188) -- so
    ours' receiver computes obj+0x978+0x188 = obj+0xB00 against the
    exe's frozen obj+0xAA8.  build() delivers ours
    obj + (0xAA8 - m_derivedStats - m_cImmunitiesProjectile) through
    the GetDeny stub so BOTH operator= `this` compares land on the
    same address obj+0xAA8 and compare for real; the delivered pointer
    values themselves live in the masked &ppObj caller-stack slots and
    are never compared (c555200 shifted-delivery doctrine, generalized
    to a two-level accessor chain).  Because ours' delivered pointer is
    BELOW obj (obj - 0x58), the sprite is allocated after a fixed 0x100
    pad blob that sits at the bottom of the block area: the pad is what
    keeps ours' shifted pointer inside mapped memory (a first-blob obj
    would put obj-0x58 below the block start).  ctx['our_end'] comes
    from ours' build PDB and is identical on both sides, so blob
    addresses are otherwise side-independent; the pad is untouched by
    anything else.
3.  operator= stubbed at the boundary on BOTH sides (exe 0x4E7650,
    ours ??4CImmunitiesProjectile@@QAEAAV0@ABV0@@Z; thiscall nargs 1
    pop 4).  Run's observable behavior is which object receives the
    assign (`this`, compared via waiver 2) and which source (arg
    &msg->m_projectileImmunities = msg+0xC -- layout-identical on both
    sides: exe ctor + opEq read the head at msg+0x10, ours' live PDB
    layout has m_projectileImmunities at 0xC with m_pNodeHead at +4 --
    so the arg compares naturally, no message shift needed).  The
    internal source-list walk is verified equivalent by full-body
    listing instead of driven: both sides read the source head at
    [arg+4], walk MFC-style nodes (next at +0, id at +8), tail-insert
    per id and return this / ret 4; ours additionally maintains
    m_nCount (inc [this+0xC] at 0x61FAD0) and allocates nodes with
    operator-new 0x408733 where the exe's AddTail path allocates via
    0x7FB2C1 -- container internals inside the stubbed member
    (c5760b0 / c55b1b0 doctrine); driving it would need per-side
    allocator stubs with differing surface writes, and operator= is
    its own ported function (src/CImmunities.cpp) with its own
    coverage.
4.  vtable dispatch: both sides call GetObjectType (slot 1) through a
    planted vtable (c431140 doctrine); each side gets its own blob
    whose slot 1 points at that side's stub address (exe: dead-code
    pocket 0x431231 inside 0x431140, never executed by this row; ours:
    the real ?GetObjectType@CGameObject@@UAEEXZ).  The vptr is planted
    AT the delivered pointer (exe obj+0, ours obj'+0), so the stub's
    `this` differs per side (waiver 2 shift) and is masked 0; the
    scripted return byte is the compared observable.
5.  Type seam: the exe compares the immediate 0x31 at 0x515272; ours
    compares the image-initialized static
    ?TYPE_SPRITE@CGameObject@@2EB (0xC56483, byte 0x31 in ours' image,
    pefile-verified) -- the same constant both sides, nothing planted.
    The miss set drives type 0x34.
6.  GetDeny / ReleaseDeny seam: raw VC6 thiscall orders
    [this, id, ta, &ppObj, -1] -> nargs 4, pop 16 and
    [this, id, ta, -1] -> nargs 3, pop 12; ta masked 0xFF both sides
    (the exe xor/mov dl re-derive vs ours movzx produce the same
    byte); &ppObj masked 0 with the object delivered via 'writes'.
    Retry loops are bounded by scripted 'rets' exhausting to the
    default SUCCESS, reset per set.
7.  Status-byte seam: exe 0x85186C/0x851870/0x851871/0x851873, ours'
    equivalents map-resolved; planted 0/4/5/0 per side every build.
8.  Message payload: m_targetId at msg+4 on both sides (exe reads
    [esi+4]; ours' live PDB layout agrees) -- the id is a compared
    GetDeny/ReleaseDeny argument, planted once.

Undriven: the source-list contents (head-NULL, multi-id walks) live
inside the stubbed operator= and are boundary-invisible; waiver 3
records the listing-level equivalence instead.  Everything reachable
in Run itself is driven: straight SUCCESS + assign + release, the
type miss (no assign, release kept), SHARED/DENIED retries, the
fail-code exit that skips GetObjectType AND ReleaseDeny, and
retry-then-fail.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch exe-515210.txt)
EXE_MSG_ID = 0x4        # CMessage::m_targetId
EXE_RECV = 0xAA8        # exe's inline immunities receiver sprite+0xAA8
EXE_CHITIN_GAME = 0x1C54
EXE_ARRAY_OFF = 0x372C

CASE = {
    'name': 'CMessageProjectileImmumityUpdate::Run',
    'short': 'Run updates the target sprite projectile immunities '
             '(GetDeny/GetObjectType/operator=/ReleaseDeny)',
    'exe': 0x515210,
    'ours': ('map', '?Run@CMessageProjectileImmumityUpdate@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageProjectileImmumityUpdate',
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        # vtable slot 1: the exe's slots point into the dead-code pocket
        # inside 0x431140 (never executed by this row), ours' at the real
        # function (waiver 4)
        'got_orig': 0x431231,
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        # the assign seam, stubbed at the boundary on both sides (waiver 3)
        'oeq_orig': 0x4E7650,
        'oeq_ours': ('map', '??4CImmunitiesProjectile@@QAEAAV0@ABV0@@Z'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': 0x851870,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': 0x851871,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # the sprite needs mapped space BELOW it: ours' shifted pointer is
    # obj-0x58 (waiver 2), so a fixed pad blob is allocated first and
    # obj follows it -- same addresses both sides (ctx['our_end'] comes
    # from ours' build PDB and is side-independent)
    pad = blk_alloc(0x100)      # parks ours' shifted pointer, never touched
    obj = blk_alloc(0x100)      # the delivered sprite, same address both sides
    # deterministic blobs after the address-critical pair
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)      # the CMessageProjectileImmumityUpdate
    # game is only ever ADDRESS-computed (exe lea game+0x372C, ours'
    # GetObjectArray 0x63DD20 is `lea eax,[ecx+m_cObjectArray]; ret`)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)  # spans chitin+0x1C54 (real deref in ours)
    vt = blk_alloc(0x10)        # per-side vtable blob, slot 1 only
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        id_rel = layout.our_offsets(
            pdb, 'CMessageProjectileImmumityUpdate')['m_targetId'][0]
        stats_rel = layout.our_offsets(pdb, 'CGameSprite')['m_derivedStats'][0]
        imm_rel = \
            layout.our_offsets(pdb, 'CDerivedStats')['m_cImmunitiesProjectile'][0]
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        id_rel = EXE_MSG_ID
        stats_rel = imm_rel = 0  # exe inlines the receiver at obj+EXE_RECV
        ch_game = EXE_CHITIN_GAME
        game_pad = 0

    # message payload: target id at msg+4, layout-identical both sides
    m.uc.mem_write(this + id_rel, pack('<I', inp['id']))

    # chitin -> game chain; ours' CInfGame pointer carries the pad so its
    # real GetObjectArray lands on the exe's inlined game+0x372C receiver
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, pack('<I', game + game_pad))

    # status byte constants the deny loops reload every pass
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    # per-side shifted delivery (waiver 2): exe's operator= receiver is
    # obj+0xAA8 inline; ours' real chain computes obj'+m_derivedStats+
    # m_cImmunitiesProjectile -- shift ours' pointer so both land on
    # obj+0xAA8 and the stub compares `this` for real.  Side names are
    # 'orig'/'ours' (the extra-key convention), never 'exe'.
    ptr = obj if side != 'ours' else obj + (EXE_RECV - stats_rel - imm_rel)

    # vtable: slot 1 GetObjectType, planted AT the delivered pointer
    # (exe obj+0, ours obj'+0); per-side blob -> per-side stub address
    m.uc.mem_write(vt + 0x04, pack('<I', addrs['got_' + side]))
    m.uc.mem_write(ptr, pack('<I', vt))

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # ta byte: masked 0xFF both sides; &ppObj: caller-stack slot
          # differs, object delivered via writes (slot 2 = stack index 2)
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [ptr])], 'ret': 0}}
    if inp['gd'] != 'ok':
        gd['rets'] = list(inp['gd'])
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['got_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                # `this` = the delivered pointer, shifted per side
                # (waiver 2); the return byte is the compared observable
                'arg_masks': [0],
                'default': {'ret': inp['typ']}})

    m.add_stub({'name': 'CImmunitiesProjectile::operator=', 'kind': 'code',
                'addr': addrs['oeq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # this = obj+0xAA8 both sides after the shift (compared
                # for real); arg = &msg->m_projectileImmunities,
                # layout-identical (compared for real)
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    return m


W = dict(id=0x2001, gd='ok', typ=0x31)

SETS = {
    # straight SUCCESS + sprite: GetDeny, GetObjectType, operator=, ReleaseDeny
    'ok': dict(W),
    # non-sprite type: no operator=, ReleaseDeny still runs
    'not-sprite': dict(W, typ=0x34),
    # SHARED -> DENIED -> SUCCESS retry loop, then the full assign path
    'retry': dict(W, gd=[4, 5, 0]),
    # fail code 2: exit without GetObjectType, operator= OR ReleaseDeny
    'deny-fail': dict(W, gd=[2]),
    # retries then the fail code: no ReleaseDeny
    'retry-fail': dict(W, gd=[5, 5, 2]),
    # one SHARED pass then SUCCESS
    'shared-once': dict(W, gd=[4, 0]),
}
