# Emulation case: 0x52D7F0 CProjectileExploding::OnArrival (exe) vs
# CProjectileExploding::OnArrival (ours, src/CProjectileBAM.cpp:1067).
#
# Exe listing (/tmp/t106e/52d7f0.asm, objdump -d --start-address=0x52D7F0
# --stop-address=0x52D9F0 on the vanilla exe):
#
#   52d7f0  sub esp,0x18; push ebx; push esi; mov esi,ecx
#   52d7f7  mov eax,[esi+0x7a]          ; m_callBackProjectile
#   52d7fd  cmp eax,ds:0x851878         ; CGameObjectArray::INVALID_INDEX
#   52d803  je 52d877                   ; -> tail sound block
#   52d809  mov eax,ds:0x8cf6dc         ; g_pBaldurChitin
#   52d80e  mov ecx,[eax+0x1c54]        ; -> CInfGame
#   52d814  xor ecx,ecx
#   52d816  mov cl,ds:0x851873          ; THREAD_ASYNCH (byte static)
#   52d81c  push 0xffffffff             ; INFINITE timeout
#   52d81e  lea edx,[esp+0xc]           ; &out (esp is 4 below frame here)
#   52d822  push edx
#   52d824  push ecx
#   52d825  push edx-> id actually re-loaded:
#   52d825  mov edx,[esi+0x7a] ; push edx  (id = m_callBackProjectile)
#   52d827  lea ecx,[eax+0x372c]        ; CGameObjectArray
#   52d82b  call 0x599c70               ; GetDeny(id, thread, &out, timeout)
#   52d830  cmp al,ds:0x851870          ; SHARED -> retry
#   52d836  je 52d802-ish (retry loop)
#   52d83c  cmp al,ds:0x851871          ; DENIED -> retry
#   52d843  jne 52d9e9                  ; not SUCCESS (0x85186c) -> bail, no sound
#   52d849  mov ecx,[esp+0x8]           ; &out
#   52d84c  mov eax,[ecx]
#   52d84f  call [eax+0x7c]             ; CProjectile::CallBack vcall
#   52d852  ... ReleaseDeny 0x59a010 (id, THREAD_ASYNCH, INFINITE), callee pops 12
#   52d877  mov ecx,[esi+0x166]         ; m_loopArrivalSound
#   52d87b  mov edx,[esi+0x15e]         ; m_arrivalSoundRef d0
#   52d87f  mov eax,[esi+0x162]         ; m_arrivalSoundRef d1
#   52d883  mov [esi+0x2a8],1           ; m_nState = 1
#   52d887  mov [esi+0x1de],0           ; field_1DE = FALSE
#   52d88d  lea ebx,[esi+0xee]          ; &m_sound (CSound)
#   52d891..b1  temp resref copies to [esp+0xc/0x10/0x14]; call 0x7aa910 Stop
#   52d8b6  push 0x8c5cf8               ; "" literal
#   52d8bb  lea ecx,[esp+0x14]          ; &temp (esp shifted 4 by the push)
#   52d8bf  call 0x78ab40               ; CResRef != ""  (empty -> bail 52d9e9)
#   52d8cc  mov ecx,[esp+0x10]          ; temp d0 vs [esi+0xfa] (m_sound+0xc)
#   52d8d4  push edi; lea edi,[esi+0xfa]
#   52d8e2  cmp edx,[edi+0x4]           ; d1 vs m_sound+0x10
#   52d8e5  je 52d9ab                   ; current == arrival -> skip the dance
#   52d8e7  mov eax,[esi+0xf6]          ; m_sound+8: pending CRes handle
#   52d8ed  je 52d91d                   ; none -> no release
#   52d8ef  push 0x8c5cf8; call 0x78ab40  ; old resref != "" (second cmp1)
#   52d908  mov eax,[esi+0xf2]          ; m_sound+4: async flag
#   52d918  call 0x77e370               ; release pending handle
#   52d91d  push 0x8c5cf8; lea ecx,[esp+0x18]; call 0x78abb0   ; cmp2
#   52d92d  je 52d94c                   ; ret == 0 -> REQUEST path
#   52d92f..952                     ; assign path: [esi+0xf6]=0, call 0x78ad40
#   52d94c  mov edx,ds:0x8cf6d8         ; g_pChitin
#   52d95a  lea ecx,[edx+0x542]         ; CResourceManager receiver
#   52d968  call 0x786df0               ; RequestRes(&temp, 4, 1)
#   52d983  (ret != 0) mov [esi+0xf6],eax; mov [esi+0xf2],1;
#           call 0x77e610 (receiver = handle); call 0x78ac30
#   52d96a  (ret == 0) mov [esi+0xf6],0; call 0x78ad40
#   52d9ab  mov eax,[esp+0x10]          ; loop copy (esp = frame-4 on all paths)
#   52d9b1  pop edi
#   52d9af  je 52d9bd                   ; loop-gated
#   52d9b5  call 0x7aa690               ; CSound::SetLoopingFlag(1)
#   52d9bd  push 1; call 0x7a8f60       ; CSound::SetFireForget(1) - unconditional
#   52d9c6  push [esi+0xea]; push 0xf; call 0x7aa4b0   ; SetChannel(15, m_pArea)
#   52d9d6  push 0; push 0; push [esi+0xa]; push [esi+0x6]
#   52d9de  call 0x7a9db0               ; CSound::Play(x, y, 0, 0)
#   52d9e3  jmp 52d9e9; pop esi; pop ebx; add esp,0x18; ret
#
# Ours runs the same flow with the exe's inlined request-dance + inlined
# compare helpers replaced by the real out-of-line callees ours' compiler
# kept: CResHelper<CResWave,4>::SetResRef (inside PlaySound, stubbed) and
# the real leaf ??9CResRef@@QBEHPBD@Z (left unstubbed: 8-iteration
# case-insensitive compare against the "" literal, deterministic from the
# seeded CResRef bytes on both sides).  The exe-side compare/dance helpers
# are exe literals scripted with 'rets'; each has a ('map?', junk) ours
# side that resolves to None so nothing is hooked there.  All dance rows
# are inline_ok on both sides.
#
# The stubbed SetResRef mirrors the exe dance's state effects on the
# CSound (store_this planter): current == arrival -> exe early-joins and
# writes nothing; assign/request-fail -> pres = 0 (52d93b / 52d96a);
# request success -> pres = handle, flag = 1 (52d983 mov [esi+0xf6],eax /
# 52d987 mov [esi+0xf2],1).  The stores are computed per set from the same
# seeded bytes that steer the exe's branches.

import struct
from pathlib import Path

EXE_ONARRIVAL = 0x52D7F0

# exe this-offset literals (CProjectile / CProjectileBAM resolutions)
EXE_THIS_M_POS = 0x6                 # 52d9da mov edx,[esi+0x6]
EXE_THIS_M_PAREA = 0xEA              # 52d9c8 push [esi+0xea]
EXE_THIS_M_SOUND = 0xEE              # 52d88d lea ebx,[esi+0xee]
EXE_THIS_M_CALLBACK = 0x7A           # 52d7fa mov edx,[esi+0x7a]
EXE_THIS_M_NSTATE = 0x2A8            # 52d883 mov [esi+0x2a8],1
EXE_THIS_FIELD_1DE = 0x1DE           # 52d887 mov [esi+0x1de],0
EXE_THIS_M_ARRIVALSOUNDREF = 0x15E   # 52d87b mov edx,[esi+0x15e]
EXE_THIS_M_LOOPARRIVALSOUND = 0x166  # 52d877 mov ecx,[esi+0x166]

# CSound internals the exe dance reads directly, relative to m_sound
EXE_SOUND_FLAG = 0x4                 # 52d908 [esi+0xf2]
EXE_SOUND_PRES = 0x8                 # 52d8e7 [esi+0xf6]
EXE_SOUND_CURREF = 0xC               # 52d8cc [esi+0xfa], 52d8e2 [edi+4]
# ours' PlaySound calls the real SetResRef with ECX = this+0x108, i.e.
# m_sound+4 (ours' call site: thunk 0x41e7db -> 0x4da110; confirmed by the
# emulated write log: ECX+8 lands at ours this+0x110).  store_this writes
# go through ECX, so subtract that delta to hit the CSound fields the exe
# dance writes.
OURS_SETRESREF_RECV_DELTA = 4

V_CALLBACK = 0x180                   # CallBack vcall slot: [eax+0x7c] both sides

CASE = {
    'name': 'CProjectileExploding::OnArrival',
    'short': 'OnArrival',
    'exe': EXE_ONARRIVAL,
    'ours': ('map', 'CProjectileExploding::OnArrival'),
    'convention': 'thiscall',
    'this_class': 'CProjectileExploding',
    'this_size': 0x4B2,
    'members': ('m_pos', 'm_id', 'm_pArea', 'm_sound', 'm_callBackProjectile',
                'm_nState', 'field_1DE', 'm_arrivalSoundRef',
                'm_loopArrivalSound'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'getdeny_orig': 0x599C70,
        'getdeny_ours': ('map',
                         '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releasedeny_orig': 0x59A010,
        'releasedeny_ours': ('map',
                             '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'stop_orig': 0x7AA910,
        'stop_ours': ('map', '?Stop@CSound@@QAEHXZ'),
        'slf_orig': 0x7AA690,
        'slf_ours': ('map', '?SetLoopingFlag@CSound@@QAEHH@Z'),
        'sff_orig': 0x7A8F60,
        'sff_ours': ('map', '?SetFireForget@CSound@@QAEHH@Z'),
        'setchan_orig': 0x7AA4B0,
        'setchan_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play_orig': 0x7A9DB0,
        'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        # ours' PlaySound calls the real template SetResRef; the exe
        # inlines the whole request dance instead (skipped ours side)
        'setresref_orig': ('map?', 'nope_setresref_orig'),
        'setresref_ours': ('map',
                           '?SetResRef@?$CResHelper@VCResWave@@$03@@'
                           'QAEXABVCResRef@@HH@Z'),
        # second global for the RequestRes receiver: exe g_pChitin
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'chitin2_orig': 0x8CF6D8,
        'chitin2_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        # exe-only compare + request dance (inline_ok, ours side skipped)
        'cmp1_orig': 0x78AB40,
        'cmp1_ours': ('map?', 'nope_cmp1_orig'),
        'cmp2_orig': 0x78ABB0,
        'cmp2_ours': ('map?', 'nope_cmp2_orig'),
        'release_orig': 0x77E370,
        'release_ours': ('map?', 'nope_release_orig'),
        'assign_orig': 0x78AD40,
        'assign_ours': ('map?', 'nope_assign_orig'),
        'reqres_orig': 0x786DF0,
        'reqres_ours': ('map?', 'nope_reqres_orig'),
        'resopen_orig': 0x77E610,
        'resopen_ours': ('map?', 'nope_resopen_orig'),
        'resadd_orig': 0x78AC30,
        'resadd_ours': ('map?', 'nope_resadd_orig'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import g2
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    g2.AUX_PTR[0] = g2.AUX_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    off = ctx['off'][side]
    if side == 'orig':
        # the exe listing literals pin the CProjectile/CProjectileBAM
        # resolutions (m_pArea is shadowed in CGameObject tables)
        assert off['m_pos'] == EXE_THIS_M_POS, hex(off['m_pos'])
        assert off['m_pArea'] == EXE_THIS_M_PAREA, hex(off['m_pArea'])
        assert off['m_sound'] == EXE_THIS_M_SOUND, hex(off['m_sound'])
        assert off['m_callBackProjectile'] == EXE_THIS_M_CALLBACK, \
            hex(off['m_callBackProjectile'])
        assert off['m_nState'] == EXE_THIS_M_NSTATE, hex(off['m_nState'])
        assert off['field_1DE'] == EXE_THIS_FIELD_1DE, hex(off['field_1DE'])
        assert off['m_arrivalSoundRef'] == EXE_THIS_M_ARRIVALSOUNDREF, \
            hex(off['m_arrivalSoundRef'])
        assert off['m_loopArrivalSound'] == EXE_THIS_M_LOOPARRIVALSOUND, \
            hex(off['m_loopArrivalSound'])

    # --- blobs (inp-independent order -> identical addresses both sides) ---
    area = blk_alloc(0x40)
    # CallBack target: the deny out-param hands back this object; its fake
    # vtable carries the vcall slot both sides use ([eax+0x7c] exe 52d84f,
    # ours call [eax+0x7c])
    cbobj = blk_alloc(0x40)
    cbvt = blk_alloc(0x100)
    game = g2.aux_alloc(g2.GAME_SZ)
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    m.uc.mem_write(cbvt + 0x7C, struct.pack('<I', STUB_PAGE + V_CALLBACK))
    m.uc.mem_write(cbobj, struct.pack('<I', cbvt))

    sres = (inp['sres0'], inp['sres1'])
    cur = (inp['cur0'], inp['cur1'])
    m.set_this(off['m_id'], struct.pack('<I', inp['mid'] & 0xFFFFFFFF))
    m.set_this(off['m_pos'], struct.pack('<ii', inp['px'], inp['py']))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    m.set_this(off['m_nState'], struct.pack('<i', 0))
    m.set_this(off['field_1DE'], struct.pack('<I', 0))
    m.set_this(off['m_callBackProjectile'],
               struct.pack('<I', inp['cbid'] & 0xFFFFFFFF))
    m.set_this(off['m_arrivalSoundRef'], struct.pack('<II', *sres))
    m.set_this(off['m_loopArrivalSound'],
               struct.pack('<I', inp['loop']))
    # CRes internals inside m_sound the exe dance reads directly
    m.set_this(off['m_sound'] + EXE_SOUND_FLAG,
               struct.pack('<I', inp['snd_flag']))
    m.set_this(off['m_sound'] + EXE_SOUND_PRES,
               struct.pack('<I', inp['snd_pres']))
    m.set_this(off['m_sound'] + EXE_SOUND_CURREF, struct.pack('<II', *cur))

    # G2 seam: chitin -> game -> CGameObjectArray (dual-planted; ours'
    # offsets resolved live from the build PDB)
    if side == 'ours':
        offs = g2.ours_g2_offsets(Path(pe.path).with_suffix('.pdb'))
    else:
        offs = None
    g2.plant_g2(m, side, addrs, game, chitin, inp, offs)
    # RequestRes receiver is g_pChitin+0x542 (52d94c/52d95a): plant the
    # CChitin static with the same blob (harness only writes g_pBaldurChitin)
    m.uc.mem_write(addrs['chitin2_' + side],
                   struct.pack('<I', chitin))

    # --- stubs ---
    # deny pair: threadNum byte (exe zero-extends cl from 0x851873; ours
    # loads cl with dirty upper bits) -> 0xFF; &out is a per-side stack
    # temp -> block-base width, same packing rule as c52dd60's &buf
    gd = list(inp['gd'])
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': gd,
                'rets_writes': [[(2, [cbobj])] for _ in gd]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0xFF, None]})
    # CProjectile::CallBack through the planted vtable slot (+0x7c both
    # sides); receiver is cbobj on both sides (same planted value)
    m.add_stub({'name': 'CProjectile::CallBack', 'kind': 'code',
                'addr': STUB_PAGE + V_CALLBACK, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    m.add_stub({'name': 'CSound::Stop', 'kind': 'code',
                'addr': addrs['stop_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [0]})          # &m_sound per-side drift
    m.add_stub({'name': 'CSound::SetLoopingFlag', 'kind': 'code',
                'addr': addrs['slf_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None]})
    m.add_stub({'name': 'CSound::SetFireForget', 'kind': 'code',
                'addr': addrs['sff_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None]})
    m.add_stub({'name': 'CSound::SetChannel', 'kind': 'code',
                'addr': addrs['setchan_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [0, None, None]})
    m.add_stub({'name': 'CSound::Play', 'kind': 'code',
                'addr': addrs['play_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, None, None, None]})
    # ours-only: PlaySound's real CResHelper<CResWave,4>::SetResRef --
    # the exe inlines the dance below instead; stub so neither side logs
    # its copy (the exe row does not exist, the ours row is inline_ok).
    # store_this plants the CSound fields the exe dance writes directly,
    # so final state matches in every arm (see header comment).
    if addrs['setresref_' + side] is not None:
        cur_same = (inp['cur0'], inp['cur1']) == (inp['sres0'], inp['sres1'])
        d = OURS_SETRESREF_RECV_DELTA
        if cur_same:
            stores = []                     # exe early-joins: no writes
        elif inp['cmp2']:
            stores = [(EXE_SOUND_PRES - d, 4, 0)]           # assign: pres = 0
        elif inp['reqres']:
            stores = [(EXE_SOUND_PRES - d, 4, inp['reqres'] & 0xFFFFFFFF),
                      (EXE_SOUND_FLAG - d, 4, 1)]           # request ok
        else:
            stores = [(EXE_SOUND_PRES - d, 4, 0)]           # request fail
        m.add_stub({'name': 'CResHelper<CResWave,4>::SetResRef',
                    'kind': 'code', 'addr': addrs['setresref_' + side],
                    'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                    'arg_masks': [0, None, None, None],
                    'action': 'store_this', 'stores': stores,
                    'inline_ok': True})
    # exe-only compare + request dance.  cmp1 rets: arrival-vs-"" first,
    # then pending-vs-"" when the dance releases (scripted off the same
    # seeded bytes ours' real ??9 compare sees); cmp2 ret 0 -> request
    # path, nonzero -> assign path (52d92d je 52d94c)
    if addrs['cmp1_' + side] is not None:
        r1 = 1 if (inp['sres0'] or inp['sres1']) else 0
        r2 = 1 if (inp['cur0'] or inp['cur1']) else 0
        m.add_stub({'name': 'CResRef::operator!=(literal) arrival',
                    'kind': 'code', 'addr': addrs['cmp1_' + side],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [None, None],
                    'rets': [r1, r2], 'inline_ok': True})
    if addrs['cmp2_' + side] is not None:
        m.add_stub({'name': 'CResRef::operator!=(literal) pending',
                    'kind': 'code', 'addr': addrs['cmp2_' + side],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [None, None],
                    'rets': [inp['cmp2']], 'inline_ok': True})
    if addrs['release_' + side] is not None:
        m.add_stub({'name': 'CResourceManager::ReleaseHandle',
                    'kind': 'code', 'addr': addrs['release_' + side],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {}, 'inline_ok': True})
    if addrs['assign_' + side] is not None:
        m.add_stub({'name': 'CResRef::operator=(literal)',
                    'kind': 'code', 'addr': addrs['assign_' + side],
                    'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                    'default': {}, 'inline_ok': True})
    if addrs['reqres_' + side] is not None:
        m.add_stub({'name': 'CResourceManager::RequestRes',
                    'kind': 'code', 'addr': addrs['reqres_' + side],
                    'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                    'arg_masks': [0, None, None, None],
                    'rets': [inp['reqres']], 'inline_ok': True})
    if addrs['resopen_' + side] is not None:
        m.add_stub({'name': 'CRes::OpenHandle',
                    'kind': 'code', 'addr': addrs['resopen_' + side],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {}, 'inline_ok': True})
    if addrs['resadd_' + side] is not None:
        m.add_stub({'name': 'CResourceManager::AddResRef',
                    'kind': 'code', 'addr': addrs['resadd_' + side],
                    'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                    'default': {}, 'inline_ok': True})
    return m


W = dict(
    mid=0xBEEF, px=24, py=56,
    cbid=0xFFFFFFFF,              # INVALID_INDEX: guard skips the deny block
    loop=1,                       # SetLoopingFlag fires
    sres0=0x646E6F53, sres1=0x57564131,   # non-empty arrival resref
    cur0=0x646E6F53, cur1=0x57564131,     # current == arrival: no dance
    snd_flag=0, snd_pres=0,
    gd=[0],                       # GetDeny rets (valid-cbid sets override)
    cmp2=1,                       # nonzero -> assign path
    reqres=0x8D000000,
    tstop=0, tcast=0,
)

SETS = {
    'empty-sound-bail': dict(W, sres0=0, sres1=0, loop=1),
    'loop1-tail': dict(W),
    'loop0-tail': dict(W, loop=0),
    'gd-success': dict(W, cbid=0x1234, gd=[0]),
    'gd-retry-shared': dict(W, cbid=0x5678, gd=[4, 0]),
    'gd-retry-denied': dict(W, cbid=0x9ABC, gd=[4, 5, 0]),
    'gd-fail': dict(W, cbid=0xDEF0, gd=[4, 0x99]),
    'dance-assign': dict(W, cur0=0x11223344, cur1=0x55667788),
    'dance-req-ok': dict(W, cur0=0x11223344, cur1=0x55667788,
                         cmp2=0, reqres=0x8D000001),
    'dance-req-fail': dict(W, cur0=0x11223344, cur1=0x55667788,
                           cmp2=0, reqres=0),
    'dance-release': dict(W, cur0=0x11223344, cur1=0x55667788,
                          snd_flag=1, snd_pres=0x8D001234,
                          cmp2=0, reqres=0x8D000002),
    'dance-flag-nopres': dict(W, cur0=0x11223344, cur1=0x55667788,
                              snd_flag=1, snd_pres=0),
    'dance-cur-empty': dict(W, cur0=0, cur1=0,
                            cmp2=0, reqres=0x8D000003),
}
