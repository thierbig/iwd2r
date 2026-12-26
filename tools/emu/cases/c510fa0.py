"""0x510FA0 CMessageVerbalConstant::Run(void).

Deny wheel: GetDeny(m_targetId, THREAD_ASYNCH, &ppObj, -1) on the
shared CGameObjectArray (game+0x372C both sides), retrying on
SHARED/DENIED, bailing without any release on anything else.  On
SUCCESS the target's virtual GetObjectType picks the arm:

- sprite (0x31): pSprite->VerbalConstant(m_verbalConstant) -- a direct
  (non-virtual) thiscall with the FULL LONG member as the one stack
  arg (exe callee 0x702900, called at the hit arm; no truncation, no
  store into the target -- unlike UpdateReaction::Run which writes a
  byte of m_reactionRoll);
- anything else: no VerbalConstant call.

ReleaseDeny(m_targetId, THREAD_ASYNCH, -1) closes every SUCCESS arm
(regardless of the type pick); non-SUCCESS wheels never release.

Shape-clone of c510d50 (CMessageUpdateReaction::Run, 6/6 EQUAL there):
same planted STUB_PAGE GetObjectType pocket (vtbl slot +4, identical
address both sides), same game_pad rebase so ours' real getters end at
receiver game+0x372C, same rc bytes read live per image.  The delta is
the sprite arm: instead of the roll store it dispatches
CGameSprite::VerbalConstant (ours' real body is stubbed too -- a
one-arg thiscall whose recorded receiver/arg in --verbose IS the
proof the member was forwarded intact; the exe side stubs 0x702900
with the identical spec).

Not driven: GetDeny returning SUCCESS with a NULL object -- both sides
deref the object vtable before any guard could help, so the NULL arm
crashes before any observable difference.

rc/type bytes read live per image (map symbols on ours, asserted
literals on the exe).
"""

import struct
from pathlib import Path

# exe-side frozen literals (decompile 0x510FA0 + callees)
EXE_CHITINB = 0x8CF6DC     # CBaldurChitin* g_pBaldurChitin (exe .data)
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin::m_pObjectGame (exe)
EXE_ARRAY_OFF = 0x372C     # CInfGame::m_cObjectArray (exe)
EXE_MSG_TARGET = 0x4       # CMessage::m_targetId (exe)
EXE_MSG_VERBAL = 0xC       # CMessageVerbalConstant::m_verbalConstant (exe)
EXE_SPRITE_VERBAL = 0x702900  # CGameSprite::VerbalConstant (exe)

# STUB_PAGE pocket, identical address both sides (planted vtable)
OFF_GT = 0x110             # CGameObject::GetObjectType slot (+4)

CASE = {
    'name': 'CMessageVerbalConstant::Run',
    'short': 'VerbalConstant::Run',
    'exe': 0x510FA0,
    'ours': ('map', '?Run@CMessageVerbalConstant@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageVerbalConstant',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_verbalConstant'),
    'field_mapped': False,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@'
                    'I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'vc_orig': EXE_SPRITE_VERBAL,
        'vc_ours': ('map', '?VerbalConstant@CGameSprite@@QAEXH@Z'),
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
    tgt = blk_alloc(0x80)    # vtable pocket receiver only, no stores
    vt = blk_alloc(0x10)
    game = blk_alloc(0x10)
    chb = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # ours-side live offsets; the orig branch uses frozen literals only
    # (pe.path on the orig side is the vanilla exe, which has no PDB)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        msgo = layout.our_offsets(pdb, 'CMessageVerbalConstant')
        msg_tid = msgo['m_targetId'][0]
        msg_vrb = msgo['m_verbalConstant'][0]
        ch_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        assert m.uc.mem_read(addrs['typ_sprite_ours'], 1)[0] == 0x31
    else:
        msg_tid = EXE_MSG_TARGET
        msg_vrb = EXE_MSG_VERBAL
        ch_game = EXE_CHITIN_GAME
        game_pad = 0
        assert (EXE_MSG_TARGET, EXE_MSG_VERBAL) == (0x4, 0xC)
        assert (EXE_CHITIN_GAME, EXE_ARRAY_OFF) == (0x1C54, 0x372C)

    # message state: the two members Run reads
    m.uc.mem_write(this + msg_tid, pack('<I', inp['tid']))
    m.uc.mem_write(this + msg_vrb, pack('<i', inp['verbal']))

    # target object: vtable -> the planted GetObjectType pocket,
    # identical address both sides (c510D50 pattern)
    m.uc.mem_write(vt + 4, pack('<I', STUB_PAGE + OFF_GT))
    m.uc.mem_write(tgt, pack('<I', vt))

    # chitin -> game chain; ours' real GetObjectGame reads the same
    # 0x1C54 slot the exe inlines, and ours' real GetObjectArray returns
    # its own offset, so the planted pointer is re-based by game_pad to
    # make both sides end at the same receiver game+0x372C (c5109E0)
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
    # the sprite arm's callee: receiver raw (tgt), the one LONG arg is
    # what Run must forward from m_verbalConstant -- visible in the
    # --verbose calls record; void return, ignored
    m.add_stub({'name': 'CGameSprite::VerbalConstant', 'kind': 'code',
                'addr': addrs['vc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})

    # target dispatch through the planted table; receiver raw (tgt)
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + OFF_GT, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'rets': [inp['typ'], inp['typ']]})
    return m


W = dict(tid=0x4001, verbal=0x2A, dq=('SUCCESS',), typ=0x31)

SETS = {
    # full sprite path: VerbalConstant(m_verbalConstant), ReleaseDeny
    'sprite-hit': dict(W),
    # deny wheel spins twice (SHARED then DENIED) into the sprite path
    'sprite-retry2': dict(W, dq=('SHARED', 'DENIED', 'SUCCESS')),
    # non-sprite target (door byte): SUCCESS, no VerbalConstant, still
    # ReleaseDeny
    'sprite-wrongtype': dict(W, typ=0x21),
    # deny returns neither retry code nor SUCCESS: bail with no release
    # and no VerbalConstant
    'deny-fail': dict(W, dq=(0x42,)),
    # full-LONG forward pin: negative member arrives as 0xFFFFFFFE
    'verbal-negative': dict(W, verbal=-2),
}
