"""0x513420 CMessage90::Run(void).

Deny wheel: GetDeny(m_targetId, THREAD_ASYNCH, &ppObj, -1) on the
shared CGameObjectArray (game+0x372C both sides), retrying on
SHARED/DENIED (cmp wheel 0x51344E-0x513474), bailing without any
release on anything else.  On SUCCESS the target's virtual GetObjectType
(vcall [eax+4] 0x51347F, compared against the TYPE_SPRITE byte -- exe
.data 0x84C507 vs ours' mapped global, asserted 0x31 both sides) gates
the sprite arm; non-sprite targets just ReleaseDeny (jne 0x513495).

The sprite arm calls the recovered helper DIRECTLY (not virtual):
CGameSprite::sub_75F3D0(field_C & 0xFF) -- call 0x75F3D0 0x513490.
The exe feeds the arg as a ZERO-EXTENDED BYTE of this+0xC
(0x513486 xor ecx,ecx / 0x513488 mov cl,[esi+0xC]) and the callee
reads the param as a byte (0x75F3EF mov al,[esp+0x20]); ours passed
the full int until fixed to `field_C & 0xFF` (this case pins that
fix -- the fielc-wide set drives 0x1FF through both sides and the
stub-recorded arg must read 0xFF on both).  ReleaseDeny(m_targetId,
THREAD_ASYNCH, -1) closes every SUCCESS arm (call chain 0x513495-...).

Shape-clone of c5111F0 (CMessageVisibilityMapMove::Run, 6/6 EQUAL):
same planted STUB_PAGE GetObjectType pocket (vtbl slot +4, identical
address both sides), same game_pad rebase so ours' real getters end at
receiver game+0x372C, same rc bytes read live per image.  No GetPos /
GetVisibleTerrainTable pockets and no m_pArea guard here -- the sprite
arm is the one direct call.

Not driven: GetDeny returning SUCCESS with a NULL object -- both sides
deref the object vtable before any guard could help.

rc bytes read live per image (map symbols on ours, asserted literals
on the exe).
"""

import struct
from pathlib import Path

# exe-side frozen literals (decompile 0x513420 + callees)
EXE_CHITINB = 0x8CF6DC     # CBaldurChitin* g_pBaldurChitin (exe .data)
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin::m_pObjectGame (exe)
EXE_ARRAY_OFF = 0x372C     # CInfGame::m_cObjectArray (exe)
EXE_MSG_TARGET = 0x4       # CMessage::m_targetId (exe)
EXE_MSG_FIELDC = 0xC       # CMessage90::field_C (exe)
EXE_SPRITE_SUB = 0x75F3D0  # CGameSprite::sub_75F3D0 (exe)
EXE_TYPE_SPRITE = 0x84C507  # CGameObject::TYPE_SPRITE storage (exe .data)

# STUB_PAGE pocket, identical address both sides (planted vtable)
OFF_GT = 0x110             # CGameObject::GetObjectType slot (+4)

CASE = {
    'name': 'CMessage90::Run',
    'short': 'Message90::Run',
    'exe': 0x513420,
    'ours': ('map', '?Run@CMessage90@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessage90',
    'this_size': 0x10,
    'members': ('m_targetId', 'field_C'),
    'field_mapped': False,   # offsets read live from the PDB
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@'
                    'I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'sub_orig': EXE_SPRITE_SUB,
        'sub_ours': ('map', '?sub_75F3D0@CGameSprite@@QAEFH@Z'),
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
        'typ_orig': EXE_TYPE_SPRITE,
        'typ_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    tgt = blk_alloc(0x80)    # sprite target: only the vtable ptr is read
    vt = blk_alloc(0x40)     # planted vtable: slot +4 only
    game = blk_alloc(0x10)
    chb = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # ours-side live offsets; the orig branch uses frozen literals only
    # (pe.path on the orig side is the vanilla exe, which has no PDB)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        msgo = layout.our_offsets(pdb, 'CMessage90')
        msg_tid = msgo['m_targetId'][0]
        msg_fldc = msgo['field_C'][0]
        ch_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        assert m.uc.mem_read(addrs['typ_ours'], 1)[0] == 0x31
    else:
        msg_tid = EXE_MSG_TARGET
        msg_fldc = EXE_MSG_FIELDC
        ch_game = EXE_CHITIN_GAME
        game_pad = 0
        assert (EXE_MSG_TARGET, EXE_MSG_FIELDC) == (0x4, 0xC)
        assert (EXE_CHITIN_GAME, EXE_ARRAY_OFF) == (0x1C54, 0x372C)

    # message state: the two members Run reads
    m.uc.mem_write(this + msg_tid, pack('<I', inp['tid']))
    m.uc.mem_write(this + msg_fldc, pack('<i', inp['fielc']))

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

    # rc bytes live out of each image; TYPE_SPRITE byte asserted 0x31
    # (exe side is startup-initialized storage: mirror ours' value if
    # the file image has not got it yet)
    rc = {k: m.uc.mem_read(addrs['rc_' + sfx + '_' + side], 1)[0]
          for k, sfx in (('SUCCESS', 'suc'), ('SHARED', 'sha'),
                         ('DENIED', 'den'), ('THREAD_ASYNCH', 'asy'))}
    if side == 'orig':
        assert rc['SUCCESS'] == 0 and rc['SHARED'] == 4 \
            and rc['DENIED'] == 5 and rc['THREAD_ASYNCH'] == 0
        if m.uc.mem_read(addrs['typ_orig'], 1)[0] != 0x31:
            m.uc.mem_write(addrs['typ_orig'], bytes([0x31]))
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
    # the sprite-arm helper: direct call, one int arg -- the exe pushes
    # the zero-extended low byte of field_C and ours (post-fix) the same
    # masked value, so the recorded arg is the forwarding proof.  SHORT
    # return is ignored by both sides.
    m.add_stub({'name': 'CGameSprite::sub_75F3D0', 'kind': 'code',
                'addr': addrs['sub_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 1}})

    # target dispatch through the planted table; receiver raw (tgt)
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + OFF_GT, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'rets': [inp['typ'], inp['typ']]})
    return m


W = dict(tid=0x4001, fielc=1, typ=0x31, dq=('SUCCESS',))

SETS = {
    # sprite arm: sub_75F3D0(field_C & 0xFF) + ReleaseDeny
    'sprite-hit': dict(W),
    # deny wheel spins twice (SHARED then DENIED) into the sprite arm
    'sprite-retry2': dict(W, dq=('SHARED', 'DENIED', 'SUCCESS')),
    # non-sprite target: SUCCESS, no sub call, still ReleaseDeny
    'non-sprite': dict(W, typ=0x21),
    # deny returns neither retry code nor SUCCESS: bail with no release
    'deny-fail': dict(W, dq=(0x42,)),
    # field_C = 0x1FF: the byte truncation pin -- the stub-recorded arg
    # must read 0xFF on BOTH sides (exe mov cl,[esi+0xC]; ours & 0xFF)
    'fielc-wide-trunc': dict(W, fielc=0x1FF),
    # negative field_C: same truncation through the sign -- 0xF6 byte
    'fielc-neg-trunc': dict(W, fielc=-10),
}
