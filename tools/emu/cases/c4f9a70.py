"""0x4F9A70 CMessageChangeDirection::Run -- differential emu case.

exe (Ghidra): deny-retry loop GetDeny(this+4 /*m_targetId*/, 0,
&ppObj, -1) while rc==4/SHARED or 5/DENIED; on rc==0/SUCCESS read
vtable slot 1 (GetObjectType) of *ppObj and if the BYTE ret == 49
(Ghidra's '1' == CGameObject::TYPE_SPRITE == 49,
src/CGameObject.cpp:40) call CGameSprite::SetDirection DIRECTLY
(0x706C80, this = the denied sprite) with (short)this+0xC
/*m_face*/; then ReleaseDeny(this+4, 0, -1).  NOTE the gate is
EQUALITY here, unlike 0x4F83C0/0x4F8CA0 which mask & 1
(TYPE_AIBASE) -- the miss48/miss50/miss-ff sets pin that down.
Ours (src/CMessage.cpp:11620) is the same shape:
GetObjectType() == TYPE_SPRITE -> SetDirection(m_face), ReleaseDeny.
m_targetId @+4 and m_face (SHORT) @+0xC both sides
(exe in_ECX[3]).

Fixture (c4f83c0/c4f8ca0 sibling):
- sprite = blob in the blk pool; its vptr is a FAKE vtable with
  slot 1 -> a stub-lane GetObjectType address (c578970 precedent),
  so the gate ret compares and drives the branch on both sides.
- SetDirection is stubbed per side at its REAL address (exe direct
  call site 0x706C80; ours ('map', '?SetDirection@CGameSprite@@QAEXF@Z')
  -- the SHORT overload, not the CPoint one); receiver (sprite) and
  the direction compare; the arg is masked at declared width 0xFFFF
  (Task-165: sub-dword params push with dead high-word garbage).
  SetDirection's real body (Bart-lane CGameSprite) is out of scope.
- GetDeny masks threadNum + ppObject (c42dcf0); rc streams script
  the retry arms; exe inlines [baldur+0x1C54] / [game+0x372C], ours
  routes through ours-side inline_ok accessor stubs rets the same
  addresses.
"""
import struct
from pathlib import Path

EXE_RUN = 0x4F9A70
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_ARR_REL = 0x372C          # CInfGame -> CGameObjectArray (both sides)
EXE_SETDIR = 0x706C80         # CGameSprite::SetDirection(SHORT)

CASE = {
    'name': 'CMessageChangeDirection::Run',
    'short': 'msg chgdir run',
    'exe': EXE_RUN,
    'ours': ('map', '?Run@CMessageChangeDirection@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageChangeDirection',
    'this_size': 0x10,        # 0xC CMessage head + SHORT m_face (+pad)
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
        'setdir_orig': EXE_SETDIR,
        'setdir_ours': ('map', '?SetDirection@CGameSprite@@QAEXF@Z'),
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

_BASE = dict(otype=49, tid=0x2A, face=0x2A, deny=[0])

SETS = {
    # TYPE_SPRITE (49): SetDirection fires
    'hit49':      dict(_BASE),
    # not a sprite (0): gate skips, only ReleaseDeny
    'miss0':      dict(_BASE, otype=0),
    # equality honesty: neighbours on both sides must miss
    'miss48':     dict(_BASE, otype=48),
    'miss50':     dict(_BASE, otype=50),
    # full-byte equality (0xFF != 49)
    'miss-ff':    dict(_BASE, otype=0xFF),
    # retry scripts + face width coverage (negative, high bit set)
    'retry-sh':   dict(_BASE, face=-1, deny=[4, 0]),
    'retry-deny': dict(_BASE, face=0x7FFF, deny=[5, 0]),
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

    # message fields: m_targetId @+4, m_face @+0xC (exe in_ECX[3])
    m.uc.mem_write(this + 4, struct.pack('<I', inp['tid']))
    m.uc.mem_write(this + 0xC, struct.pack('<h', inp['face']))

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
        msg = layout.our_offsets(pdb, 'CMessageChangeDirection')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME
        assert msg['m_face'][0] == 0xC, 'm_face moved vs exe in_ECX[3]'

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
    # direct call both sides (exe 0x706C80 / ours map); receiver +
    # direction compare, masked at the declared SHORT width
    stub('CGameSprite::SetDirection',
         addrs['setdir_' + ('orig' if o else 'ours')], 'thiscall', 1, 4,
         arg_masks=[None, 0xFFFF], default={'ret': 0})

    if not o:
        # exe inlines [baldur+0x1C54] / [game+0x372C]; ours uses the
        # real accessors -- script them so the GetDeny receiver compares
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, inline_ok=True, default={'ret': game})
        stub('CInfGame::GetObjectArray', addrs['getarr_ours'],
             'thiscall', 0, 0, inline_ok=True,
             default={'ret': game + EXE_ARR_REL})
    return m
