"""0x50D6F0 CMessageSpriteUpdate::Run(), emulated against our port of the
same method (src/CMessage.cpp CMessageSpriteUpdate::Run).

Shape (exe 0x50D6F0..0x50EE8d, scratch run_head_exe.txt / fin.txt; ours at
?Run@CMessageSpriteUpdate@@UAEXXZ): the sprite-update message.  Resolve
m_targetId through CGameObjectArray::GetDeny (retry while SHARED/DENIED,
bare return when not SUCCESS), then require the object to be a
TYPE_SPRITE.  The full-update gate: when the network provider is 0 (single
player) OR the local player id equals the sprite's m_remotePlayerID
(exe 0x50D78E..0x50D79C: sete dl on the id compare, test dl,dl, je
0x50D7C5 -- the jump target is the re-capture LADDER, so ids DIFFERENT
skips the gate and only the own-sprite case enters it), the update only
applies while a cutscene runs on the host
(m_cutScene == 1 AND m_bIsHost == 0), else finish.  finish (0x50EE3A,
reached from every exit of the deny loop including the not-sprite exit at
0x50EE36 which falls through) re-checks GetObjectType and calls
CGameSprite::sub_75F3D0(this->field_85 & 1) on the sprite (the
test/je/push pair at 0x50EE43..0x50EE50 only selects the argument), then
ReleaseDeny(m_targetId) unconditionally.  Returns void.

The id-compare polarity is the finding this row settled: ca74224be had
flipped ours' == to != on a misread of the je target; the full listing
shows je 0x50D7C5 lands on the apply ladder, not the gate, so ours'
original == matched the exe and ca74224be was reverted in e5e345f76.
The 'mp-own-sprite-gated' set drives the provider!=0 / id-EQUAL case
(own sprite enters the cutscene gate); the id-DIFFERENT skip-gate arm
is undriven (below).

Waivers, all listing-verified (run_head_exe.txt / fin.txt /
run_head_ours.txt / gate_ours.txt / lambda_ours.txt / fin_ours.txt):
1.  Gate accessors: the exe inlines the CNetwork reads
    ([chitin+0x96E] provider, [chitin+0x104C] local player id,
    [chitin+0x1033] host -- 0x952 + the CNetwork members), the game
    deref ([g_pBaldurChitin]+0x1C54) and m_cutScene ([game+0x43E6]);
    ours calls its real CBaldurChitin::GetObjectGame,
    CInfGame::GetObjectArray and CInfGame::GetGameSave.  Those three
    stubs are ours-only inline_ok=True so their events never reach the
    compare; their returns (game_ptr / array receiver / gamesave block)
    are planted constants.  The object-array receiver carries
    game_pad = 0x372C minus the live m_cObjectArray offset so ours' stub
    return lands on the exe's inlined game+0x372C receiver (c405a10
    class); GetDeny/ReleaseDeny receivers compare for real.
2.  vtable dispatch: both sides call GetObjectType (slot 1) through the
    planted vtable -- twice per non-deleted run (head check + finish
    re-check, exe 0x50D770 / 0x50EE3C; ours same shape).  The exe's slot
    points at the dead-code pocket 0x431231 inside 0x431140 (the
    never-taken operator-new arm, c431140 waiver 6 -- nothing executes
    there, only the hook fires); ours' slot at the real function.  The
    stubs are name-matched so the calls compare; rets serve the same
    type byte on both calls.
3.  This-field offsets: the exe reads m_targetId at [this+4]
    (0x50EE5A) and field_85 at [this+0x85] (0x50EE43, ebp = this -- the
    same byte ours' finish lambda loads through closure slot 1,
    lambda_ours.txt 0x66F2A7..0x66F2AC); ours the live
    CMessageSpriteUpdate m_targetId / field_85 offsets from the PDB.
    Planted per side at its own offsets.
4.  Status/type byte constants: the retry loop reloads the
    CGameObjectArray status statics every pass (exe 0x85186C/0x851870/
    0x851871/0x851873, ours the named statics) -- seeded identically;
    the sprite test compares the immediate 0x31 in the exe
    (0x50D775 / 0x50EE3F) and reloads
    ?TYPE_SPRITE@CGameObject@@2EB in ours -- seeded 0x31.
5.  GetDeny seam: the THREAD_ASYNCH byte slot is masked 0xFF (ours
    loads cl from THREAD_ASYNCH over a dirty ECX, the exe zeroes the
    register first); the &ppObj slots are masked 0 -- the exe reuses
    stack slots for the out pointer, ours a local -- and the stub
    delivers the sprite pointer INTO that slot via 'writes'.  The id
    arg ([this+4]) and the receiver compare for real.
6.  Cutscene byte: exe [game+0x43E6] dword inline (waiver 1); ours in
    the stubbed GetGameSave block at the live CGameSave m_cutScene
    offset.  Same planted value; the branch outcome compares.

Undriven: the gate-PASS path (m_cutScene == 1 AND m_bIsHost == 0) and
the provider!=0 / id-DIFFERENT skip-gate arm both fall into the
re-capture ladder at 0x50D7C5 (field_108 flag arms vs [0x85BDB4], the
sprite resref read at +0x12, CResRef ctor 0x78A960, the NO_AREA strcmp
and CopyToString area-name walk) -- that needs the full area/path
fixture stack and is excluded here; every driven set exits at finish or
at the bare deny-fail return.  The deny retry loop is bounded by rets;
the only non-retry fail status driven is DELETED (2).  field_108 is
planted 0 and never read in the driven sets.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch run_head_exe.txt/fin.txt)
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin m_pObjectGame, read inline
EXE_ARRAY_OFF = 0x372C     # CInfGame m_cObjectArray (receiver arithmetic)
EXE_CUTSCENE = 0x43E6      # CInfGame m_cutScene, read inline
EXE_NET = 0x952            # CChitin -> embedded CNetwork
EXE_NET_PROV = 0x1C        # CNetwork m_nServiceProvider (dword)
EXE_NET_HOST = 0x6E1       # CNetwork m_bIsHost (byte)
EXE_LID = 0x104C           # CChitin local player id (dword)
EXE_SPRITE_RID = 0x62      # CGameObject m_remotePlayerID
EXE_THIS_TARGET = 0x4      # CMessage m_targetId
EXE_THIS_FADE = 0x85       # CMessageSpriteUpdate field_85 (ebp = this)
EXE_THIS_F108 = 0x108      # field_108 (ladder flag word, undriven)

CASE = {
    'name': 'CMessageSpriteUpdate::Run',
    'short': 'sprite-update message: GetDeny the target, require a '
             'TYPE_SPRITE, gate the full update on cutscene/host unless '
             'it is the local player\'s own sprite, then finish '
             '(sub_75F3D0 fade + ReleaseDeny)',
    'exe': 0x50D6F0,
    'ours': ('map', '?Run@CMessageSpriteUpdate@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageSpriteUpdate',
    'this_size': 0x10C,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'sub_orig': 0x75F3D0,
        'sub_ours': ('map', '?sub_75F3D0@CGameSprite@@QAEFH@Z'),
        # the exe's GetObjectType call is vtable-dispatched; its slot
        # points into the dead-code pocket inside 0x431140 itself (the
        # never-taken operator-new arm, c431140 waiver 6), ours' at the
        # real function (waiver 2)
        'got_orig': 0x431231,
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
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
        'tt_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        # ours-only inline_ok seam (exe inlines the derefs, waiver 1)
        'og_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'oa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gsv_ours': ('map', '?GetGameSave@CInfGame@@QAEPAVCGameSave@@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides (the gamesave
    # block is ours-only and appended last, so nothing shifts)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    game = blk_alloc(0x4400)    # spans the exe's inline m_cutScene read at +0x43E6
    chitin = blk_alloc(0x2000)  # spans net bytes + lid 0x104C
    spr = blk_alloc(0x100)      # vtable ptr + m_remotePlayerID
    vt = blk_alloc(0x80)        # slot 1 = GetObjectType
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        go = layout.our_offsets(pdb, 'CGameObject')
        rid_rel = go['m_remotePlayerID'][0]
        ig = layout.our_offsets(pdb, 'CInfGame')
        array_rel = ig['m_cObjectArray'][0]
        game_pad = EXE_ARRAY_OFF - array_rel
        msu = layout.our_offsets(pdb, 'CMessageSpriteUpdate')
        t_rel = msu['m_targetId'][0]
        fade_rel = msu['field_85'][0]
        cut_rel = layout.our_offsets(pdb, 'CGameSave')['m_cutScene'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        prov_rel = EXE_NET + net['m_nServiceProvider'][0]
        host_rel = EXE_NET + net['m_bIsHost'][0]
        lid_rel = EXE_NET + net['m_idLocalPlayer'][0]
    else:
        rid_rel = EXE_SPRITE_RID
        game_pad = 0
        t_rel, fade_rel = EXE_THIS_TARGET, EXE_THIS_FADE
        prov_rel = EXE_NET + EXE_NET_PROV
        host_rel = EXE_NET + EXE_NET_HOST
        lid_rel = EXE_LID

    # ours' game pointer carries the pad so the stubbed GetObjectArray
    # return lands on the exe's inlined game+0x372C receiver (waiver 1)
    game_ptr = game + game_pad
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_CHITIN_GAME, pack('<I', game_ptr))
        m.uc.mem_write(game + EXE_CUTSCENE, pack('<I', inp['cut']))

    # gate inputs (waivers 1/6)
    m.uc.mem_write(chitin + prov_rel, pack('<I', inp['provider']))
    m.uc.mem_write(chitin + host_rel, bytes([inp['host']]))
    m.uc.mem_write(chitin + lid_rel, pack('<I', inp['lid']))
    m.uc.mem_write(spr + rid_rel, pack('<I', inp['rid']))

    # this fields at both sides' own offsets (waiver 3)
    m.uc.mem_write(this + t_rel, pack('<I', inp['target']))
    m.uc.mem_write(this + fade_rel, bytes([inp['fade']]))
    m.uc.mem_write(this + EXE_THIS_F108, pack('<I', 0))

    # vtable: slot 1 GetObjectType (waiver 2)
    m.uc.mem_write(spr, pack('<I', vt))
    m.uc.mem_write(vt + 0x04, pack('<I', addrs['got_' + side]))

    # status byte constants the retry loop reloads every pass + the
    # sprite type ours reloads (exe compares the immediate, waiver 4)
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))
    if side == 'ours':
        m.uc.mem_write(addrs['tt_ours'], bytes([0x31]))

    gdd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
           'addr': addrs['gd_' + side], 'conv': 'thiscall',
           'nargs': 4, 'pop': 16,
           # ta byte: ours full ECX after a byte mov; &ppObj: caller slot
           # differs, sprite delivered via writes (waiver 5)
           'arg_masks': [None, None, 0xFF, 0, None],
           'default': {'writes': [(2, [spr])], 'ret': 0}}
    if inp['gd'] != 'ok':
        gdd['rets'] = list(inp['gd'])
    m.add_stub(gdd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    got = {'name': 'CGameObject::GetObjectType', 'kind': 'code',
           'addr': addrs['got_' + side], 'conv': 'thiscall',
           'nargs': 0, 'pop': 0, 'arg_masks': [None],
           'default': {'ret': 0}}
    if inp['got'] is not None:
        # head check + finish re-check, same byte both calls (waiver 2)
        got['rets'] = [inp['got']] * 2
    m.add_stub(got)

    # the fade call: arg = field_85 & 1 on the sprite, compared for real
    m.add_stub({'name': 'CGameSprite::sub_75F3D0', 'kind': 'code',
                'addr': addrs['sub_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})

    if side == 'ours':
        # exe inlines all three (waiver 1)
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['og_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': game_ptr}, 'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['oa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': game_ptr + array_rel},
                    'inline_ok': True})
        gs = blk_alloc(0x200)
        m.uc.mem_write(gs + cut_rel, pack('<I', inp['cut']))
        m.add_stub({'name': 'CInfGame::GetGameSave', 'kind': 'code',
                    'addr': addrs['gsv_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': gs}, 'inline_ok': True})

    return m


BASE = dict(provider=0, lid=0x9999, rid=0x2001, host=1, cut=2, fade=1,
            gd='ok', got=0x31, target=0x1234)

SETS = {
    # non-SUCCESS status -> bare return before any type check: no
    # GetObjectType, no sub_75F3D0, no ReleaseDeny
    'deny-deleted': dict(BASE, gd=[2]),
    # SHARED -> DENIED -> SUCCESS retries, then the sprite arm: two
    # GetObjectType calls, sub_75F3D0(fade), ReleaseDeny(target)
    'deny-retry': dict(BASE, gd=[4, 5, 0]),
    # not a sprite: finish's re-check also sees 0x32, so only
    # ReleaseDeny fires (exe 0x50EE36 falls through into 0x50EE3A)
    'not-sprite': dict(BASE, got=0x32),
    # single player, cutscene != 1: gate fails -> finish, fade arg 0
    'cutscene-not1-fade0': dict(BASE, cut=2, fade=0),
    # cutscene == 1 but not host-only: m_bIsHost != 0 fails the gate ->
    # finish, fade arg 1
    'cutscene1-host1-fade1': dict(BASE, cut=1, host=1, fade=1),
    # THE FIX SET: provider != 0 and local id != sprite
    # m_remotePlayerID -> the gate RUNS (exe 0x50D78E..0x50D79C sete/je
    # skips it only on id equal); pre-fix ours inverted this compare and
    # fell into the undriven ladder instead
    'mp-own-sprite-gated': dict(BASE, provider=1, rid=0x9999),
}
