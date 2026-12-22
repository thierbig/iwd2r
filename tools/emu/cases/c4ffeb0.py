"""0x4FFEB0 CMessageFadeColor::Run -- differential emu case.

exe (Ghidra, docs/evidence/4FFEB0.md): m_pEngineWorld->m_nBlackOutCountDown
(baldur+0x1C88 -> +0x1200) = 0; GetCurrentVideoMode inlined as the
[chitin+0x3C4] null-chain -> [engine+4]; SetFade inlined: if m_redFade
!= 0 then DAT_008ba322 = m_redFade (NUM_FADE_FRAMES), vm+0x48 =
m_bFadeTo, vm+0x49 = bFadeTo ? NUM_FADE_FRAMES : 0; CScreenWorld::
dword_8F85BC = 3; if (unsigned byte) m_redFade < 10: 20 x { vm
re-read, fade step on vm+0x49 toward DAT_008ba322, [chitin+0x193A]
(m_bDisplayStale) = 1, SleepEx(0x3c, 0) via IAT 0x84733C }.  Ours
(src/CMessage.cpp:23607) has NOTE: Uninline markers -- ours calls the
real CVidMode::SetFade / CVidMode::UpdateFade (their render::Active()
guard is a null no-op with no backend, so no extra observable), and
the real CChitin::GetCurrentVideoMode accessor (exe inlines it ->
ours-side inline_ok stub, c477740 precedent).  The two image statics
(NUM_FADE_FRAMES, dword_8F85BC) are compared by image_watch; every
other observable lives in allocated blocks (baldur / world / vm) or
the stub call sequence.

Fixture:
- one baldur blob behind BOTH globals (exe reads +0x1C88 via
  DAT_008cf6dc and +0x3C4/+0x193A via DAT_008cf6d8); engine chain
  planted for the exe inlined derefs.
- SleepEx stubbed per side (c424180 rule): exe 'iat' at the IAT slot,
  ours 'code' at the cdecl import thunk; default ret 0 -- the 20-vs-0
  call count is part of the comparison.
- sets drive every branch of the body: fade-out decrements to 0,
  fade-in increments to NUM, redFade == 10 skips the loop (unsigned
  byte < 10 boundary), redFade == 0 also skips the NUM store.
- NUM_FADE_FRAMES / dword_8F85BC preseeded with junk on both sides so
  skipped stores are visible in the image_watch lane.
"""
import struct
from pathlib import Path

EXE_RUN = 0x4FFEB0
EXE_G_BALDUR = 0x8CF6DC
EXE_G_CHITIN = 0x8CF6D8
EXE_AE = 0x3C4                # CChitin::m_pActiveEngine (both sides)
EXE_VM_REL = 4                # engine -> CVidMode (both sides)
EXE_EW = 0x1C88               # CBaldurChitin::m_pEngineWorld (both)
EXE_BLACKOUT = 0x1200         # CScreenWorld::m_nBlackOutCountDown (both)
EXE_STALE = 0x193A            # CChitin::m_bDisplayStale (both)
EXE_NFF = 0x8BA322            # exe NUM_FADE_FRAMES (DAT_008ba322)
EXE_DWORD = 0x8F85BC          # exe CScreenWorld::dword_8F85BC
EXE_SLEEP_IAT = 0x84733C      # exe kernel32!SleepEx IAT slot

CASE = {
    'name': 'CMessageFadeColor::Run',
    'short': 'msg fadecolor run',
    'exe': EXE_RUN,
    'ours': ('map', '?Run@CMessageFadeColor@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageFadeColor',
    'this_size': 0x10,        # 0xC CMessage head + 4 fade bytes
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'baldur': EXE_G_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gchitin': EXE_G_CHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gcv_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'sleep': EXE_SLEEP_IAT,
        'sleep_ours': ('map', '?SleepEx@@YAIIH@Z'),
        'nff': EXE_NFF,
        'nff_ours': ('map', '?NUM_FADE_FRAMES@CVidMode@@2EA'),
        'dword': EXE_DWORD,
        'dword_ours': ('map', '?dword_8F85BC@CScreenWorld@@2HA'),
    },
    'image': [
        {'name': 'NUM_FADE_FRAMES', 'orig': EXE_NFF,
         'ours': ('map', '?NUM_FADE_FRAMES@CVidMode@@2EA'), 'size': 1},
        {'name': 'dword_8F85BC', 'orig': EXE_DWORD,
         'ours': ('map', '?dword_8F85BC@CScreenWorld@@2HA'), 'size': 4},
    ],
}

SETS = {
    # bFadeTo=1: vm nFade 7 -> decremented to 0 over the 20 iterations
    'fade-out': dict(fade=(1, 7, 0x66, 0x88), nff=5),
    # bFadeTo=0: nFade 0 -> incremented to NUM over the 20 iterations
    'fade-in':  dict(fade=(0, 7, 0x11, 0x22), nff=5),
    # unsigned byte < 10 boundary: no loop, NUM still stored (10)
    'edge10':   dict(fade=(1, 10, 0x33, 0x44), nff=3),
    # redFade 0: loop skipped AND the NUM store skipped (junk survives)
    'noloop':   dict(fade=(0, 0, 0x55, 0x77), nff=5),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    a = lambda n: addrs[n if o else n + '_ours']
    this = blk_alloc(0x10)      # CMessageFadeColor
    baldur = blk_alloc(0x1C90)  # one CBaldurChitin behind both globals
    engblob = blk_alloc(0x10)   # the [chitin+0x3C4] engine chain node
    vm = blk_alloc(0x80)        # fake CVidMode
    world = blk_alloc(0x1210)   # CScreenWorld with m_nBlackOutCountDown

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])             # Run() takes no stack args

    b = inp['fade']
    m.uc.mem_write(this + 0xC, bytes(b))

    m.uc.mem_write(a('baldur'), struct.pack('<I', baldur))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', baldur))
    m.uc.mem_write(baldur + EXE_AE, struct.pack('<I', engblob))
    m.uc.mem_write(engblob + EXE_VM_REL, struct.pack('<I', vm))
    m.uc.mem_write(baldur + EXE_EW, struct.pack('<I', world))

    # skipped stores must be visible: junk preseeds everywhere
    m.uc.mem_write(world + EXE_BLACKOUT, struct.pack('<I', 0x1234))
    m.uc.mem_write(baldur + EXE_STALE, struct.pack('<I', 0))
    m.uc.mem_write(vm + 0x48, b'\xcd\xcd')
    m.uc.mem_write(a('nff'), struct.pack('<B', inp['nff']))
    m.uc.mem_write(a('dword'), struct.pack('<I', 0x5A5A5A5A))

    if not o:
        # ours-side only: the vanilla exe has no .pdb to read
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        vidm = layout.our_offsets(pdb, 'CVidMode')
        assert vidm['m_bFadeTo'][0] == 0x48, 'm_bFadeTo moved'
        assert vidm['m_nFade'][0] == 0x49, 'm_nFade moved'
        sw = layout.our_offsets(pdb, 'CScreenWorld')
        assert sw['m_nBlackOutCountDown'][0] == 0x1200, 'blackout moved'
        ch = layout.our_offsets(pdb, 'CChitin')
        assert ch['m_bDisplayStale'][0] == 0x193A, 'm_bDisplayStale moved'

    # exe inlines GetCurrentVideoMode; ours uses the real accessor.
    # SetFade / UpdateFade stay REAL on ours (exe inlines them) --
    # stubbing them would fake exactly the logic under test; their
    # render::Active() tail is a null no-op without a backend.
    if not o:
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gcv_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': vm}, 'inline_ok': True})

    # SleepEx(0x3c, 0): exe through the IAT slot (stdcall pops), ours
    # through the cdecl import thunk; the 20-vs-0 call count compares
    m.add_stub({'name': 'kernel32!SleepEx',
                'kind': 'iat' if o else 'code', 'addr': a('sleep'),
                'conv': 'stdcall' if o else 'cdecl', 'nargs': 2,
                'pop': 8 if o else 0, 'default': {'ret': 0}})
    return m
