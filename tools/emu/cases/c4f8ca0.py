"""0x4F8CA0 CMessageAddEffect::Run -- differential emu case.

exe (Ghidra): deny-retry loop GetDeny(this+4 /*m_targetId*/, 0, &ppObj,
-1) while rc==4/SHARED or 5/DENIED; on rc==0/SUCCESS read vtable slot 1
(GetObjectType) of *ppObj and if (&1) call slot 0x78 with
(this+0xC /*m_effect ptr value*/, 1, 0, 1) and store this+0xC = 0
(ownership moved into the sprite); then ReleaseDeny(this+4, 0, -1).
Ours (src/CMessage.cpp:11260) is the same shape: SHARED/DENIED retry,
(GetObjectType() & TYPE_AIBASE) gate,
AddEffect(m_effect, EFFECT_LIST_TIMED /*1*/, FALSE, TRUE) +
m_effect = NULL, ReleaseDeny.  Offset-identical: m_targetId @+4,
m_effect @+0xC both sides; ours' vtable decl order puts AddEffect at
byte offset 0x78 (src/CGameAIBase.h:65) -- the fake-vtable dispatch
below proves that slot order LIVE (a different ours slot would miss
the stub and DIFF), and the unmasked (1, 0, 1) stack args prove
EFFECT_LIST_TIMED/FALSE/TRUE against the exe literals.

Fixture (c4f83c0 clone):
- sprite = CGameAIBase blob in the blk pool; its vptr is a FAKE
  vtable whose slots 4 / 0x78 hold stub-lane addresses (c578970
  precedent: the code hook fires before any fetch), so GetObjectType
  / AddEffect are symmetric CHECKED stubs on both sides; AddEffect's
  real body (Bart's lane: effect-list insert) is out of scope by
  construction.
- m_effect is planted with a block address both sides, so the
  AddEffect arg0 compare covers the pointer hand-off, and the
  m_effect = NULL store is the kept ('this', 0xC, 4, 0) write in
  'add' sets ('skip' sets expect no write on either side).
- GetDeny stub injects the sprite through the ppObject slot and
  scripts per-set rc streams (masks per c42dcf0: threadNum /
  ppObject -- exe &stack-local vs ours arg-home garbage).
- exe reads [baldur+0x1C54] / [game+0x372C] inline; ours goes through
  GetObjectGame / GetObjectArray -- ours-side inline_ok stubs rets
  the same addresses so the GetDeny receiver compares (c42dcf0).
"""
import struct
from pathlib import Path

EXE_RUN = 0x4F8CA0
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_ARR_REL = 0x372C          # CInfGame -> CGameObjectArray (both sides)
EXE_VT_ADDFFECT = 0x78        # CGameAIBase::AddEffect vtable byte offset

CASE = {
    'name': 'CMessageAddEffect::Run',
    'short': 'msg addeffect run',
    'exe': EXE_RUN,
    'ours': ('map', '?Run@CMessageAddEffect@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageAddEffect',
    'this_size': 0x10,        # 0xC CMessage head + CGameEffect*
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

_BASE = dict(otype=1, tid=0x2A, deny=[0])

SETS = {
    # AIBase sprite: AddEffect + m_effect=NULL + ReleaseDeny
    'add':        dict(_BASE),
    # not an AI base (0): gate skips, only ReleaseDeny; m_effect kept
    'skip0':      dict(_BASE, otype=0),
    # mask honesty: bit0 clear with other bits set -> skip
    'skip6':      dict(_BASE, otype=0x6),
    # mask honesty: bit0 set among others -> add
    'add-ff':     dict(_BASE, otype=0xFF, tid=0x400),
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
    vt = blk_alloc(0x80)        # fake sprite vtable
    vt_gotype = blk_alloc(0x10)  # stub-lane targets for the two slots
    vt_addeff = blk_alloc(0x10)
    sprite = blk_alloc(0x4A0)   # CGameAIBase
    effect = blk_alloc(0x40)    # the CGameEffect* handed off
    baldur = blk_alloc(0x1C58)
    game = blk_alloc(0x3730)    # CGameObjectArray embedded @+0x372C

    # Run() takes no stack args (UAEXXZ)
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [])

    # message fields: m_targetId @+4, m_effect @+0xC (exe in_ECX[3])
    m.uc.mem_write(this + 4, struct.pack('<I', inp['tid']))
    m.uc.mem_write(this + 0xC, struct.pack('<I', effect))

    # fake sprite vtable: slot 1 (byte 4) = GetObjectType,
    # byte 0x78 = AddEffect
    m.uc.mem_write(sprite, struct.pack('<I', vt))
    m.uc.mem_write(vt + 4, struct.pack('<I', vt_gotype))
    m.uc.mem_write(vt + EXE_VT_ADDFFECT, struct.pack('<I', vt_addeff))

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
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        msg = layout.our_offsets(pdb, 'CMessageAddEffect')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME
        assert msg['m_effect'][0] == 0xC, 'm_effect moved vs exe in_ECX[3]'

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # symmetric CHECKED pairs -- the semantic observables
    stub('CGameObjectArray::GetDeny', addrs['deny_' + ('orig' if o else 'ours')],
         'thiscall', 4, 16, arg_masks=[None, None, 0, 0, None],
         default={'writes': [(2, [sprite])], 'ret': 0}, rets=inp['deny'])
    stub('CGameObjectArray::ReleaseDeny',
         addrs['release_' + ('orig' if o else 'ours')], 'thiscall', 3, 12,
         arg_masks=[None] * 4, default={'ret': 0})
    stub('CGameObject::GetObjectType', vt_gotype, 'thiscall', 0, 0,
         default={'ret': inp['otype']})
    # all four args compared: m_effect ptr + exe literals (1, 0, 1)
    # == (m_effect, EFFECT_LIST_TIMED, FALSE, TRUE)
    stub('CGameAIBase::AddEffect', vt_addeff, 'thiscall', 4, 16,
         default={'ret': 0})

    if not o:
        # exe inlines [baldur+0x1C54] / [game+0x372C]; ours uses the
        # real accessors -- script them so the GetDeny receiver compares
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, inline_ok=True, default={'ret': game})
        stub('CInfGame::GetObjectArray', addrs['getarr_ours'],
             'thiscall', 0, 0, inline_ok=True,
             default={'ret': game + EXE_ARR_REL})
    return m
