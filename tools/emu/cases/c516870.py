"""0x516870 CMessageChangeStat::Run -- differential emu case.

exe (Ghidra, docs/evidence/516870.md): deny-retry loop
GetDeny(this+4 /*m_targetId*/, 0, &ppObj, -1) while rc==4/SHARED or
5/DENIED; on rc==0/SUCCESS call CGameSprite::SetAtOffset DIRECTLY
(0x75F800, this = the denied sprite) with (WORD)this+0xC /*m_stat*/,
(DWORD)this+0xE /*m_value*/, (BYTE)this+0x12 /*m_modify*/ -- NO
GetObjectType gate, unlike CMessageChangeDirection::Run (c4f9a70)
which checks vtable slot 1 == 49; then ReleaseDeny(this+4, 0, -1).
rc not in {0,4,5} (e.g. 1): neither callee runs.  Ours
(src/CMessage.cpp:29239) is the same gate-less shape.

Fixture (clone of c4f9a70 CMessageChangeDirection::Run MINUS the
fake vtable + GetObjectType stub, since exe/ours both call
SetAtOffset unconditionally on SUCCESS):
- sprite = plain blob in the blk pool; GetDeny's ppObject
  write-through injects it, and the SetAtOffset receiver compare
  proves the call went to the denied sprite (not the message).
- SetAtOffset is stubbed per side at its REAL address (exe direct
  call site 0x75F800; ours map '?SetAtOffset@CGameSprite@@QAEFIIH@Z')
  with receiver + arg compares; m_stat masked 0xFFFF and m_modify
  0xFF at their declared widths (Task-165: sub-dword params push
  with dead high-word garbage).  SetAtOffset's real body (Bart-lane
  CGameSprite) is out of scope.
- GetDeny masks threadNum + ppObject (c42dcf0 precedent); rc streams
  script the retry arms; exe inlines [baldur+0x1C54] / [game+0x372C],
  ours routes through ours-side inline_ok accessor stubs rets the
  same addresses.
"""
import struct
from pathlib import Path

EXE_RUN = 0x516870
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_ARR_REL = 0x372C          # CInfGame -> CGameObjectArray (both sides)
EXE_SETATOFF = 0x75F800       # CGameSprite::SetAtOffset(WORD,DWORD,BOOL)

CASE = {
    'name': 'CMessageChangeStat::Run',
    'short': 'msg chgstat run',
    'exe': EXE_RUN,
    'ours': ('map', '?Run@CMessageChangeStat@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageChangeStat',
    'this_size': 0x14,        # 0xC head + WORD + DWORD + BOOLEAN (+pad)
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
        'setatoff_orig': EXE_SETATOFF,
        'setatoff_ours': ('map', '?SetAtOffset@CGameSprite@@QAEFIIH@Z'),
        'success_orig': 0x85186C,
        'success_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shared_orig': 0x851870,
        'shared_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'denied_orig': 0x851871,
        'denied_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'asynch_orig': 0x851873,
        'asynch_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
}

_BASE = dict(tid=0x2A, stat=0x5D, value=0x12345678, modify=1, deny=[0])

SETS = {
    # SUCCESS: SetAtOffset(sprite; stat, value, modify) + ReleaseDeny
    'ok':         dict(_BASE),
    # different stat/value/modify flow through (staleness/width proof)
    'ok-2':       dict(_BASE, stat=0xFFFF, value=-5, modify=0xFF, tid=0x401),
    # rc 1: neither SetAtOffset nor ReleaseDeny
    'fail1':      dict(_BASE, deny=[1]),
    # retry scripts then success
    'retry-sh':   dict(_BASE, deny=[4, 0]),
    'retry-deny': dict(_BASE, deny=[5, 0]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(CASE['this_size'])
    sprite = blk_alloc(0x4A0)   # CGameSprite blob (fields only; stubbed)
    baldur = blk_alloc(0x1C58)
    game = blk_alloc(0x3730)    # CGameObjectArray embedded @+0x372C

    # Run() takes no stack args (UAEXXZ)
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [])

    # message fields: m_targetId @+4, m_stat @+0xC, m_value @+0xE,
    # m_modify @+0x12 (exe in_ECX reads)
    m.uc.mem_write(this + 4, struct.pack('<I', inp['tid']))
    m.uc.mem_write(this + 0xC, struct.pack('<H', inp['stat']))
    m.uc.mem_write(this + 0xE, struct.pack('<i', inp['value']))
    m.uc.mem_write(this + 0x12, bytes([inp['modify']]))

    # globals + game pointer chain
    m.uc.mem_write(addrs['baldur_' + ('orig' if o else 'ours')],
                   struct.pack('<I', baldur))
    m.uc.mem_write(baldur + EXE_CH_GAME, struct.pack('<I', game))
    m.uc.mem_write(game + EXE_ARR_REL, struct.pack('<I', 0))  # count 0

    # live asserts: enum constants + (ours) layout pins
    for nm, want in (('success', 0), ('shared', 4), ('denied', 5),
                     ('asynch', 0)):
        got = bytes(m.uc.mem_read(addrs[nm + ('_orig' if o else '_ours')], 1))
        assert got == bytes([want]), (side, nm, got.hex())
    if not o:
        # ours-side only: the vanilla exe has no .pdb to read
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        cs = layout.our_offsets(pdb, 'CMessageChangeStat')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME
        assert cs['m_stat'][0] == 0xC, 'm_stat moved vs exe in_ECX[0xC]'
        assert cs['m_value'][0] == 0xE, 'm_value moved vs exe in_ECX[0xE]'
        assert cs['m_modify'][0] == 0x12, 'm_modify moved vs in_ECX[0x12]'

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # symmetric CHECKED pairs -- the semantic observables
    stub('CGameObjectArray::GetDeny',
         addrs['deny_' + ('orig' if o else 'ours')], 'thiscall', 4, 16,
         arg_masks=[None, None, 0, 0, None],
         default={'writes': [(2, [sprite])], 'ret': 0}, rets=inp['deny'])
    stub('CGameObjectArray::ReleaseDeny',
         addrs['release_' + ('orig' if o else 'ours')], 'thiscall', 3, 12,
         arg_masks=[None] * 4, default={'ret': 0})
    # direct call both sides (exe 0x75F800 / ours map); receiver +
    # args compare, sub-dword args masked at declared width
    stub('CGameSprite::SetAtOffset',
         addrs['setatoff_' + ('orig' if o else 'ours')], 'thiscall', 3, 12,
         arg_masks=[None, 0xFFFF, None, 0xFF], default={'ret': 0})

    if not o:
        # exe inlines [baldur+0x1C54] / [game+0x372C]; ours uses the
        # real accessors -- script them so the GetDeny receiver compares
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, inline_ok=True, default={'ret': game})
        stub('CInfGame::GetObjectArray', addrs['getarr_ours'],
             'thiscall', 0, 0, inline_ok=True,
             default={'ret': game + EXE_ARR_REL})
    return m
