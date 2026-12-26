"""0x502AA0 CMessageLeaveParty::Run -- differential emu case.

exe (docs/evidence/502AA0.md + disasm): deny-retry loop GetDeny(this+4
/*m_targetId*/, 0 /*THREAD_ASYNCH*/, &ppObj, -1 /*INFINITE*/) while the
zero-extended BYTE rc == 4/SHARED (cmp ax at 0x502ADA) or 5/DENIED
(0x502AE7); on rc == 0/SUCCESS (0x502AF4) read vtable slot 1 of *ppObj
(GetObjectType, call [eax+4] at 0x502AFF) and if it == 0x31/TYPE_SPRITE
(cmp al, 0x31 at 0x502B02 -- full BYTE equality) call
CGameSprite::LeaveParty() DIRECTLY (call 0x751cd0 at 0x502B0A -- not a
vtable dispatch); then ReleaseDeny(this+4, 0, -1) at 0x502B2F, inside the
SUCCESS branch.  Ours (src/CMessage.cpp:15591) is the same shape --
SHARED/DENIED retry, GetObjectType() == TYPE_SPRITE gate (ours
TYPE_SPRITE == 49 == 0x31, live-asserted), direct non-virtual
LeaveParty() call (CGameSprite.h:766), ReleaseDeny inside SUCCESS.

Fixture (clone of the 0x501730 CMessageInsertAction::Run case; the
second fake-vtable slot becomes a per-side REAL-address stub because
LeaveParty is a direct call on both sides, and this_size drops to the
bare 0xC CMessage head):
- sprite blob in the blk pool; its vptr is a FAKE vtable whose slot 1
  holds a stub-lane address (c578970 precedent: stub 'addr' is a block
  address, the code hook fires before fetch), so GetObjectType is a
  symmetric CHECKED stub on both sides; LeaveParty is stubbed at its
  real per-side address (exe 0x751CD0 / ours map) so its real body
  (Bart's lane) is out of scope by construction -- the presence/absence
  of the call is the semantic observable.
- the GetDeny stub injects the sprite through the ppObject stack slot
  and scripts per-set rc streams (rets=[...] then default SUCCESS --
  the loop's only terminal); masks per c42dcf0 (threadNum: ours pushes
  a stale-upper-byte byte vs exe zero-extension; ppObject: exe &stack
  local vs ours arg home).
- exe reads [baldur+0x1C54] and [game+0x372C] inline; ours goes through
  GetObjectGame / GetObjectArray -- ours-side-only inline_ok stubs rets
  the same game / game+0x372C so the GetDeny receiver compares.
- enum constants live-asserted on both sides (SUCCESS 0, SHARED 4,
  DENIED 5, THREAD_ASYNCH 0); ours TYPE_SPRITE == 49 and CMessage
  m_targetId @+4 live-asserted against the ours PDB.
"""
import struct
from pathlib import Path

EXE_RUN = 0x502AA0
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_ARR_REL = 0x372C          # CInfGame -> CGameObjectArray (both sides)
EXE_TYPE_SPRITE = 0x31        # exe cmp al, 0x31 at 0x502B02
EXE_LEAVEPARTY = 0x751CD0     # exe direct call target (0x502B0A)

CASE = {
    'name': 'CMessageLeaveParty::Run',
    'short': 'msg leaveparty run',
    'exe': EXE_RUN,
    'ours': ('map', '?Run@CMessageLeaveParty@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageLeaveParty',
    'this_size': 0xC,         # bare CMessage head, no members
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'baldur_orig': EXE_G_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getobj_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getarr_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'deny_orig': 0x599C70,
        'deny_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_orig': 0x59A010,
        'release_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'leaveparty_orig': EXE_LEAVEPARTY,
        'leaveparty_ours': ('map', '?LeaveParty@CGameSprite@@QAEFXZ'),
        'tsprite_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'success_orig': 0x85186C,
        'success_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shared_orig': 0x851870,
        'shared_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'denied_orig': 0x851871,
        'denied_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'asynch_orig': 0x851873,
        'asynch_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'invalid_ours': ('map', '?INVALID_INDEX@CGameObjectArray@@2HB'),
    },
}

_BASE = dict(otype=EXE_TYPE_SPRITE, tid=0x2A, deny=[0])

SETS = {
    # TYPE_SPRITE: LeaveParty + ReleaseDeny
    'leave':      dict(_BASE),
    # different sprite id, same gate: LeaveParty again
    'leave2':     dict(_BASE, tid=0x400),
    # neighbor 48: full BYTE equality (not >= or bit-test) -> skip
    'skip48':     dict(_BASE, otype=48),
    # not a sprite (0): gate skips, only ReleaseDeny
    'skip0':      dict(_BASE, otype=0),
    # deny retry scripts, then success
    'retry-sh':   dict(_BASE, deny=[4, 0]),
    'retry-deny': dict(_BASE, deny=[5, 0]),
    'retry-mix':  dict(_BASE, deny=[5, 4, 0], tid=0x400),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(CASE['this_size'])
    vt = blk_alloc(0x10)        # fake sprite vtable (slot 1 only)
    vt_gotype = blk_alloc(0x10)  # stub-lane target for slot 1
    sprite = blk_alloc(0x20)    # CGameSprite blob (vptr only is read)
    baldur = blk_alloc(0x1C58)
    game = blk_alloc(0x3730)    # CGameObjectArray embedded @+0x372C

    # Run() takes no stack args (UAEXXZ)
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [])

    # message field: m_targetId @+4 (exe reads in_ECX[1])
    m.uc.mem_write(this + 4, struct.pack('<I', inp['tid']))

    # fake sprite vtable: slot 1 = GetObjectType
    m.uc.mem_write(sprite, struct.pack('<I', vt))
    m.uc.mem_write(vt + 4, struct.pack('<I', vt_gotype))

    # globals + game pointer chain
    m.uc.mem_write(addrs['baldur_' + ('orig' if o else 'ours')],
                   struct.pack('<I', baldur))
    m.uc.mem_write(baldur + EXE_CH_GAME, struct.pack('<I', game))
    m.uc.mem_write(game + EXE_ARR_REL, struct.pack('<I', 0))  # count 0

    # live asserts: enum constants + layout pins
    for nm, want in (('success', 0), ('shared', 4), ('denied', 5),
                     ('asynch', 0)):
        got = bytes(m.uc.mem_read(addrs[nm + ('_orig' if o else '_ours')], 1))
        assert got == bytes([want]), (side, nm, got.hex())
    if o:
        assert bytes(m.uc.mem_read(addrs['success_orig'], 1)) == b'\x00'
    else:
        assert bytes(m.uc.mem_read(addrs['invalid_ours'], 4)) == \
            struct.pack('<i', -1), 'INVALID_INDEX not -1'
        assert bytes(m.uc.mem_read(addrs['tsprite_ours'], 1)) == \
            bytes([EXE_TYPE_SPRITE]), 'TYPE_SPRITE != 49 vs exe cmp al,0x31'
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        msg = layout.our_offsets(pdb, 'CMessage')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME
        assert msg['m_targetId'][0] == 4, 'm_targetId moved vs exe this+4'

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # symmetric CHECKED pairs -- the semantic observables: which sprite
    # is denied, whether the TYPE_SPRITE gate reached LeaveParty, and
    # that ReleaseDeny fires only after SUCCESS
    stub('CGameObjectArray::GetDeny', addrs['deny_' + ('orig' if o else 'ours')],
         'thiscall', 4, 16, arg_masks=[None, None, 0, 0, None],
         default={'writes': [(2, [sprite])], 'ret': 0}, rets=inp['deny'])
    stub('CGameObjectArray::ReleaseDeny',
         addrs['release_' + ('orig' if o else 'ours')], 'thiscall', 3, 12,
         arg_masks=[None] * 4, default={'ret': 0})
    stub('CGameObject::GetObjectType', vt_gotype, 'thiscall', 0, 0,
         default={'ret': inp['otype']})
    # DIRECT call on both sides (exe call 0x751cd0 / ours direct call to
    # the non-virtual CGameSprite::LeaveParty) -- real per-side address
    stub('CGameSprite::LeaveParty',
         addrs['leaveparty_' + ('orig' if o else 'ours')], 'thiscall',
         0, 0, default={'ret': 0})

    if not o:
        # exe inlines [baldur+0x1C54] / [game+0x372C]; ours uses the
        # real accessors -- script them so the GetDeny receiver compares
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, inline_ok=True, default={'ret': game})
        stub('CInfGame::GetObjectArray', addrs['getarr_ours'],
             'thiscall', 0, 0, inline_ok=True,
             default={'ret': game + EXE_ARR_REL})
    return m
