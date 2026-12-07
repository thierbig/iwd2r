"""0x516F10 CMessageSpellLevelImmumityUpdate::Run(), emulated against our
port of the same method (src/CMessage.cpp
CMessageSpellLevelImmumityUpdate::Run).

Shape (exe 0x516F10..0x516FB0, scratch listing exe-516f10.txt; ours at
?Run@CMessageSpellLevelImmumityUpdate@@UAEXXZ = 0x69AA20): do
GetDeny(m_targetId, THREAD_ASYNCH, &object, INFINITE) while SHARED/DENIED
(the whole chitin chain is re-derived on every retry pass, retry target
before the chain reads on both sides); on any code other than SUCCESS
exit WITHOUT ReleaseDeny; on SUCCESS vtable-dispatch GetObjectType
(slot 1) and compare against CGameObject::TYPE_SPRITE (0x31); if equal,
assign m_spellLevelImmunities into the sprite's spell-level immunities
member (CImmunitiesSpellLevel::operator=); then re-derive the chain and
ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE).  Structurally identical
to the projectile sibling 0x515210 (c515210) -- only the receiver offset
and the operator= callee differ.  Void return, no SEH, no cookie on
either side.

Waivers, all listing-verified (exe-516f10.txt / ours listing 0x69AA20):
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
    with receiver `lea ecx,[obj+0xAFC]` (0x516F7E); ours keeps a
    CDerivedStats member and calls the real accessors -- GetDerivedStats
    (ILT 0x41E9BB -> 0x5C7050 `lea eax,[ecx+0x978]; ret`, i.e.
    &m_derivedStats, live PDB offset) then
    `lea ecx,[eax+m_cImmunitiesSpellLevel]` (live offset, 0x1DC) -- so
    ours' receiver computes obj+0x978+0x1DC = obj+0xB54 against the
    exe's frozen obj+0xAFC.  build() delivers ours
    obj + (0xAFC - m_derivedStats - m_cImmunitiesSpellLevel) through
    the GetDeny stub so BOTH operator= receivers land on the same
    address obj+0xAFC and the copy compares for real; the delivered
    pointer values themselves live in the masked &ppObj caller-stack
    slots and are never compared (c555200 / c515210 shifted-delivery
    doctrine; side names are 'orig'/'ours', never 'exe').  Because
    ours' delivered pointer is BELOW obj (obj - 0x58), the sprite is
    allocated after a fixed 0x100 pad blob at the bottom of the block
    area -- the pad keeps ours' shifted pointer inside mapped memory.
    ctx['our_end'] comes from ours' build PDB and is identical on both
    sides, so blob addresses are otherwise side-independent.
3.  operator= is DRIVEN FOR REAL on both sides (no stub): exe 0x4E7030
    is a self-check + `rep movsd` of 0xA dwords, ours
    ??4CImmunitiesSpellLevel@@QAEAAV0@ABV0@@Z (0x61FB00, via ILT
    0x407C2F) is an unrolled 10-dword copy -- same 40 bytes from the
    same source address &msg->m_spellLevelImmunities (msg+0xC, live
    PDB offset; layout-identical on both sides) to the same landing
    obj+0xAFC.  A 10-dword payload is planted at the source so the
    copy's 'other'-region write tuples (address + value, dword order)
    compare the landing address AND the copied data for real.  The
    exe's self-assign check is never triggered (this != src always).
4.  vtable dispatch: both sides call GetObjectType (slot 1) through a
    planted vtable (c431140 doctrine); each side gets its own blob
    whose slot 1 points at that side's stub address (exe: dead-code
    pocket 0x431231 inside 0x431140, never executed by this row; ours:
    the real ?GetObjectType@CGameObject@@UAEEXZ).  The vptr is planted
    AT the delivered pointer (exe obj+0, ours obj'+0), so the stub's
    `this` differs per side (waiver 2 shift) and is masked 0; the
    scripted return byte is the compared observable.
5.  Type seam: the exe compares the immediate 0x31 at 0x516F72; ours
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
    GetDeny/ReleaseDeny argument, planted once.  this_size: the exe's
    sizeof is not observable from Run alone (no ctor/alloc in it);
    every access stays <= msg+0x34 (id @4, immunities @0xC span 0x28,
    ours' live end 0x34), so the blob is sized max(0x38, our_end).

Undriven: nothing reachable is left out -- straight SUCCESS + assign +
release, the type miss (no assign, release kept), SHARED/DENIED
retries, the fail-code exit that skips GetObjectType, operator= AND
ReleaseDeny, and retry-then-fail are all driven.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch exe-516f10.txt)
EXE_MSG_ID = 0x4        # CMessage::m_targetId
EXE_RECV = 0xAFC        # exe's inline spell-level immunities receiver
EXE_MSG_ARG = 0xC       # &msg->m_spellLevelImmunities (exe inline)
EXE_CHITIN_GAME = 0x1C54
EXE_ARRAY_OFF = 0x372C

CASE = {
    'name': 'CMessageSpellLevelImmumityUpdate::Run',
    'short': 'Run updates the target sprite spell-level immunities '
             '(GetDeny/GetObjectType/operator=/ReleaseDeny)',
    'exe': 0x516F10,
    'ours': ('map', '?Run@CMessageSpellLevelImmumityUpdate@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageSpellLevelImmumityUpdate',
    'this_size': 0x38,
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
    # from ours' build PDB and is side-independent).  The sprite blob
    # spans its +0xAFC receiver so the operator= copy stays inside it.
    pad = blk_alloc(0x100)      # parks ours' shifted pointer, never touched
    obj = blk_alloc(0xB40)      # the delivered sprite, same address both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)      # the CMessageSpellLevelImmumityUpdate
    # game is only ever ADDRESS-computed (exe lea game+0x372C, ours'
    # GetObjectArray 0x63DD20 is `lea eax,[ecx+m_cObjectArray]; ret`)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)  # spans chitin+0x1C54 (real deref in ours)
    vt = blk_alloc(0x10)        # per-side vtable blob, slot 1 only
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        msg_offs = layout.our_offsets(pdb, 'CMessageSpellLevelImmumityUpdate')
        id_rel = msg_offs['m_targetId'][0]
        arg_rel = msg_offs['m_spellLevelImmunities'][0]
        stats_rel = layout.our_offsets(pdb, 'CGameSprite')['m_derivedStats'][0]
        imm_rel = \
            layout.our_offsets(pdb, 'CDerivedStats')['m_cImmunitiesSpellLevel'][0]
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        id_rel = EXE_MSG_ID
        arg_rel = EXE_MSG_ARG
        stats_rel = imm_rel = 0  # exe inlines the receiver at obj+EXE_RECV
        ch_game = EXE_CHITIN_GAME
        game_pad = 0

    # message payload: target id at msg+4 (compared GetDeny argument)
    m.uc.mem_write(this + id_rel, pack('<I', inp['id']))
    # operator= source payload: 10 distinct dwords the copy must carry
    # to the landing (waiver 3)
    m.uc.mem_write(this + arg_rel,
                   pack('<10I', *[0x5100 + i for i in range(10)]))

    # chitin -> game chain; ours' CInfGame pointer carries the pad so its
    # real GetObjectArray lands on the exe's inlined game+0x372C receiver
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, pack('<I', game + game_pad))

    # status byte constants the deny loops reload every pass
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    # per-side shifted delivery (waiver 2): exe's operator= receiver is
    # obj+0xAFC inline; ours' real chain computes obj'+m_derivedStats+
    # m_cImmunitiesSpellLevel -- shift ours' pointer so both land on
    # obj+0xAFC and the copy compares for real.  Side names are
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
