"""0x501730 CMessageInsertAction::Run -- differential emu case.

exe (docs/evidence/501730.md + disasm): deny-retry loop
GetDeny(this+4 /*m_targetId*/, 0, &ppObj, -1) while rc==4/SHARED or
5/DENIED (0x501759); on rc==0/SUCCESS read vtable slot 1
(GetObjectType, call [eax+4] at 0x50178f) of *ppObj and if (&1) call
slot 0x88 (InsertAction, call [edx+0x88] at 0x5017a0, arg =
this+0xC /*&m_action*/) and store ppObj[0x11c]=1 (m_interrupt
@sprite+0x470, 0x5017aa); then ReleaseDeny(this+4, 0, -1).  Ours
(src/CMessage.cpp:15470) is the same shape -- SHARED/DENIED retry,
(GetObjectType() & TYPE_AIBASE) gate, InsertAction(m_action) +
m_interrupt = TRUE, ReleaseDeny inside the SUCCESS branch.

Fixture (clone of the 0x4F83C0 CMessageAddAction::Run case; only the
Run symbol, the second vtable slot 0x88 (InsertAction vs AddAction
0x74), and the class name differ -- identical single-CAIAction
member layout, this_size 0xE4):
- sprite = CGameAIBase blob in the blk pool (write COMPARED --
  offsets match per the live assert).  Its vptr is a FAKE vtable
  whose slots 1 / 0x88 hold stub-lane addresses (c578970 precedent:
  stub 'addr' is a block address, the code hook fires before fetch),
  so GetObjectType / InsertAction are symmetric CHECKED stubs on
  both sides and their ret/args compare; InsertAction's real body
  (Bart's lane, a full queue insert) is out of scope by construction.
- the GetDeny stub injects the sprite through the ppObject stack
  slot and scripts per-set rc streams (rets=[...] then default
  SUCCESS -- the loop's only terminal); masks per c42dcf0
  (threadNum: ours pushes a stale-upper-byte byte vs exe
  zero-extension; ppObject: exe &stack local vs ours arg home).
- exe reads [baldur+0x1C54] and [game+0x372C] inline; ours goes
  through GetObjectGame / GetObjectArray -- ours-side-only inline_ok
  stubs rets the same game / game+0x372C so the GetDeny receiver
  compares (c42dcf0 precedent).
- m_interrupt is the observable: 'add' sets expect kept write
  (sprite, 0x470, 4, 1) on both sides; 'skip' sets expect none.
"""
import struct
from pathlib import Path

EXE_RUN = 0x501730
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_ARR_REL = 0x372C          # CInfGame -> CGameObjectArray (both sides)
EXE_INTERRUPT = 0x470         # CGameAIBase::m_interrupt (both sides)
EXE_VT_INSERT = 0x88          # CGameAIBase::InsertAction vtable byte offset

CASE = {
    'name': 'CMessageInsertAction::Run',
    'short': 'msg insertact run',
    'exe': EXE_RUN,
    'ours': ('map', '?Run@CMessageInsertAction@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageInsertAction',
    'this_size': 0xE4,        # 0xC CMessage head + CAIAction (to 0xD6)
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
    # AIBase sprite: InsertAction + m_interrupt + ReleaseDeny
    'add':        dict(_BASE),
    # not an AI base (0): gate skips, only ReleaseDeny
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
    vt = blk_alloc(0x90)        # fake sprite vtable (up to slot 0x88)
    vt_gotype = blk_alloc(0x10)  # stub-lane targets for the two slots
    vt_insact = blk_alloc(0x10)
    sprite = blk_alloc(0x4A0)   # CGameAIBase: m_interrupt @+0x470
    baldur = blk_alloc(0x1C58)
    game = blk_alloc(0x3730)    # CGameObjectArray embedded @+0x372C

    # Run() takes no stack args (UAEXXZ)
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [])

    # message fields: m_targetId @+4 (exe reads in_ECX[1]),
    # m_action witness dword @+0xC (passed &m_action to InsertAction)
    m.uc.mem_write(this + 4, struct.pack('<I', inp['tid']))
    m.uc.mem_write(this + 0xC, struct.pack('<I', 0x2A))

    # fake sprite vtable: slot 1 = GetObjectType, slot 0x88 = InsertAction
    m.uc.mem_write(sprite, struct.pack('<I', vt))
    m.uc.mem_write(vt + 4, struct.pack('<I', vt_gotype))
    m.uc.mem_write(vt + EXE_VT_INSERT, struct.pack('<I', vt_insact))
    m.uc.mem_write(sprite + EXE_INTERRUPT, struct.pack('<I', 0))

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
        ai = layout.our_offsets(pdb, 'CGameAIBase')
        msg = layout.our_offsets(pdb, 'CMessageInsertAction')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME
        assert ai['m_interrupt'][0] == EXE_INTERRUPT, \
            'm_interrupt moved vs exe ppObj[0x11c]'
        assert msg['m_action'][0] == 0xC, 'm_action moved vs exe this+0xC'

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
    # arg0 = &m_action = this+0xC on both sides (offset live-compared)
    stub('CGameAIBase::InsertAction', vt_insact, 'thiscall', 1, 4,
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
