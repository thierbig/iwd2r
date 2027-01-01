"""0x4242B0 CBaldurChitin::MainAIThread(void* userInfo) -> void.

The AI thread's pump (survey row; ours src/CBaldurChitin.cpp:1053).
Listing 0x4242b0..0x424603 (exe, boundaries verified) vs ours 0x48e820:

    RegisterThread()                        exe 0x78eba0 / ours map
    nAI = GetPrivateProfileIntA(sec         exe IAT [0x847310] via ebp;
        0x8a6d64, key 0x8a6ea4, 15,         ours cdecl
        g_pChitin->GetIniFileName())        ?GetPrivateProfileIntA@@YAI...
        0x4242f4; GetIniFileName is a       VIRTUAL slot 0xa0 of this's
        vtable call 0x4242db                vtable (exe vtable 0x847f90,
                                            slot holds 0x422de0)
    if invalid (0x4242fa..0x424304)         sets bad-priority-*: the text
        -> sValue.Format at 0x7faee8        written back is compared
        + WritePrivateProfileStringA        (lib_model's CString)
        0x42434a + ~CString 0x7fcc1a
    SetThreadPriority(GetCurrentThread(),   IAT 0x8472f4/0x8472f8 via
        nAI) 0x424361                       edi/ebx
    if (!field_1A28 [this+0x1a28] word)     0x424379
        =1; if dwPlatformId==2              [this+0xfa] 0x424394
        -> GetPrivateProfileIntA(NT_SMOOTH_SOUND_KEY 0x8a6e94, def 1)
        != 0 -> SetThreadPriority(cur, 2)
    nMusic = GetPrivateProfileIntA(key      0x4243da; same Format arm,
        0x8a6e7c, 15)                       both driven
    SetThreadPriority(m_hMusicThread        0x42445b, handle [this+0x38c]
        [this+0x38c], nMusic)
    L_top: if (m_bExitMainAIThread          [this+0x388] 0x42445d
        [+0x388]) -> return
    if (pActiveEngine ==                    g_pBaldurChitin 0x8cf6dc
        m_pEngineProjector)                 [0x3c4] vs [0x1c5c] 0x42448a
        v1 is a STACK slot [esp+0x10]       ours: local DWORD v1 -- both
        if (v1++ == 10) 0x424499            stack, never compared
            v1 = 0; WaitForSingleObject     IAT 0x84731c; [this+0x2f8]
            (m_eventTimer, 100); handle;        100 == WAIT_ABANDONED
            if WAIT_ABANDONED 0x80 -> return  0x4244b9
            ResetEvent(m_eventTimer)        IAT 0x8472fc
    else:
        WaitForSingleObject(m_eventTimer,   0x4244db
            100); if 0x80 -> return
        if (m_nRenderPerSec [this+0x194]    0x4244e8
            >= 15 || m_nAIPerSec [this+0x188] <= 24):
            if (field_19C [this+0x19c])     0x4244f1/0x424518
                field_19C = max(f19c-1, 0); if (f19c) SleepEx(f19c, 0)
        else:
            if (f19c < 30) f19c += 5;       0x4244fa..0x424508
            SleepEx(f19c, 0)                IAT 0x84733c
        ResetEvent(m_eventTimer)            0x424547
        tick = GetTickCount()               IAT 0x847300; statics
        dword_8CF6E4 = tick - dword_8CF6E0  0x8CF6E0/E4 (ours: function-
        if (dword_8CF6E4 < 1000 / TUPS - 10) local statics $0/$1); TUPS is
            continue                        the class static CChitin::
        dword_8CF6E0 = tick                 TIMER_UPDATES_PER_SECOND (exe
                                            div [0x8b9e48], image value
                                            0x1e; ours 30 -- same)
    bottom (both arms): if (m_bAIStale      [this+0x1936] 0x42457f
        == TRUE):
        m_bInAsynchronousUpdate [this+0x1912] = 1;
        AsynchronousUpdate(0,0,0,0,0)       VIRTUAL slot 0x90 (exe holds
                                            0x4237a0), 5 stack args
        m_bInAsynchronousUpdate = 0;
        m_bDisplayStale [this+0x193a] = 1
    if (m_bExitMainAIThread)                0x4245c8
        SuspendThread(m_hMainAIThread)      IAT 0x847304, [this+0x384]
    -> L_top

Loop bounds are NOT static: the exit flag is a pure READ lane in the
body, so every walk is driven by PLANTED transitions -- the machine.py
stub 'flips' spec on ResetEvent (the last stub call of every full
iteration) writes the exit byte [this+0x388] on its nth firing.  All
five walks are bounded and the stub stream is finite.

Arm coverage across the sets: immediate exit (flag pre-planted), the
projector arm with the v1 wrap at 10 (wait + ResetEvent on the 11th
iteration), the render/ai ramp arm (f19c += 5, SleepEx), the decay arm
(f19c = max(f19c-1,0), SleepEx), the m_bAIStale==TRUE block and the
skip arm, the WAIT_ABANDONED early return out of the ELSE arm (the
stub-ret FLIP: WaitForSingleObject 0 vs 0x80 between sets), and the
exit-path SuspendThread, and the rewrite of a priority outside 0..2 / 15.
Every call argument is compared (handles, priorities, waits, sleeps).

Comparison surface = stub stream + recorded flip writes + the member
and static lanes: field_1A28, field_19C, m_bInAsynchronousUpdate,
m_bDisplayStale, dword_8CF6E0/E4 (mapped image-global pair), and the
stack-only v1 is never observable.  `this` IS g_pChitin's AND
g_pBaldurChitin's target (single-inheritance base at 0; exe globals
0x8CF6D8 / 0x8CF6DC), so one chitin blk serves this + both globals;
the planted vtable carries ONLY slots 0x90/0xa0 -- any other virtual
call on either side faults, which pins both sides' slot parity.

Stub table:
* CChitin::RegisterThread -- real both sides, receiver `this`.
* CChitin::GetIniFileName (vslot 0xa0) -- stubbed at the REAL fn
  address both sides (c427990 shape), returns a shared blk cell so the
  filename arg stays comparable; its member CString internals are
  accessor detail.
* CChitin::AsynchronousUpdate (vslot 0x90) -- same, 5 zero args
  (comparable), thiscall pop 20.
* kernel32 GetPrivateProfileIntA / GetCurrentThread /
  SetThreadPriority / ResetEvent / GetTickCount / SuspendThread /
  WaitForSingleObject / SleepEx -- exe IAT slot (stdcall pop n) vs ours
  code cdecl pop 0 (c4297c0 rule).

Plants: globals -> this; TUPS 30; dwPlatformId 2; field_1A28 0;
m_bAIStale/m_bInAsynchronousUpdate/m_bDisplayStale per set; handles
m_eventTimer 0xBEEF, m_hMainAIThread 0x1111, m_hMusicThread 0x3333;
pActiveEngine/m_pEngineProjector equal (proj=1) or 0x1000 apart (proj=0).
exe literals asserted live against ours' layout (CChitin.h pins most of
them with static_asserts already).

Expected verdicts: all five walks EQUAL -- same stub stream, same flip
write lanes, same member/static stores, no other writes on either side.
"""

import struct
from pathlib import Path

import lib_model

# exe side: frozen offsets (CChitin unless noted).  ours: asserted live.
NT_REL = 0xFA          # dwPlatformId
AI_REL = 0x188         # m_nAIPerSec
RND_REL = 0x194        # m_nRenderPerSec
F19C_REL = 0x19C       # field_19C
EVT_REL = 0x2F8        # m_eventTimer
MAI_REL = 0x384        # m_hMainAIThread
EXIT_REL = 0x388       # m_bExitMainAIThread
MUS_REL = 0x38C        # m_hMusicThread
PAE_REL = 0x3C4        # pActiveEngine
IAU_REL = 0x1912       # m_bInAsynchronousUpdate
AIS_REL = 0x1936       # m_bAIStale
DIS_REL = 0x193A       # m_bDisplayStale
F1A28_REL = 0x1A28     # field_1A28 (short)
PE_REL = 0x1C5C        # CBaldurChitin::m_pEngineProjector
TICK0 = 0x8CF6E0       # exe statics; ours = local statics $0/$1
TICK1 = 0x8CF6E4
TUPS = 0x8B9E48        # exe CChitin::TIMER_UPDATES_PER_SECOND

CASE = {
    'name': 'CBaldurChitin::MainAIThread',
    'short': 'MainAIThread',
    'exe': 0x4242B0,
    'ours': ('map', '?MainAIThread@CBaldurChitin@@UAEXPAX@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    # dword_8CF6E0/E4 are written by both sides at side-specific image
    # addresses, so they leave the write-seq at EQUAL(state); the honest
    # lane is this byte-watch of the final static values (machine.py
    # image_watch contract, c436f50/c430dc0 shape).
    'image': [
        {'name': 'MainAIThread dword_8CF6E0', 'orig': TICK0, 'size': 4,
         'ours': ('map', '?dword_8CF6E0@?1??MainAIThread@CBaldurChitin'
                  '@@UAEXPAX@Z@4IA')},
        {'name': 'MainAIThread dword_8CF6E4', 'orig': TICK1, 'size': 4,
         'ours': ('map', '?dword_8CF6E4@?1??MainAIThread@CBaldurChitin'
                  '@@UAEXPAX@Z@4IA')},
    ],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'tick0': TICK0,
        'tick0_ours': ('map',
                       '?dword_8CF6E0@?1??MainAIThread@CBaldurChitin'
                       '@@UAEXPAX@Z@4IA'),
        'tick1': TICK1,
        'tick1_ours': ('map',
                       '?dword_8CF6E4@?1??MainAIThread@CBaldurChitin'
                       '@@UAEXPAX@Z@4IA'),
        'tups': TUPS,
        'tups_ours': ('map', '?TIMER_UPDATES_PER_SECOND@CChitin@@2IA'),
        'rt': 0x78EBA0,
        'rt_ours': ('map', '?RegisterThread@CChitin@@QAEXXZ'),
        'ini': 0x422DE0,
        'ini_ours': ('map', '?GetIniFileName@CChitin@@UAEPBDXZ'),
        'au': 0x4237A0,
        'au_ours': ('map', '?AsynchronousUpdate@CChitin@@UAEXIIIII@Z'),
        'gppii': 0x847310,
        'gppii_ours': ('map', '?GetPrivateProfileIntA@@YAIPBD0H0@Z'),
        'gct': 0x8472F4,
        'gct_ours': ('map', '?GetCurrentThread@@YAPAXXZ'),
        'stp': 0x8472F8,
        'stp_ours': ('map', '?SetThreadPriority@@YAHPAXH@Z'),
        're': 0x8472FC,
        're_ours': ('map', '?ResetEvent@@YAHPAX@Z'),
        'gtc': 0x847300,
        'gtc_ours': ('map', '?GetTickCount@@YAIXZ'),
        'susp': 0x847304,
        'susp_ours': ('map', '?SuspendThread@@YAIPAX@Z'),
        'wait': 0x84731C,
        'wait_ours': ('map', '?WaitForSingleObject@@YAIPAXI@Z'),
        'wpps': 0x847308,
        'wpps_ours': ('map', '?WritePrivateProfileStringA@@YAHPBD000@Z'),
        **lib_model.extra('cstring'),
        'sleep': 0x84733C,
        'sleep_ours': ('map', '?SleepEx@@YAIIH@Z'),
        # ours-only freeze-watchdog hooks (platform/hang_watch.h)
        'hwbeat_ours': ('map', '?BeatAi@hang_watch@platform@@YAXXZ'),
        'hwstop_ours': ('map', '?StopAi@hang_watch@platform@@YAXXZ'),
        # ours-only: an extra frame never runs beside the update (render/smooth_motion.h)
        'smbegin_ours': ('map', '??0Update@smooth_motion@render@@QAE@XZ'),
        'smend_ours': ('map', '??1Update@smooth_motion@render@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        off = layout.our_offsets(pdb, 'CChitin')
        for nm, rel in [('m_bExitMainAIThread', EXIT_REL),
                        ('m_eventTimer', EVT_REL),
                        ('field_19C', F19C_REL),
                        ('pActiveEngine', PAE_REL),
                        ('m_bAIStale', AIS_REL),
                        ('dwPlatformId', NT_REL)]:
            assert off[nm][0] == rel, nm
        boff = layout.our_offsets(pdb, 'CBaldurChitin')
        assert boff['m_pEngineProjector'][0] == PE_REL

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    iniblk = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('userInfo', blk_alloc(4), 4, 'val')])
    m.set_arg('userInfo', 0, struct.pack('<I', 0x2211))

    # -- plants ------------------------------------------------------------
    vt = blk_alloc(0x100)
    m.uc.mem_write(this, struct.pack('<I', vt))
    m.uc.mem_write(vt + 0x90, struct.pack('<I', a('au')))
    m.uc.mem_write(vt + 0xA0, struct.pack('<I', a('ini')))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', this))
    m.uc.mem_write(a('gbaldur'), struct.pack('<I', this))
    m.uc.mem_write(a('tups'), struct.pack('<I', 30))
    m.uc.mem_write(this + NT_REL, struct.pack('<I', 2))
    m.uc.mem_write(this + F1A28_REL, struct.pack('<H', 0))
    m.uc.mem_write(this + AI_REL, struct.pack('<i', 40))
    m.uc.mem_write(this + RND_REL, struct.pack('<i', inp['rnd']))
    m.uc.mem_write(this + F19C_REL, struct.pack('<i', inp['f19c']))
    m.uc.mem_write(this + EVT_REL, struct.pack('<I', 0xBEEF))
    m.uc.mem_write(this + MAI_REL, struct.pack('<I', 0x1111))
    m.uc.mem_write(this + EXIT_REL, struct.pack('<I', inp['exit0']))
    m.uc.mem_write(this + MUS_REL, struct.pack('<I', 0x3333))
    m.uc.mem_write(this + AIS_REL, struct.pack('<I', inp['ais']))
    eng = this + 0x5050
    m.uc.mem_write(this + PAE_REL, struct.pack('<I', eng))
    m.uc.mem_write(this + PE_REL,
                   struct.pack('<I', eng if inp['proj'] else eng + 0x1000))

    # -- stubs -------------------------------------------------------------
    lib = lib_model.Lib(m, side, addrs)

    def write_ini(_m, args):
        return 1, [lib.chars(args[0]), lib.chars(args[1]), lib.chars(args[2]),
                   args[3] == iniblk]
    m.add_stub({'name': 'kernel32!WritePrivateProfileStringA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('wpps'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 4, 'pop': 16 if side == 'orig' else 0,
                'action': write_ini})
    def flips(spec_list):
        return [{'nth': n, 'addr': this + EXIT_REL}
                for n, w in inp.get(spec_list, ()) if w == 'exit']

    m.add_stub({'name': 'CChitin::RegisterThread', 'kind': 'code',
                'addr': a('rt'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin::GetIniFileName (vslot 0xa0)',
                'kind': 'code', 'addr': a('ini'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': iniblk}})
    m.add_stub({'name': 'CChitin::AsynchronousUpdate (vslot 0x90)',
                'kind': 'code', 'addr': a('au'), 'conv': 'thiscall',
                'nargs': 5, 'pop': 20,
                'default': {'ret': 0}})
    m.add_stub({'name': 'kernel32!GetPrivateProfileIntA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('gppii'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 4, 'pop': 16 if side == 'orig' else 0,
                'arg_cstr': [True, True, False, False],
                'rets': inp['ini_rets']})
    m.add_stub({'name': 'kernel32!GetCurrentThread',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('gct'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0x77}})
    m.add_stub({'name': 'kernel32!SetThreadPriority',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('stp'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'default': {'ret': 1}})
    m.add_stub({'name': 'kernel32!ResetEvent',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('re'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 1},
                'flips': flips('re_flips')})
    m.add_stub({'name': 'kernel32!GetTickCount',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('gtc'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 0, 'pop': 0, 'rets': inp['tick_rets']})
    m.add_stub({'name': 'kernel32!SuspendThread',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('susp'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'kernel32!WaitForSingleObject',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('wait'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'rets': inp['wait_rets']})
    m.add_stub({'name': 'kernel32!SleepEx',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('sleep'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'default': {'ret': 0}})
    if side == 'ours':
        for fn in ('hwbeat', 'hwstop'):
            m.add_stub({'name': 'platform::hang_watch ' + fn, 'kind': 'code',
                        'addr': addrs[fn + '_ours'], 'conv': 'cdecl',
                        'nargs': 0, 'pop': 0, 'inline_ok': True,
                        'default': {'ret': 0}})
        for fn in ('smbegin', 'smend'):
            m.add_stub({'name': 'render::smooth_motion::Update ' + fn, 'kind': 'code',
                        'addr': addrs[fn + '_ours'], 'conv': 'thiscall',
                        'nargs': 0, 'pop': 0, 'inline_ok': True,
                        'default': {'ret': 0}})
    return m


W = dict(exit0=0, proj=0, rnd=20, f19c=10, ais=0,
         ini_rets=[15, 1, 15], wait_rets=[0], tick_rets=[1000, 1100],
         re_flips=[])

SETS = {
    # priorities outside 0..2 and 15 are replaced by 15 and written back
    'bad-priority-high': dict(W, exit0=1, ini_rets=[3, 1, 16]),
    'bad-priority-negative': dict(W, exit0=1, ini_rets=[0xFFFFFFFF, 0, 0x80000000]),
    'low-priority': dict(W, exit0=1, ini_rets=[0, 1, 2]),
    # flag pre-planted: init section only, no loop body
    'exit-planted': dict(W, exit0=1),
    # one full else-arm iteration on the ramp branch (f19c 10->15,
    # SleepEx(15)); exit fires on ResetEvent#1
    'ramp-one-iter': dict(W, re_flips=[(1, 'exit')]),
    # decay branch (rnd<15, ai<=24): f19c 40->39->38, SleepEx each, two
    # iterations; exit fires on ResetEvent#2
    'decay-two-iters': dict(W, rnd=10, f19c=40, ais=1,
                            wait_rets=[0, 0], re_flips=[(2, 'exit')]),
    # the stub-ret FLIP: WAIT_ABANDONED (0x80) on the first wait ->
    # early return before any ResetEvent/GetTickCount/SleepEx
    'abandoned': dict(W, wait_rets=[0x80]),
    # projector arm: pActiveEngine == m_pEngineProjector, v1 wraps at 10
    # (wait + ResetEvent on the 11th), m_bAIStale==TRUE drives the
    # AsynchronousUpdate vslot-0x90 block every iteration
    'projector': dict(W, proj=1, ais=1, re_flips=[(1, 'exit')]),
}
