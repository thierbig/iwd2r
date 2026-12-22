"""0x50FC80 CMessageStopFollow::Run(), emulated against our port of the
same method (src/CMessage.cpp CMessageStopFollow::Run).

Shape (exe 0x50FC80.., docs/evidence/50FC80.md decompile; ours
?Run@CMessageStopFollow@@UAEXXZ): the stop-follow message.  Resolve
m_targetId ([this+4], in_ECX[1]) through CGameObjectArray::GetDeny
(m_targetId, THREAD_ASYNCH, &pSprite, INFINITE -- retry while
SHARED [0x851870] / DENIED [0x851871]); a non-SUCCESS status returns
bare (no type check, no ReleaseDeny).  On SUCCESS [0x85186C]:
pSprite->GetObjectType() (**(code**)(*pSprite+4) -- vtable slot 1) and
when it returns TYPE_SPRITE (byte 0x31), m_followStart = 0
([pSprite+0x54C8], dword).  ReleaseDeny(m_targetId, THREAD_ASYNCH,
INFINITE) in every SUCCESS arm.  Returns void.  Fixture = c50f7b0's
deny seam with a sprite-shaped preseed_heap target (c50f9f0 without
the extra virtual slots / direct sprite calls).

Waivers, listing-verified (docs/evidence/50FC80.md; fixture = c50f7b0
deny seam + preseed_heap target block):
1.  Game/array accessors: the exe inlines [g_pBaldurChitin]+0x1C54 and
    the +0x372C array arithmetic; ours calls CBaldurChitin::
    GetObjectGame + CInfGame::GetObjectArray -- ours-only inline_ok
    stubs; ours' game pointer carries game_pad = 0x372C minus the live
    m_cObjectArray offset so the stubbed array return lands on the
    exe's inlined receiver (c405a10 class).  GetDeny/ReleaseDeny
    receivers compare for real.
2.  vtable dispatch: both sides call GetObjectType (slot 1) through
    the planted vtable.  The exe's slot points at the dead-code pocket
    0x431231 inside 0x431140 (the never-taken operator-new arm,
    c431140 waiver 6 -- nothing executes there, only the hook fires);
    ours' slot at the real function.  The stubs are name-matched so
    the calls compare; the ret serves the set's type byte.
3.  This-field offsets: field_mapped (exe m_targetId at +4 per the
    header comments; ours the live PDB offset).
4.  Status/type byte constants: the retry loop reloads the
    CGameObjectArray status statics every pass (exe 0x85186C/70/71/73,
    ours the named statics) -- seeded identically 0/4/5/0; the type
    test compares the immediate 0x31 in the exe and reloads
    ?TYPE_SPRITE@CGameObject@@2EB in ours -- seeded 0x31.
5.  GetDeny seam: the THREAD_ASYNCH byte slot is masked 0xFF (ours
    loads cl from THREAD_ASYNCH over a dirty ECX, the exe zeroes the
    register first); the &ppObj slots are masked 0 -- the exe reuses a
    stack slot for the out pointer, ours a local -- and the stub
    delivers the target pointer INTO that slot via 'writes'.  The id
    arg ([this+4]) and the receiver compare for real.
6.  m_followStart: planted 0x11111111 at each side's own
    CGameSprite::m_followStart offset (exe 0x54C8; ours live PDB) so
    the runtime zero-store is visible in the tracked block's final
    state (c5053a0 pattern).

Undriven: non-retry non-DELETED GetDeny statuses (3/1 -- same bare
return exit as the driven DELETED set); GetDeny SUCCESS with the
target pointer NULL would fault identically on both sides and is not
driven.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (docs/evidence/50FC80.md)
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin m_pObjectGame, read inline
EXE_ARRAY = 0x372C         # CInfGame m_cObjectArray (receiver arithmetic)
EXE_FOLLOW_START = 0x54C8  # CGameSprite::m_followStart
EXE_SUC = 0x85186C
EXE_SHR = 0x851870
EXE_DEN = 0x851871
EXE_TA = 0x851873
TYPE_SPRITE_EXE = 0x31

CASE = {
    'name': 'CMessageStopFollow::Run',
    'short': 'stop-follow message: GetDeny the sprite (retry while '
             'SHARED/DENIED, bare return when not SUCCESS), require '
             'TYPE_SPRITE, zero m_followStart, then ReleaseDeny',
    'exe': 0x50FC80,
    'ours': ('map', '?Run@CMessageStopFollow@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageStopFollow',
    'this_size': 0x10,
    'members': ('m_targetId',),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        # the exe's GetObjectType call is vtable-dispatched; its slot
        # points into the dead-code pocket inside 0x431140 itself (the
        # never-taken operator-new arm, c431140 waiver 6), ours' at the
        # real function (waiver 2)
        'got_orig': 0x431231,
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': EXE_SUC,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': EXE_SHR,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': EXE_DEN,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': EXE_TA,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        # ours reloads the type byte static; the exe compares the
        # immediate (waiver 4)
        'ts_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        # ours-only inline_ok seams (exe inlines the derefs, waiver 1)
        'og_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'oa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x400)     # never dereferenced: receiver arithmetic only
    vtbl = blk_alloc(0x40)      # slot 1 = GetObjectType
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    spr = m.preseed_heap(0x56A0, b'', 0)  # sprite-shaped target: tracked
    # so the runtime m_followStart zero-store lands in final state

    off = ctx['off'][side]
    t_rel = off['m_targetId']

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        fs_rel = layout.our_offsets(pdb, 'CGameSprite')['m_followStart'][0]
        array_rel = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        game_pad = EXE_ARRAY - array_rel
    else:
        fs_rel = EXE_FOLLOW_START
        game_pad = 0

    # ours' game pointer carries the pad so the stubbed GetObjectArray
    # return lands on the exe's inlined game+0x372C receiver (waiver 1)
    game_ptr = game + game_pad
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_CHITIN_GAME, pack('<I', game_ptr))

    # this fields at both sides' own offsets (waiver 3)
    m.uc.mem_write(this + t_rel, pack('<I', inp['target']))

    # vtable: slot 1 GetObjectType (waiver 2); the sprite's vtable
    # pointer itself is a build-time input, the runtime zero-store is
    # what the final-state compare sees (waiver 6)
    m.uc.mem_write(spr, pack('<I', vtbl))
    m.uc.mem_write(vtbl + 0x04, pack('<I', addrs['got_' + side]))
    if inp['fs0'] is not None:
        m.uc.mem_write(spr + fs_rel, pack('<I', inp['fs0']))

    # status byte constants the retry loop reloads every pass + the
    # type byte ours reloads (exe compares the immediate, waiver 4)
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))
    if side == 'ours':
        m.uc.mem_write(addrs['ts_ours'], bytes([TYPE_SPRITE_EXE]))

    gdd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
           'addr': addrs['gd_' + side], 'conv': 'thiscall',
           'nargs': 4, 'pop': 16,
           # ta byte: ours full ECX after a byte mov; &ppObj: caller slot
           # differs, target delivered via writes (waiver 5)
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

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['got_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': inp['got']}})

    if side == 'ours':
        # exe inlines both (waiver 1)
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['og_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': game_ptr}, 'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['oa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': game_ptr + array_rel},
                    'inline_ok': True})

    return m


BASE = dict(gd='ok', got=TYPE_SPRITE_EXE, target=0x33, fs0=0x11111111)

SETS = {
    # non-SUCCESS status -> bare return: no GetObjectType, no store,
    # no ReleaseDeny
    'deny-deleted': dict(BASE, gd=[2]),
    # SHARED -> DENIED -> SUCCESS retries, then m_followStart
    # 0x11111111 -> 0, ReleaseDeny(target)
    'deny-retry-sprite': dict(BASE, gd=[4, 5, 0]),
    # plain SUCCESS sprite arm off the default GetDeny ret
    'sprite': dict(BASE),
    # not a sprite: m_followStart keeps its planted 0x11111111,
    # ReleaseDeny still fires
    'not-sprite': dict(BASE, got=0x30),
}
