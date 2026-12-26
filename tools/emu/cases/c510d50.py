"""0x510D50 CMessageUpdateReaction::Run(void).

Deny wheel: GetDeny(m_targetId, THREAD_ASYNCH, &ppObj, -1) on the
shared CGameObjectArray (game+0x372C both sides), retrying on
SHARED/DENIED, bailing without any release on anything else.  On
SUCCESS the target's virtual GetObjectType picks the arm:

- sprite (0x31): *(BYTE*)(pSprite + m_reactionRoll) = (BYTE)m_nReaction
  (exe store at pSprite+0x650, 0x510D35-ish; ours +0x590, live PDB) --
  the byte truncation of the LONG member is the semantic pin;
- anything else: no store.

ReleaseDeny(m_targetId, THREAD_ASYNCH, -1) closes every SUCCESS arm
(regardless of the type pick); non-SUCCESS wheels never release.

No UtilAssert callee (decompile callees: GetDeny/ReleaseDeny only), no
allocation, no AddMessage -- the plain shape of the c5109E0 Run family.
The target's vtable points at a planted STUB_PAGE GetObjectType pocket
(vtbl slot +4), identical address both sides; the type byte compared is
the exe immediate 0x31, asserted against ours' TYPE_SPRITE global.

Not driven: GetDeny returning SUCCESS with a NULL object -- both sides
deref the object vtable before any guard could help (exe `mov eax,[esi]`
style vcall at the type pick), so the NULL arm crashes before any
observable difference.

rc/type bytes read live per image (map symbols on ours, asserted
literals on the exe).
"""

import struct
from pathlib import Path

# exe-side frozen literals (decompile 0x510D50 + callees)
EXE_CHITINB = 0x8CF6DC     # CBaldurChitin* g_pBaldurChitin (exe .data)
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin::m_pObjectGame (exe)
EXE_ARRAY_OFF = 0x372C     # CInfGame::m_cObjectArray (exe)
EXE_MSG_TARGET = 0x4       # CMessage::m_targetId (exe)
EXE_MSG_REACTION = 0xC     # CMessageUpdateReaction::m_nReaction (exe)
EXE_SPRITE_ROLL = 0x650    # CGameSprite::m_reactionRoll (exe)

# STUB_PAGE pocket, identical address both sides (planted vtable)
OFF_GT = 0x110             # CGameObject::GetObjectType slot (+4)

CASE = {
    'name': 'CMessageUpdateReaction::Run',
    'short': 'CMessageUpdateReaction::Run',
    'exe': 0x510D50,
    'ours': ('map', '?Run@CMessageUpdateReaction@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageUpdateReaction',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_nReaction'),
    'field_mapped': False,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@'
                    'I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'chitinb_orig': EXE_CHITINB,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'rc_suc_orig': 0x85186C,
        'rc_suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'rc_sha_orig': 0x851870,
        'rc_sha_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'rc_den_orig': 0x851871,
        'rc_den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'rc_asy_orig': 0x851873,
        'rc_asy_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'typ_sprite_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    tgt = blk_alloc(0x700)   # covers exe roll 0x650 and ours 0x590
    vt = blk_alloc(0x10)
    game = blk_alloc(0x10)
    chb = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # ours-side live offsets; the orig branch uses frozen literals only
    # (pe.path on the orig side is the vanilla exe, which has no PDB)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        msgo = layout.our_offsets(pdb, 'CMessageUpdateReaction')
        msg_tid = msgo['m_targetId'][0]
        msg_rxn = msgo['m_nReaction'][0]
        t_roll = layout.our_offsets(
            pdb, 'CGameSprite')['m_reactionRoll'][0]
        ch_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        assert m.uc.mem_read(addrs['typ_sprite_ours'], 1)[0] == 0x31
    else:
        msg_tid = EXE_MSG_TARGET
        msg_rxn = EXE_MSG_REACTION
        t_roll = EXE_SPRITE_ROLL
        ch_game = EXE_CHITIN_GAME
        game_pad = 0
        assert (EXE_MSG_TARGET, EXE_MSG_REACTION, EXE_SPRITE_ROLL) == \
            (0x4, 0xC, 0x650)
        assert (EXE_CHITIN_GAME, EXE_ARRAY_OFF) == (0x1C54, 0x372C)

    # message state: the two members Run reads
    m.uc.mem_write(this + msg_tid, pack('<I', inp['tid']))
    m.uc.mem_write(this + msg_rxn, pack('<i', inp['reaction']))

    # target object: preseed the roll byte so the sprite-arm store shows;
    # vtable -> the planted GetObjectType pocket, identical both sides
    m.uc.mem_write(tgt + t_roll, pack('<B', 0xA5))
    m.uc.mem_write(vt + 4, pack('<I', STUB_PAGE + OFF_GT))
    m.uc.mem_write(tgt, pack('<I', vt))

    # chitin -> game chain; ours' real GetObjectGame reads the same
    # 0x1C54 slot the exe inlines, and ours' real GetObjectArray returns
    # +0x36DC, so the planted pointer is re-based by game_pad to make
    # both sides end at the same receiver game+0x372C (c5109E0 pattern)
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chb))
    if side == 'ours':
        m.uc.mem_write(chb + ch_game, pack('<I', game + game_pad))
    else:
        m.uc.mem_write(chb + EXE_CHITIN_GAME, pack('<I', game))

    # rc bytes live out of each image; the exe compares the immediate
    # 0x31 for TYPE_SPRITE, asserted against ours' global above
    rc = {k: m.uc.mem_read(addrs['rc_' + sfx + '_' + side], 1)[0]
          for k, sfx in (('SUCCESS', 'suc'), ('SHARED', 'sha'),
                         ('DENIED', 'den'), ('THREAD_ASYNCH', 'asy'))}
    if side == 'orig':
        assert rc['SUCCESS'] == 0 and rc['SHARED'] == 4 \
            and rc['DENIED'] == 5 and rc['THREAD_ASYNCH'] == 0
    rets = [rc.get(r, r) if isinstance(r, str) else r for r in inp['dq']]
    rets_writes = [[(2, [tgt])] if r == rc['SUCCESS'] else []
                   for r in rets]

    # GetDeny: scripted status wheel; the target lands in the &ppObj
    # slot (stack index 2) on SUCCESS only.  Flag arg masked: ours'
    # `mov cl,[THREAD_ASYNCH]` leaves the upper ecx bytes garbage; the
    # exe's `xor edx,edx; mov dl,[...]` happens to be clean.  &ppObj
    # masked: a caller stack slot whose address differs per frame.
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'rets': rets, 'rets_writes': rets_writes})
    # flag arg masked for symmetry with GetDeny (both movzx-clean here)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny',
                'kind': 'code', 'addr': addrs['rd_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    # target dispatch through the planted table; receiver raw (tgt)
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + OFF_GT, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'rets': [inp['typ'], inp['typ']]})
    return m


W = dict(tid=0x4001, reaction=0x7F, dq=('SUCCESS',), typ=0x31)

SETS = {
    # full sprite path: roll byte = (BYTE)m_nReaction, ReleaseDeny closes
    'sprite-hit': dict(W),
    # deny wheel spins twice (SHARED then DENIED) into the sprite path
    'sprite-retry2': dict(W, dq=('SHARED', 'DENIED', 'SUCCESS')),
    # non-sprite target (door byte): SUCCESS, no store, still ReleaseDeny
    'sprite-wrongtype': dict(W, typ=0x21),
    # deny returns neither retry code nor SUCCESS: bail with no release,
    # roll preseed survives
    'deny-fail': dict(W, dq=(0x42,)),
    # (BYTE) truncation pin: 0x1FF -> 0xFF stored
    'reaction-byte-trunc': dict(W, reaction=0x1FF),
    # negative reaction truncates to 0xFE
    'reaction-negative': dict(W, reaction=-2),
}
