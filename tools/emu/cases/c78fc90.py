"""Differential emu case: CChitin::DestroyServices (exe 0x78FC90).

Tear-down, in order: delete cImm.field_13C (CVidMosaic*) when non-NULL
-- exe 0x7b0b20 dtor + 0x7fc984 operator delete, then an UNCONDITIONAL
NULL store to the field (0x78fc95..0x78fcb5: the exe inlined
CImm::CleanUp; ours calls the real CImm::CleanUp, which does the same
delete-then-null -- the null store is compared via member cImm's bytes).
Then four identical thread-drain blocks (exe 0x78fcbf..0x78fcf4 for
RS; 0x37c/0x380/0x388/0x390 for Message/MainAI/Music): set m_bExitX = 1
BEFORE the handle NULL-test (so the flag is stored even when the
handle is NULL), skip when the handle is NULL, else r = ResumeThread(h):
r == -1 -> GetLastError and done; r <= 1 (unsigned, after the -1 test)
-> silent exit; else loop ResumeThread until it returns -1 (-> Get-
LastError) or <= 1 (-> silent).  The loop tail `cmp eax,-1; jne 0x78fcdc`
re-enters the <=1 EXIT TEST (0x78fcdc), not the loop head -- so <= 1
exits WITHOUT GetLastError, exactly ours' `do { r = ResumeThread; if
(r == -1) { GetLastError(); break; } } while (r > 1)`.  Then
field_142 = 0, CSoundMixer::CleanUp on this+0x3c8 (exe 0x7ab1e0),
CVideo::CleanUp on this+0x7ea (exe 0x795230), CVideo release (exe
0x7950a0 = the CVideo dtor whose body is ReleaseResources; ours calls
?ReleaseResources@CVideo@@QAEXXZ directly -- same call count, same
this), then CloseHandle over m_hThreadHandles[0 .. m_nThreads) with
the count read as a WORD and the index truncated to 16 bits
(0x78fd9d..0x78fdfd).

Sets: happy (all handles live, first ResumeThread returns 1 -> one
call per block, no GetLastError, 2 CloseHandles); first call -1 ->
GetLastError per block; drain 5,3,2,-1 -> four calls + GetLastError
per block; mid-loop 5,1 -> the <=1 silent exit (two calls, NO
GetLastError per block -- pins the exit-test-vs-GetLastError shape);
all handles NULL (flags still set, no ResumeThread/GetLastError);
m_nThreads 0 (no CloseHandles); field_13C non-NULL (the delete arm);
m_nThreads 4 with 2,0 sequences (loop again then silent exit).

Disclosed stubs, none stepped around:
- ResumeThread/GetLastError/CloseHandle are IAT calls on the exe side
  and ours' cdecl win32 wrappers (map-named, kind 'code', caller-
  cleans) on ours.  ResumeThread hands out a scripted per-call return
  sequence ('rets', shared across the four blocks in call order,
  exhausting to 0); the HANDLE argument is compared unmasked so a
  wrong field or order would surface.  GetLastError takes no args and
  returns 0 -- its PRESENCE in the call record is the drain-shape
  observable (exe 0x78fcee etc.).  CloseHandle returns 1, arg = the
  m_hThreadHandles fixture.
- CVidMosaic dtor / operator delete (exe 0x7b0b20 thiscall pop 0,
  0x7fc984 cdecl pop 0; ours map ?1CVidMosaic@@QAE@XZ and ??3@YAXPAX@Z,
  the c4051f0 pattern): the pointer argument is compared; no 'free'
  action -- the mosaic fixture is never dereferenced.
- CSoundMixer::CleanUp / CVideo::CleanUp / CVideo release: stubbed ret 0
  on BOTH sides (their own bodies have separate evidence; this case
  pins that DestroyServices calls them on the right `this` in the
  right order -- thiscall ecx is recorded and compared).
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (0x78FC90 listing /tmp/t110/exe78fc90.txt)
EXE_F13C_OFF = 0x2E4      # cImm.field_13C (cImm at 0x1a8 + 0x13c)
EXE_HANDLES = (0x378, 0x380, 0x384, 0x38C)
EXE_FLAGS = (0x374, 0x37C, 0x388, 0x390)
EXE_SND_OFF = 0x3C8       # cSoundMixer
EXE_VID_OFF = 0x7EA       # cVideo
EXE_THPTR_OFF = 0x19FE    # m_hThreadHandles[CHITIN_MAX_THREADS]
EXE_NTHREADS_OFF = 0x1A26  # m_nThreads (word)
EXE_VIDMOS_DTOR = 0x7B0B20   # CVidMosaic::~CVidMosaic (exe, thiscall pop 0)
EXE_OP_DELETE = 0x7FC984     # operator delete (exe, cdecl pop 0)
EXE_SND_CLEANUP = 0x7AB1E0   # CSoundMixer::CleanUp
EXE_VID_CLEANUP = 0x795230   # CVideo::CleanUp
EXE_VID_RELEASE = 0x7950A0   # CVideo dtor (body = ReleaseResources)
RT_IAT = 0x847100            # KERNEL32 ResumeThread
GLE_IAT = 0x847284           # KERNEL32 GetLastError
CH_IAT = 0x847320            # KERNEL32 CloseHandle
H_F = (0x5F10001, 0x5F10002, 0x5F10003, 0x5F10004)   # drain-handle fixtures
TH_F = 0x5F20001             # m_hThreadHandles[i] fixture base
MOS_F = 0x5F30001            # cImm.field_13C fixture

CASE = {
    'name': 'CChitin::DestroyServices',
    'short': 'DestroyServices: delete cImm.field_13C (CVidMosaic) + '
             'unconditional NULL store, four thread-drain blocks '
             '(flag BEFORE the NULL test; ResumeThread: -1 -> '
             'GetLastError, <=1 -> silent exit, else loop), '
             'field_142 = 0, CSoundMixer::CleanUp, CVideo::CleanUp + '
             'release, CloseHandle over m_hThreadHandles[0..m_nThreads)',
    'exe': 0x78FC90,
    'ours': ('map', '?DestroyServices@CChitin@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x2000,
    'members': ('field_142', 'm_bExitRSThread', 'm_hRSThread',
                'm_bExitMessageThread', 'm_hMessageThread',
                'm_hMainAIThread', 'm_bExitMainAIThread',
                'm_hMusicThread', 'm_bExitMusicThread',
                'cImm', 'm_hThreadHandles', 'm_nThreads'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'rt_orig': RT_IAT,
        'rt_ours': ('map', '?ResumeThread@@YAIPAX@Z'),
        'gle_orig': GLE_IAT,
        'gle_ours': ('map', '?GetLastError@@YAIXZ'),
        'ch_orig': CH_IAT,
        'ch_ours': ('map', '?CloseHandle@@YAHPAX@Z'),
        'mos_dtor_orig': EXE_VIDMOS_DTOR,
        'mos_dtor_ours': ('map', '??1CVidMosaic@@QAE@XZ'),
        'del_orig': EXE_OP_DELETE,
        'del_ours': ('map', '??3@YAXPAX@Z'),
        'snd_orig': EXE_SND_CLEANUP,
        'snd_ours': ('map', '?CleanUp@CSoundMixer@@QAEXXZ'),
        'vcu_orig': EXE_VID_CLEANUP,
        'vcu_ours': ('map', '?CleanUp@CVideo@@QAEXXZ'),
        'vrl_orig': EXE_VID_RELEASE,
        'vrl_ours': ('map', '?ReleaseResources@CVideo@@QAEXXZ'),
    },
}

# StopMusicThread, ours only: the flag is set under the mixer's lock and the
# thread is waited for.
CASE.setdefault('extra', {}).update({
    'own0_ours': ('map', '?TryEnterCriticalSection@@YAHPAUCRITICAL_SECTION@@@Z'),
    'own1_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'own2_ours': ('map', '?WaitForSingleObject@@YAIPAXI@Z'),
})
_OWN = (('TryEnterCriticalSection', 'own0_ours', 1, 1),
        ('LeaveCriticalSection', 'own1_ours', 1, 0),
        ('WaitForSingleObject', 'own2_ours', 2, 0),)

W = dict(h=[1, 1, 1, 1], rt=[1] * 4, nt=2, f13c=0)
SETS = {
    's1-happy':            dict(W),
    's2-minus-one':        dict(W, rt=[-1] * 4),   # -1 -> GetLastError/block
    's3-drain-532-1':      dict(W, rt=[5, 3, 2, -1] * 4),  # loop then GL
    's4-midloop-one':      dict(W, rt=[5, 1] * 4),  # <=1 SILENT exit/block
    's5-handles-null':     dict(W, h=[0] * 4, rt=[]),  # flags set, no calls
    's6-nthreads-zero':    dict(W, nt=0, rt=[1] * 4),  # no CloseHandles
    's7-mosaic-delete':    dict(W, f13c=1),        # dtor + operator delete arm
    's8-four-threads':     dict(W, nt=4, rt=[2, 0] * 4),  # loop then silent
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # planted reads: exe offsets are frozen listing literals; ours resolve
    # live from the build PDB (names per src/CChitin.h)
    if side == 'orig':
        f13c, nthreads, thptr = EXE_F13C_OFF, EXE_NTHREADS_OFF, EXE_THPTR_OFF
        handles, flags = EXE_HANDLES, EXE_FLAGS
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CChitin')
        f13c = layout.nested_offset(pdb, 'CChitin', ('cImm', 'field_13C'))
        nthreads = ch['m_nThreads'][0]
        thptr = ch['m_hThreadHandles'][0]
        handles = tuple(ch[n][0] for n in
                        ('m_hRSThread', 'm_hMessageThread',
                         'm_hMainAIThread', 'm_hMusicThread'))
        flags = tuple(ch[n][0] for n in
                      ('m_bExitRSThread', 'm_bExitMessageThread',
                       'm_bExitMainAIThread', 'm_bExitMusicThread'))

    for i in range(4):
        m.uc.mem_write(this + handles[i],
                       pack('<I', H_F[i] if inp['h'][i] else 0))
        m.uc.mem_write(this + flags[i], pack('<I', 0))
    m.uc.mem_write(this + f13c,
                   pack('<I', MOS_F if inp['f13c'] else 0))
    m.uc.mem_write(this + nthreads, pack('<H', inp['nt']))
    for i in range(inp['nt']):
        m.uc.mem_write(this + thptr + 4 * i, pack('<I', TH_F + i))

    # ---- exe/ours paired stubs, identical NAME per side ----
    # ResumeThread: scripted per-call returns ('rets' exhausts to 0), the
    # handle arg compared unmasked
    m.add_stub({'name': 'ResumeThread',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['rt_' + side], 'conv': 'stdcall',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'rets': list(inp['rt'])})
    # GetLastError: NO args (real KERNEL32 stdcall pops only the
    # retaddr) -- pop 4 here ate 4 bytes of the exe's frame and the
    # final `ret` of DestroyServices jumped to 0 (FETCH at eip=0x0
    # after all 13 calls).  Its PRESENCE per block is the drain-shape
    # observable
    m.add_stub({'name': 'GetLastError',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['gle_' + side], 'conv': 'stdcall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CloseHandle',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['ch_' + side], 'conv': 'stdcall',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 1}})
    m.add_stub({'name': 'CVidMosaic dtor', 'kind': 'code',
                'addr': addrs['mos_dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # pointer arg compared; no 'free' action (fixture never dereferenced)
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': 0}})
    # callee bodies have their own evidence; this case pins the call
    # order + `this` (ecx recorded) -- stubbed ret 0 on both sides
    m.add_stub({'name': 'CSoundMixer::CleanUp', 'kind': 'code',
                'addr': addrs['snd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVideo::CleanUp', 'kind': 'code',
                'addr': addrs['vcu_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # exe 0x7950a0 is the CVideo DTOR whose body is ReleaseResources
    # (src/CVideo.cpp note); ours calls ReleaseResources directly --
    # same count, same this
    m.add_stub({'name': 'CVideo::ReleaseResources', 'kind': 'code',
                'addr': addrs['vrl_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    if side == 'ours':
        for name, key, nargs, ret in _OWN:
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'cdecl', 'nargs': nargs, 'pop': 0,
                        'inline_ok': True, 'default': {'ret': ret}})
    return m
