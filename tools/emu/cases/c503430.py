"""0x503430 CMessagePlaySound::Run -- differential emu case.

exe (capstone on 0x503430): deny-retry loop GetDeny(this+4
/*m_targetId*/, THREAD_ASYNCH 0x851873, &ppObj, -1) while rc==
SHARED 0x851870 (=4) or DENIED 0x851871 (=5); rc != SUCCESS
0x85186C (=0) jumps 0x5034d4 ( NOTHING runs -- ReleaseDeny is
INSIDE the success branch, like ours); on SUCCESS read vtable
slot 1 ([eax+4], GetObjectType) of *ppObj, `cmp al, 0x31`
(49 == CGameObject::TYPE_SPRITE), and on hit call
CGameSprite::PlaySound DIRECTLY (0x7011E0) with (soundID movzx
byte [esi+0x14] /*m_soundId*/, [esi+0xC] /*m_showText*/,
[esi+0x10] /*m_showCircle*/, 0); then ReleaseDeny (0x59A010).
Ours (src/CMessage.cpp:15869) is the same shape:
GetDeny loop -> GetObjectType() == TYPE_SPRITE ->
PlaySound(m_soundId, m_showText, m_showCircle, FALSE) ->
ReleaseDeny, all inside the SUCCESS branch.

Fixture (c4f9a70 CMessageChangeDirection::Run sibling; the
SetDirection stub lane becomes a 4-arg PlaySound lane):
- sprite = blob in the blk pool; its vptr is a FAKE vtable with
  slot 1 -> a stub-lane GetObjectType address (c578970 precedent),
  so the gate ret compares and drives the branch on both sides.
- PlaySound stubbed per side at its REAL address (exe direct call
  site 0x7011E0; ours ('map', '?PlaySoundA@CGameSprite@@QAEXEHHH@Z')
  -- the (BYTE, BOOL, BOOL, BOOL) overload, macro-renamed PlaySoundA
  by mmsystem.h and NOT the CResRef one);
  all four args compare, soundId masked at the declared BYTE width
  (Task-165: sub-dword params push with dead high-word garbage).
  PlaySound's real body (Bart-lane CGameSprite) is out of scope.
- GetDeny masks threadNum + ppObject (c42dcf0); rc streams script
  the retry arms; exe inlines [baldur+0x1C54] / [game+0x372C], ours
  routes through ours-side inline_ok accessor stubs rets the same
  addresses.
"""
import struct
from pathlib import Path

EXE_RUN = 0x503430
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_ARR_REL = 0x372C          # CInfGame -> CGameObjectArray (both sides)
EXE_PLAY = 0x7011E0           # CGameSprite::PlaySound(BYTE,BOOL,BOOL,BOOL)

CASE = {
    'name': 'CMessagePlaySound::Run',
    'short': 'msg playsound run',
    'exe': EXE_RUN,
    'ours': ('map', '?Run@CMessagePlaySound@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessagePlaySound',
    'this_size': 0x18,        # 0xC head + BOOL showText + BOOL showCircle + BYTE soundId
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
        'play_orig': EXE_PLAY,
        'play_ours': ('map', '?PlaySoundA@CGameSprite@@QAEXEHHH@Z'),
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

_BASE = dict(otype=49, tid=0x2A, sid=5, txt=1, circ=1, deny=[0])

SETS = {
    # TYPE_SPRITE (49): PlaySound + ReleaseDeny fire
    'hit49':      dict(_BASE),
    # not a sprite (0): gate skips, only ReleaseDeny
    'miss0':      dict(_BASE, otype=0),
    # equality honesty: neighbours on both sides must miss
    'miss48':     dict(_BASE, otype=48),
    'miss50':     dict(_BASE, otype=50),
    # full-byte equality (0xFF != 49)
    'miss-ff':    dict(_BASE, otype=0xFF),
    # PlaySound arg widths + value coverage (BOOL passthrough 2/0, BYTE 0xFF)
    'args-ff':    dict(_BASE, sid=0xFF, txt=2, circ=0),
    # retry scripts
    'retry-sh':   dict(_BASE, deny=[4, 0]),
    'retry-deny': dict(_BASE, deny=[5, 0]),
    # rc not in {SHARED, DENIED, SUCCESS}: neither PlaySound nor ReleaseDeny
    'fail1':      dict(_BASE, deny=[1]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(CASE['this_size'])
    vt = blk_alloc(0x80)        # fake sprite vtable
    vt_gotype = blk_alloc(0x10)  # stub-lane target for slot 1
    sprite = blk_alloc(0x4A0)   # CGameSprite
    baldur = blk_alloc(0x1C58)
    game = blk_alloc(0x3730)    # CGameObjectArray embedded @+0x372C

    # Run() takes no stack args (UAEXXZ)
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [])

    # message fields: m_targetId @+4, m_showText @+0xC, m_showCircle
    # @+0x10 (BOOL dwords), m_soundId @+0x14 (BYTE)
    m.uc.mem_write(this + 4, struct.pack('<I', inp['tid']))
    m.uc.mem_write(this + 0xC, struct.pack('<i', inp['txt']))
    m.uc.mem_write(this + 0x10, struct.pack('<i', inp['circ']))
    m.uc.mem_write(this + 0x14, struct.pack('<B', inp['sid']))

    # fake sprite vtable: slot 1 (byte 4) = GetObjectType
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
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        msg = layout.our_offsets(pdb, 'CMessagePlaySound')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME
        assert msg['m_showText'][0] == 0xC, 'm_showText moved'
        assert msg['m_showCircle'][0] == 0x10, 'm_showCircle moved'
        assert msg['m_soundId'][0] == 0x14, 'm_soundId moved'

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
    # direct call both sides (exe 0x7011E0 / ours map); all four args
    # compare, soundId masked at the declared BYTE width
    stub('CGameSprite::PlaySound', addrs['play_' + ('orig' if o else 'ours')],
         'thiscall', 4, 16, arg_masks=[None, 0xFF, None, None, None],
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
