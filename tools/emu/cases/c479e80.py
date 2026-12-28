"""CGameArea::PlaySong (exe 0x479E80) vs ours.

exe decode (listing re-derived from the emu-vanilla iwd2.exe after the
wrong-base finding; see task-111 report row 8):

thiscall, ret 8: SHORT slot=[esp+0x18] (word, edi), DWORD flags=[esp+0x1C].
- Battle/standoff gate, slot 2/3/4 ONLY (0x479e89 cmp di,2 / je 0x479e9d /
  cmp di,3 / je / cmp di,4 / jne 0x479eb1): m_headerSound.
  m_battleStandOffMusic (this+0x68, 0x479e9d) 0 (test, je 0x47a000) or
  -1 (cmp eax,-1, je) -> exit before ANY store.
- FLAGS PRE-STORE (0x479eb1 cmp word [esi+0xae8],3; jne 0x479ec3;
  0x479ebb mov dword [esp+0x1c],2): if m_nCurrentSong == 3 the CALLER's
  flags slot is overwritten with 2 BEFORE m_nCurrentSong = slot -- only
  observable for slot not in {2,3,4} (those re-enter the StartSong2 arm
  which passes flags=1 regardless).  Ours missed this branch: FINDING,
  fixed (commit fix(CGameArea::PlaySong 0x479E80)); 'flags-pre-store'
  pins it via the StartSong4 flags arg (2 vs 1).
- 0x479ec7 mov [esi+0xae8],di: m_nCurrentSong = slot (word); slot == 3 ->
  0x479ed0 mov dword [esi+0xaea],0x96: m_nBattleSongCounter = 150.
- Visible-area gate (0x479eda..0x479ef4, inlined GetObjectGame +
  GetVisibleArea 0x453040): [0x8CF6DC] g_pBaldurChitin ->
  +0x1C54 m_pObjectGame -> +0x37E0 m_visibleArea (byte) ->
  [cg + vis*4 + 0x37E2] m_gameAreas[vis] != this -> exit AFTER the
  stores (0x479ec7 precedes the gate).
- GetSong(slot) 0x479DB0 thiscall (0x479efa push edi; mov ecx,esi),
  BYTE result (0x479f08 mov bl,al).
- SIGN-EXTENSION FINDING: the exe carries the song on as movsx ebp,bl
  (0x479f10) -- the 0x479f13 mixer compare, the 0x479f92/0x479fa8
  StartSong pushes and the 0x479f51 restart check all use ebp/bl, so a
  0xFF song byte means -1 downstream.  Ours used GetSong's raw INT
  return (255, not -1): it missed the restart arm AND would push 255 in
  the other arms / compare 255 against the mixer.  Fixed (same commit
  as the flags finding); 'restart', 'generic-neg1' and 'slots-neg1'
  pin it.
- Current-song check (0x479f02 mov edx,[0x8CF6D8] g_pChitin; 0x479f0a
  mov eax,[edx+0x4e4] cSoundMixer.m_nCurrentSong; 0x479f13 cmp
  ebp(movsx bl),eax): equal -> exit after GetSong.
- GetMusicPosition 0x428820 thiscall ret 0x14, 5 slots: CResRef
  m_resRef (this+0x1F0) by val = slots 0/1 (0x479f26 mov eax,[esi+0x1f0]
  / 0x479f1b mov edx,[esi+0x1f4]), nSong ebp (slot 2), &B = caller stack
  slot esp0-4 (slot 3), &A = caller slot esp0+4 (slot 4)
  (0x479f21 lea eax,[esp+0x18] / 0x479f2c lea ecx,[esp+0x14]).
- StartSong arms (0x479f3f..0x479faf): slot 2/3/4 -> 0x479fa0 push 1;
  push ebp; lea ecx,[chitin+0x3C8]; call 0x7AC4F0 = StartSong(nSong, 1)
  (2-arg).  Else song == 0xFF && flags == 1 -> restart arm 0x479f5d:
  push 3; push [esp0+4](A); push [esp0-4](B); push -1; call 0x7AC510 =
  StartSong(-1, out3, out4, 2|1); else generic 0x479f7d: StartSong
  (nSong, out3, out4, flags).  Both 4-arg arms pass out3=0x111 / out4=
  0x222 (the GetMusicPosition outs written through the masked pointers),
  pinning the nSection/nPosition pairing.
- Hosting (0x479fb4 mov eax,[0x8CF6DC]; 0x479fb9 cmp byte
  [eax+0x1033],1): inlined CNetwork::GetSessionHosting; ours calls the
  real CNetwork::GetSessionHosting (m_bIsHost planted at ours' own
  cNetwork offset).
- 0x479fc2 push 0x10; call 0x7FC95B operator new; NULL ->
  0x479fea xor eax,eax and AddMessage(NULL, FALSE) STILL runs
  (0x479fec push 0; push eax; lea ecx,[chitin+0x4980]; call 0x4F7500).
  Inline CMessageStartCombatMusic ctor: vtable 0x848DE4 (vptr_norm
  zaps), +4/+8 = m_nAIIndex (this+0x41A), +0xC = movsx slot.
- epilogue 0x47a000 pop ecx,ebx,ebp,esi,edi; ret 8.

A prior decode landed on 0x478E80 and concluded the TSV/ours comment
carried a digit transposition.  That was wrong: the decode was made
against a different binary (wrong base).  The internal instruction
stream here is byte-identical to that decode shifted +0x100, but the
external call targets differ (GetMusicPosition 0x428820, StartSong
0x7AC4F0/0x7AC510, operator new 0x7FC95B, AddMessage 0x4F7500), so the
old decode's callers-check conclusions do not transfer.  The TSV row
0x479E80 was correct all along; ours' port comment carries the right
address and needs no correction.

Stub plan: GetSong / GetMusicPosition / StartSong 2-arg / StartSong
4-arg / operator new / AddMessage stubbed both sides (exe at the
listing addresses above, ours via map).  GetObjectGame, GetVisibleArea,
CNetwork::GetSessionHosting and ours' GetMessageHandler run REAL on the
fake chitin/CInfGame.  Fake chitin base per c467880: placed so BOTH
sides' m_cMessageHandler lands on one address -> AddMessage's `this`
compares equal unmasked; the StartSong/GetMusicPosition `this` differ
per side (exe 0x4980-relative) and are masked.  The fake CInfGame sits
at a fixed block address; GetVisibleArea's offsets are
static_assert-equal (CInfGame.h m_visibleArea 0x37E0 / m_gameAreas
0x37E2, "GetVisibleArea 0x453040").  No NULL-pObject / UB set: the exe
path taken here never derefs a null message (the NULL-new arm passes
NULL to AddMessage, which the stub never derefs).
"""

from struct import pack

CASE = {
    'name': 'CGameArea::PlaySong',
    'short': 'c479e80',
    'exe': 0x479E80,
    'ours': 'CGameArea::PlaySong',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xB00,     # covers m_nBattleSongCounter 0xAEA+4
    'members': (),
    'field_mapped': False,
    'extra': {
        'song_orig': 0x479DB0,
        'song_ours': ('map', '?GetSong@CGameArea@@QAEEF@Z'),
        'gmp_orig': 0x428820,
        'gmp_ours': ('map',
                     '?GetMusicPosition@CBaldurChitin@@QAEHVCResRef@@HAAH1@Z'),
        'ss2_orig': 0x7AC4F0,
        'ss2_ours': ('map', '?StartSong@CSoundMixer@@QAEXHI@Z'),
        'ss4_orig': 0x7AC510,
        'ss4_ours': ('map', '?StartSong@CSoundMixer@@QAEXHHHI@Z'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'addmsg_orig': 0x4F7500,
        'addmsg_ours': ('map',
                        '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'gpc_orig': 0x8CF6D8,
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gpbc_orig': 0x8CF6DC,
        'gpbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
    'vptr_norm': True,
}

_OFFS = {}

_EXE_OFFS = {
    # exe listing literals; ours-side values come from layout.our_offsets.
    'resref': 0x1F0,      # 0x479f26 mov eax,[esi+0x1f0] / 0x479f1b +0x1f4
    'aiidx': 0x41A,       # 0x479fd0 mov esi,[esi+0x41a]
    'bsom': 0x68,         # 0x479e9d mov eax,[esi+0x68]
    'cursong': 0xAE8,     # 0x479eb1 cmp word [esi+0xae8],3 / 0x479ec7 store
    'bscounter': 0xAEA,   # 0x479ed0 mov dword [esi+0xaea],0x96
    'pobjgame': 0x1C54,   # 0x479edf mov eax,[eax+0x1c54]
    'visidx': 0x37E0,     # 0x479ee7 mov cl,[eax+0x37e0]
    'gameareas': 0x37E2,  # 0x479eed cmp [eax+ecx*4+0x37e2],esi
    'hosting': 0x1033,    # 0x479fb9 cmp byte [eax+0x1033],1
    'cursongmix': 0x4E4,  # 0x479f0a mov eax,[edx+0x4e4]
    'handler': 0x4980,    # 0x479ff5 lea ecx,[edx+0x4980]
    'csm': 0x3C8,         # 0x479fa9 lea ecx,[edx+0x3c8]
}

_SETS_BASE = {
    'slot': 2,
    'flags': 0xA5,
    'bsom': 1,
    'cur': 7,           # m_nCurrentSong BEFORE the body's store
    'mixcur': 0x6666,   # cSoundMixer.m_nCurrentSong (never == song)
    'song': 5,
    'visidx': 0,
    'visarea': 'this',
    'hosting': 1,
    'new_null': False,
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        ga = layout.our_offsets(pdb, 'CGameArea')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        ch = layout.our_offsets(pdb, 'CChitin')
        ig = layout.our_offsets(pdb, 'CInfGame')
        off = {
            'resref': ga['m_resRef'][0],
            'aiidx': ga['m_nAIIndex'][0],
            'bsom': layout.nested_offset(pdb, 'CGameArea',
                                         ('m_headerSound',
                                          'm_battleStandOffMusic')),
            'cursong': ga['m_nCurrentSong'][0],
            'bscounter': ga['m_nBattleSongCounter'][0],
            'pobjgame': bc['m_pObjectGame'][0],
            'visidx': ig['m_visibleArea'][0],
            'gameareas': ig['m_gameAreas'][0],
            'hosting': layout.nested_offset(pdb, 'CChitin',
                                            ('cNetwork', 'm_bIsHost')),
            'cursongmix': layout.nested_offset(pdb, 'CChitin',
                                               ('cSoundMixer',
                                                'm_nCurrentSong')),
            'handler': bc['m_cMessageHandler'][0],
            'csm': ch['cSoundMixer'][0],
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    nslot = blk_alloc(4)      # 'val' args live in 4-byte blocks the
    nfl = blk_alloc(4)        # Machine pushes by value (machine.py:261)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('slot', nslot, 4, 'val'),
                 ('flags', nfl, 4, 'val')])
    m.uc.mem_write(nslot, pack('<i', inp['slot']))
    m.uc.mem_write(nfl, pack('<i', inp['flags']))

    # Fake chitin placed so BOTH handlers land on one address (c467880
    # recipe): AddMessage's `this` compares equal unmasked.  The
    # StartSong/GetMusicPosition `this` are per-side offsets from the
    # divergent bases -> masked.  The fake CInfGame sits at a fixed
    # address; nothing snapshots or derefs beyond what is planted.
    chitin = BLK_LO + 0x2000 + (0x4980 - off['handler'])
    assert BLK_LO <= chitin < BLK_LO + 0x8000, hex(chitin)
    cg = BLK_LO + 0x4000
    m.uc.mem_write(addrs['gpc_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['gpbc_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['pobjgame'], pack('<I', cg))
    m.uc.mem_write(chitin + off['cursongmix'], pack('<I', inp['mixcur']))
    m.uc.mem_write(chitin + off['hosting'], pack('<B', inp['hosting']))
    m.uc.mem_write(cg + off['visidx'], pack('<B', inp['visidx']))
    area = this if inp['visarea'] == 'this' else 0x51515151
    m.uc.mem_write(cg + off['gameareas'] + 4 * inp['visidx'],
                   pack('<I', area))

    m.set_this(off['resref'], pack('<BBBBBBBB', 0x11, 0x22, 0x33, 0x44,
                                   0x55, 0x66, 0x77, 0x88))
    m.set_this(off['aiidx'], pack('<I', 0x5151))
    m.set_this(off['bsom'], pack('<i', inp['bsom']))
    m.set_this(off['cursong'], pack('<h', inp['cur']))
    m.set_this(off['bscounter'], pack('<i', 0x7777))

    m.add_stub({
        'name': 'CGameArea::GetSong', 'kind': 'func',
        'addr': addrs['song_' + side], 'conv': 'thiscall', 'nargs': 1,
        'pop': 4, 'arg_masks': [None, None],
        'default': {'ret': inp['song']},
    })
    m.add_stub({
        'name': 'CBaldurChitin::GetMusicPosition', 'kind': 'func',
        'addr': addrs['gmp_' + side], 'conv': 'thiscall', 'nargs': 5,
        'pop': 0x14,
        # Arg0 is the fake chitin, which sits 0x24 apart per side for the
        # handler-alignment recipe -> masked (same as the StartSong
        # `this`).  Out-args 3/4 are each side's own stack scratch (exe
        # reuses its caller's arg/ecx-save slots) -> masked.  0x111 lands
        # in out3 (nSection), 0x222 in out4 (nPosition); the StartSong4
        # arg1/arg2 comparison then pins the pairing.
        'arg_masks': [0, None, None, None, 0, 0],
        'default': {'ret': 0},
        'rets_writes': [[(3, [(0x111, 4)]), (4, [(0x222, 4)])]],
    })
    m.add_stub({
        'name': 'CSoundMixer::StartSong(nSong,dwFlags)', 'kind': 'func',
        'addr': addrs['ss2_' + side], 'conv': 'thiscall', 'nargs': 2,
        'pop': 8, 'arg_masks': [0, None, None], 'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CSoundMixer::StartSong(nSong,nSection,nPosition,dwFlags)',
        'kind': 'func', 'addr': addrs['ss4_' + side], 'conv': 'thiscall',
        'nargs': 4, 'pop': 0x10,
        'arg_masks': [0, None, None, None, None], 'default': {'ret': 0},
    })
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'action': 'plain' if inp.get('new_null') else 'bump_new',
                'ret': 0, 'inline_ok': True})
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['addmsg_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': 'plain', 'ret': 0})
    return m


SETS = {
    # Battle song slot 2: bsom gate passes, song != mixcur ->
    # StartSong2(5, 1) + new 0x10 + AddMessage(msg, FALSE).
    'battle-2': dict(_SETS_BASE),
    # Slot 3: m_nBattleSongCounter = 150 (0x96) too; same StartSong2 arm.
    'battle-3-counter': {**_SETS_BASE, 'slot': 3, 'cur': 0x55,
                         'song': 0x10},
    # Restart arm (slot not 2/3/4, song 0xFF, flags 1):
    # StartSong4(-1, 0x111, 0x222, 2|1).
    'restart': {**_SETS_BASE, 'slot': 5, 'flags': 1, 'song': 0xFF},
    # FINDING PIN: m_nCurrentSong == 3 BEFORE the store -> the caller's
    # flags slot becomes 2 (exe 0x479eb1..0x479ebb) -> StartSong4 arg3 is
    # 2, not the caller's 1.  Ours missed the branch (fixed in
    # fix(CGameArea::PlaySong 0x479E80)).
    'flags-pre-store': {**_SETS_BASE, 'slot': 5, 'cur': 3, 'flags': 1,
                        'song': 7},
    # RESTART CONJUNCTION pin: the arm check (0x479f51 cmp bl,0xff /
    # 0x479f56 cmp [esp+0x1c],1) needs song 0xFF AND flags 1 TOGETHER.
    # 'restart' has both; 'generic-neg1' has song-only; this set has
    # flags-only (cur != 3 so the pre-store never touches flags) ->
    # generic arm, StartSong4(7, 0x111, 0x222, 1) -- catches an
    # ours-bug that restarts on flags == 1 alone.
    'generic-flags1': {**_SETS_BASE, 'slot': 5, 'flags': 1, 'song': 7},
    # Generic 4-arg arm: bsom gate skipped (slot 6), hosting off ->
    # StartSong4(9, 0x111, 0x222, 0x2A), no new/AddMessage.
    'generic-4': {**_SETS_BASE, 'slot': 6, 'bsom': 0, 'flags': 0x2A,
                  'song': 9, 'hosting': 0},
    # SIGN-EXTENSION pin, generic arm: song BYTE 0xFF but flags != 1 ->
    # no restart arm, StartSong4(-1, 0x111, 0x222, 0) -- the exe pushes
    # movsx(bl) = -1, not the raw 255 our GetSong INT return gave.
    'generic-neg1': {**_SETS_BASE, 'slot': 5, 'flags': 0, 'song': 0xFF},
    # SIGN-EXTENSION pin, slots arm: slot 2, song BYTE 0xFF ->
    # StartSong2(-1, 1) via push ebp (0x479fa8).
    'slots-neg1': {**_SETS_BASE, 'song': 0xFF},
    # mixcur == song -> exit right after GetSong (no StartSong/new/msg);
    # m_nCurrentSong = 2 already stored (0x479ec7 precedes the check).
    'cur-equal': {**_SETS_BASE, 'song': 7, 'mixcur': 7},
    # Visible area is not this one -> exit BEFORE GetSong; the
    # m_nCurrentSong store still happened.
    'vis-other': {**_SETS_BASE, 'visarea': 'other', 'song': 8},
    # bsom == 0 with slot 2 -> exit before any store, zero stub calls.
    'bsom-zero': {**_SETS_BASE, 'bsom': 0},
    # bsom == -1 with slot 4 -> the same early exit via the slot-4 arm.
    'bsom-neg1': {**_SETS_BASE, 'slot': 4, 'bsom': -1},
    # Hosting off -> StartSong2 runs, no new/AddMessage.
    'hosting-off': {**_SETS_BASE, 'hosting': 0},
    # operator new NULL -> AddMessage(NULL, FALSE) still runs both sides.
    'new-null': {**_SETS_BASE, 'song': 0x33, 'new_null': True},
}
