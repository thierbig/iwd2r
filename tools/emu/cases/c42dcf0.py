"""
0x42DCF0 CBaldurMessage::BroadcastUpdateCharacterSlot -- differential case.

void BroadcastUpdateCharacterSlot(BYTE bAll, int nSlot, BYTE bProgress)
(thiscall, ret 0xC both sides).

Semantics (exe-verified in /tmp/t97n/42dcf0-orig.asm; ours 0x674380):
- guard: CChitin::m_bConnectionEstablished (chit+0x1032, read INLINE on both
  sides) == 0 -> straight exit, no calls.
- slot normalization: bAll == 1 -> slots 0..5, else single slot nSlot.
- per slot i: party character id at game+m_characters+i*4 (exe +0x3816 /
  OURS +0x37E8 -- divergence family, planted BOTH offsets); i >= 6 ->
  INVALID_INDEX (-1) from the static.
- CGameObjectArray::GetDeny(id, THREAD_ASYNCH, &out, INFINITE) -- receiver
  game+0x372C both; retry loop on SHARED(4)/DENIED(5), exit on anything else.
- success (ret SUCCESS 0): bLocal = provider==0 ? TRUE : (m_idLocalPlayer ==
  *(sprite+PID)); stores *(sprite+0x7292)=1 and *(sprite+0x562C)=1 (exe) /
  *(sprite+0x69A4)=1 and *(sprite+0x4D2C)=1 (OURS -- divergence family);
  ReleaseDeny(id, 0).
- if (bLocal || m_bIsHost==1): bSent = TRUE; if (bProgress && provider !=
  SERV_PROV_NULL): *(chit+0x1980)=0x4D03, *(chit+0x197F)=1.
- tally runs OUTSIDE the success block: bProgress -> *(chit+0x1976) += 500000
  (exe loads the constant from dword 0x8518A8, ours compiles the literal
  0x7A120 -- same value, asserted live).
- if (bSent && bProgress): *(chit+0x197F)=0 + CCacheStatus::InvalidateScreen()
  (receiver baldur+0x1D52 exe / baldur+0x1DA8 OURS -- divergence family;
  receiver masked, FIRING recorded).
- exe-only marshal (ADR-0002, not ported): per-iteration CString("")
  ctor 0x7FCC88 + FUN_0042E1B0(temp, slot, 1) + dtor 0x7FCC1A, plus an exit
  dtor -- all inline_ok exe-side; ours' sUnused CString ctor/dtor inline_ok
  ours-side (c439fb0 "~CString on BOTH sides" precedent).

Fixture notes:
- Known struct-offset divergence family (CInfGame::m_characters, CGameSprite
  PID/store dwords, CCacheStatus receiver): planted/derived per side, NOT a
  source bug; ours' source matches its own disassembly. The sprite flag
  stores therefore land at DIFFERENT addresses per side -- they go into the
  EXEMPT 'other' region at 0x13000000 (c43a5c0 `long` / c578ab0 precedent):
  unwatched by design, the success path itself is proven by the recorded
  GetDeny/ReleaseDeny/InvalidateScreen streams and the chit writes. The block
  area (32KB, capped at SENT['anim']) cannot hold sprite (~0x72A0) plus the
  0x3840 game blob alongside baldur/chit.
- GetDeny stub masks: threadNum masked (ours pushes `mov cl,[static]` with
  stale ecx upper bits, exe zero-extends -- c43dd20 precedent); ppObject
  masked (exe &stack local [esp+0x34], ours the reused arg2 home
  [ebp+0xc]); id / timeout / receiver compared. The stub injects the sprite
  through the &ppObject slot ('writes' uses stack-arg indexing).
- LIVE asserts: exe enum bytes 0x85186C/70/71/73 == 0/4/5/0, ours'
  ?SUCCESS/?SHARED/?DENIED/?THREAD_ASYNCH@CGameObjectArray@@2EB likewise;
  exe tally dword 0x8518A8 == 500000; ours' INVALID_INDEX == -1,
  SERV_PROV_NULL == 0; layout.our_offsets CBaldurChitin::m_pObjectGame
  == +0x1C54.
- 'returns': 'void' -> EAX not compared (c405e00 precedent).

Sets: all6 (6 iterations, tally off), single, slot6 (INVALID_INDEX arg),
retry-shared [4,0], retry-denied [5,0], deny-fail [3] (no ReleaseDeny, tally
still runs, no sent/invalidate), closed (guard off, empty stream), progress
(provider!=0 + PID match, bProgress: waiting-reason write + tally + final
reset + InvalidateScreen), progress-host (PID mismatch, host gate instead),
sent-nowait (bSent via bLocal but provider==NULL so the waiting-reason write
is skipped; tally + final reset + InvalidateScreen still fire).

Expected verdict: EQUAL per set (no copy-granularity lane, no image watches;
chit write events are identical dwords/bytes at identical offsets).
"""

import struct

EXE_BROADCAST = 0x42DCF0
EXE_GETDENY = 0x599C70
EXE_RELEASE = 0x59A010
EXE_INVAL = 0x4406A0
EXE_MARSHAL = 0x42E1B0        # exe-only marshal (ADR-0002)
EXE_CSTR_CTOR = 0x7FCC88      # CString::CString(LPCSTR)
EXE_CSTR_DTOR = 0x7FCC1A
EXE_SUCCESS = 0x85186C        # byte 0
EXE_SHARED = 0x851870         # byte 4
EXE_DENIED = 0x851871         # byte 5
EXE_ASYNCH = 0x851873         # byte 0
EXE_TALLY = 0x8518A8          # dword 500000
EXE_G_CHITIN = 0x8CF6D8
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_ARR_REL = 0x372C          # CInfGame -> CGameObjectArray (both sides)

# divergence family (exe vs ours, from the two disassemblies)
EXE_CHARR = 0x3816            # CInfGame::m_characters
OURS_CHARR = 0x37E8
EXE_SPR_PID = 0x62            # CGameSprite::m_remotePlayerID
OURS_SPR_PID = 0x6C
# sprite flag stores: exe +0x7292/+0x562C, ours +0x69A4/+0x4D2C (unwatched)
EXE_INVAL_RECV = 0x1D52       # baldur+.. receiver of InvalidateScreen
OURS_INVAL_RECV = 0x1DA8

# identical inline chitin offsets on BOTH sides (from both disassemblies)
CH_PROV = 0x96E               # m_nServiceProvider (dword)
CH_OPEN = 0x1032              # m_bConnectionEstablished (byte)
CH_HOST = 0x1033              # m_bIsHost (byte)
CH_IDLP = 0x104C              # m_idLocalPlayer (dword)
CH_TALLY = 0x1976             # progress tally (dword)
CH_WAIT = 0x197F              # m_bWaiting (byte)
CH_WREASON = 0x1980           # waiting reason (dword, 0x4D03)

SPR = 0x13000000              # exempt 'other' region for the sprite blob
PID = 0xABCD

CASE = {
    'name': 'CBaldurMessage::BroadcastUpdateCharacterSlot',
    'short': 'budslot',
    'exe': EXE_BROADCAST,
    'ours': ('map', '?BroadcastUpdateCharacterSlot@CBaldurMessage@@QAEXEHE@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'image': [],
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'baldur_orig': EXE_G_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getobj_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getarr_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'deny_orig': EXE_GETDENY,
        'deny_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_orig': EXE_RELEASE,
        'release_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'inval_orig': EXE_INVAL,
        'inval_ours': ('map', '?InvalidateScreen@CCacheStatus@@QAEXXZ'),
        'success_orig': EXE_SUCCESS,
        'success_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shared_orig': EXE_SHARED,
        'shared_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'denied_orig': EXE_DENIED,
        'denied_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'asynch_orig': EXE_ASYNCH,
        'asynch_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'tally_orig': EXE_TALLY,
        'invalid_ours': ('map', '?INVALID_INDEX@CGameObjectArray@@2HB'),
        'spn_ours': ('map', '?SERV_PROV_NULL@CNetwork@@2HB'),
        'cstrc_ours': ('map', '??0CString@@QAE@XZ'),
        'cstrd_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

_BASE = dict(guard=1, all=0, slot=0, prog=0, prov=0, host=0, idlp=PID + 1,
             pid=PID, deny=[0], ids=[0x2A + i for i in range(6)])

SETS = {
    'all6':          dict(_BASE, all=1),
    'single':        dict(_BASE, slot=2),
    'slot6':         dict(_BASE, slot=6),
    'retry-shared':  dict(_BASE, slot=3, deny=[4, 0]),
    'retry-denied':  dict(_BASE, slot=3, deny=[5, 0]),
    'deny-fail':     dict(_BASE, slot=4, prog=1, prov=0x2A, idlp=PID, deny=[3]),
    'closed':        dict(_BASE, guard=0, all=1, prog=1, prov=0x2A, host=1,
                          idlp=PID),
    'progress':      dict(_BASE, slot=1, prog=1, prov=0x2A, idlp=PID),
    'progress-host': dict(_BASE, slot=1, prog=1, prov=0x2A, host=1),
    'sent-nowait':   dict(_BASE, prog=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    ball = blk_alloc(4)
    bslot = blk_alloc(4)
    bprog = blk_alloc(4)
    baldur = blk_alloc(0x1C58)
    chit = blk_alloc(0x1A00)
    game = blk_alloc(0x3840)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('all', ball, 4, 'val'), ('slot', bslot, 4, 'val'),
                 ('prog', bprog, 4, 'val')])

    # sprite blob: exempt 'other' region (state compare skips it), see header
    m.uc.mem_map(SPR, 0x8000)

    o = 'orig' if side == 'orig' else 'ours'
    sprite = SPR

    m.set_arg('all', 0, struct.pack('<I', inp['all']))
    m.set_arg('slot', 0, struct.pack('<I', inp['slot']))
    m.set_arg('prog', 0, struct.pack('<I', inp['prog']))

    # globals + game pointer (exe reads [baldur+0x1C54] inline; ours' real
    # GetObjectGame is stubbed but the plant stays honest)
    m.uc.mem_write(addrs['chitin_' + o], struct.pack('<I', chit))
    m.uc.mem_write(addrs['baldur_' + o], struct.pack('<I', baldur))
    m.uc.mem_write(baldur + EXE_CH_GAME, struct.pack('<I', game))

    # chitin plants -- identical offsets on both sides (inline reads)
    m.uc.mem_write(chit + CH_OPEN, bytes([inp['guard']]))
    m.uc.mem_write(chit + CH_HOST, bytes([inp['host']]))
    m.uc.mem_write(chit + CH_PROV, struct.pack('<I', inp['prov']))
    m.uc.mem_write(chit + CH_IDLP, struct.pack('<I', inp['idlp']))
    m.uc.mem_write(chit + CH_TALLY, struct.pack('<I', 0))
    m.uc.mem_write(chit + CH_WAIT, bytes([0]))
    m.uc.mem_write(chit + CH_WREASON, struct.pack('<I', 0))

    # party character ids at BOTH sides' m_characters offsets
    for i, cid in enumerate(inp['ids']):
        m.uc.mem_write(game + EXE_CHARR + 4 * i, struct.pack('<i', cid))
        m.uc.mem_write(game + OURS_CHARR + 4 * i, struct.pack('<i', cid))

    # sprite PID at both sides' offsets (exe reads +0x62, ours +0x6C)
    m.uc.mem_write(sprite + (EXE_SPR_PID if side == 'orig' else OURS_SPR_PID),
                   struct.pack('<I', inp['pid']))

    # live asserts
    for nm, want in (('success', 0), ('shared', 4), ('denied', 5),
                     ('asynch', 0)):
        got = bytes(m.uc.mem_read(addrs[nm + '_' + o], 1))
        assert got == bytes([want]), (side, nm, got.hex())
    if side == 'orig':
        assert bytes(m.uc.mem_read(addrs['tally_orig'], 4)) == \
            struct.pack('<I', 500000), 'exe tally constant moved'
    else:
        assert bytes(m.uc.mem_read(addrs['invalid_ours'], 4)) == \
            struct.pack('<i', -1), 'INVALID_INDEX not -1'
        assert bytes(m.uc.mem_read(addrs['spn_ours'], 4)) == \
            struct.pack('<i', 0), 'SERV_PROV_NULL not 0'
        import layout
        bc = layout.our_offsets(ctx['pdb'], 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # recorded on both sides -- these ARE the semantic observables
    stub('CGameObjectArray::GetDeny', addrs['deny_' + o], 'thiscall', 4, 16,
         arg_masks=[None, None, 0, 0, None],
         default={'writes': [(2, [sprite])], 'ret': 0}, rets=inp['deny'])
    stub('CGameObjectArray::ReleaseDeny', addrs['release_' + o], 'thiscall',
         3, 12, arg_masks=[None] * 4, default={'ret': 0})
    stub('CCacheStatus::InvalidateScreen', addrs['inval_' + o], 'thiscall',
         0, 0, arg_masks=[0], default={'ret': 0})

    if side == 'ours':
        # exe inlines [baldur+0x1C54] / [game+0x372C]; ours goes through the
        # real accessors -- script them so the GetDeny receiver compares
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'], 'thiscall',
             0, 0, inline_ok=True, default={'ret': game})
        stub('CInfGame::GetObjectArray', addrs['getarr_ours'], 'thiscall',
             0, 0, inline_ok=True, default={'ret': game + EXE_ARR_REL})
        # ours' sUnused CString ctor/dtor (call-count divergence with exe's
        # temp machinery -- hidden on both sides, c439fb0 precedent)
        stub('CString(void)', addrs['cstrc_ours'], 'thiscall', 0, 0,
             inline_ok=True, default={'ret': 0x110000})
        stub('~CString(void)', addrs['cstrd_ours'], 'thiscall', 0, 0,
             inline_ok=True, default={'ret': 0})
    else:
        # exe-only marshal (ADR-0002) + its CString temp machinery
        stub('MarshalCharacterUpdate', EXE_MARSHAL, 'thiscall', 3, 12,
             inline_ok=True, default={'ret': 0})
        stub('CString(LPCSTR)', EXE_CSTR_CTOR, 'thiscall', 1, 4,
             inline_ok=True, default={'ret': 0x110000})
        stub('~CString(LPCSTR)', EXE_CSTR_DTOR, 'thiscall', 0, 0,
             inline_ok=True, default={'ret': 0})

    return m
