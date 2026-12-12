"""0x43D590 CBaldurMessage::DemandSettingsNightmareMode(BOOLEAN bWait) -> BOOLEAN.

The client's nightmare-mode demand to the host: send DEMAND_NIGHTMAREMODE,
then pump the message loop until the NIGHTMAREMODE reply arrives and apply
its payload byte to the game options (survey 123; sibling of 0x4297C0, port
src/CMessage.cpp).  Listing 0x43d590..0x43d7e8, every boundary verified
against the raw bytes (incl. two capstone desyncs re-anchored at known call
boundaries):

    default-construct sX [E-0x10]: exe inlines the tombstone store
        ([esp+0xc] = [0x8c1758] = ""), ours calls CString() (ILT 0x4163dd)
    if (!chitin [0x8cf6d8]->m_bConnectionEstablished [+0x1032])   bail 0
    if (chitin->m_bIsHost [+0x1033] == 1)                         bail 0
        -- exe reads both guards INLINE; ours calls the real
        GetSessionOpen/GetSessionHosting one-liners (ours-only inline_ok
        stubs scripted from the same planted bytes; the guard byte is
        static per run, so ours' per-iteration GetSessionOpen in the wait
        loop never observes a transition -- mid-wait session drop is
        UNDRIVABLE, c4297c0 precedent)
    name = (chitin->m_nHostPlayer [+0x10E0] == -1)
        ? "" : m_psPlayerName [+0x1088 + 4*idx]
        -- exe INLINES GetHostPlayerName here (tombstone arm op=(LPCTSTR)
        0x7fcd57 with the 0x8c5cf8 literal / table arm op=(const CString&)
        0x7fcd07); ours CALLS the real CNetwork::GetHostPlayerName
        (verified pure over the planted chitin bytes, folds 0x78e/0x736,
        ILT 0x41f1fe) which makes the same op= calls under the same stub
        names.  One name per role: 0v0 (literal arm) or 1v1.
    if (CStringCompare(sX, "") [0x7e7a54] == 0)                   bail 0
    SendSpecificMessage(&sX, [SEND_GUARANTEED 0x85e664], type, subtype,
        NULL, 0) (0x7a84f0): exe type/subtype from the image table bytes
        [0x84cf7a]=77 / [0x84cf8a]=110 (native loads, asserted); ours
        folds 0x4d/0x6e literals; payload NULL/0 both sides
    if (bWait != 1)                                               return 1
    PeekSpecificMessage(&sX, type, subtype) 0x7a81c0: hit -> fetch;
        miss ->
    loop: if (!chitin->m_bConnectionEstablished [+0x1032]) exit to bail 0
        g_pBaldurChitin [0x8cf6dc]->HandleBlockingMessages() 0x43c4a0
            (receiver baldur+0x4888 on the exe; ours passes `this` --
            masked, 1v1 per iteration)
        [g_pChitin]->m_bDisplayStale [+0x193a] = 1 (both sides, comparable)
        Sleep(0x3c): exe calls through the IAT slot [0x8472c4] via
            esi (loaded once at 0x43d68e) -- pefile resolves that thunk to
            KERNEL32!Sleep, ONE arg (c4297c0's [0x84733c] is the separate
            SleepEx slot; the loop pushes ONLY 0x3c -- a pop-8 stub drifts
            esp +4 per call and crashes the loop sets).  ours calls its own
            cdecl ?SleepEx@@YAIIH@Z (push 0x3c/push 0 + `add esp,8`); the
            mechanisms differ (Sleep vs SleepEx, both sleeping 0x3c)
        PeekSpecificMessage(&sX, type, subtype): miss -> loop
    pData = FetchSpecificMessage(&sX, type, subtype, &dwSize)
        (0x7a8060): exe subtype from image byte [0x84cf89]=78 (asserted);
        ours folds the 0x4e literal -- FETCH's subtype compares UNMASKED
    if (!chitin->m_bConnectionEstablished [+0x1032]) skip the store
    if (chitin->m_bIsHost [+0x1033] == 1)                         skip store
    if (FindPlayerLocationByID(0, hostloc) 0x7a7320 twice disagree)
                                                                  skip store
        -- the exe's redundant host-location self-comparison the port
        INTENTIONALLY omits (docs/evidence/43D590.md T166 waiver): exe-only
        inline_ok stub scripted to return the SAME value for both calls so
        the store fires; args unobserved (m_pPlayerID left unplanted -- the
        exe's hostloc read [net+0x74e + 4*idx] feeds only this stub)
    game = [g_pBaldurChitin]->m_pObjectGame [+0x1c54]  (exe inline; ours
        calls GetObjectGame, ours-only inline_ok stub returning the plant)
    opts = ...: exe folds GetOptions+m_nNightmareMode into ONE constant --
        `xor edx,edx; mov dl,[SPEC 0x85e670 + pData]; mov [game+0x44ac],
        edx` (0x43d793..0x43d7aa); ours calls GetOptions then `movzx
        esi,[SPEC_static + pData]; mov [opts+0xc4], esi`
        -- KEPT DIVERGENCE: exe CInfGame::m_cOptions 0x43EA +
        CGameOptions::m_nNightmareMode 0xC2 = game+0x44AC, ours 0x43C4 +
        0xC4 = game+0x4488 (absolute drift 0x24).  machine.py compares
        writes by absolute address, so ours' inline_ok GetOptions stub is
        scripted to return game+0x43E8 (exe opts - 2, c438560
        planted-pointer precedent) and both stores land on game+0x44AC.
        Ours' TRUE offsets are pinned by live-PDB asserts so any relayout
        surfaces in the case, not silently.
    operator delete(pData): exe 1-arg cdecl 0x7fc984 (`add esp,4`); ours
        SIZED delete ??3@YAXPAXI@Z (push 1; push pData; add esp,8) --
        arg-count asymmetry, inline_ok
    return 1                                                      (0x43d7ba)

THE FINDING (peek-subtype port deviation): the exe PEEKS (77, **110**) --
the DEMAND subtype it just sent -- at both sites (0x43d665 `mov dl,
[0x84cf8a]`, 0x43d6e3 same; raw image bytes at 0x84cf88 = `39 4e 6e 6d 72
63` so [0x84cf89]=78, [0x84cf8a]=110; Ghidra lines 48/53 agree -- the old
evidence note "0x43d685: peek (77, 78)" is a transcription error).  Ours
peeks (77, **78**) -- the actual NIGHTMAREMODE reply subtype that the
host's SendSettingsNightmareMode (src/CMessage.cpp:9923) puts on the wire;
the exe's own peek can never see its host's reply, ours' is the correct
protocol.  This is a genuine semantic divergence, NOT mechanism-only and
NOT covered by the T166 waiver.  Per-row rules (no behavioral fixes on a
trace row, rulings come from the monitor) the Peek stub masks the subtype
slot on BOTH sides ([None, None, None, 0]) so the divergence stays out of
the compare and the set stream still pins everything else (send/fetch
subtypes compare raw -- a wrong ours' fetch subtype would DIFF there).
Ledgered as a FINDING in the report + final message.

Comparison surface = stub stream + u8 ret + the store write into the game
blk (THE observable: game+0x44AC carries the payload byte zero-extended,
dword both sides).  `this` is never derefs'd before the first net lea and
no image memory is written; chitin/baldur/game live in blks.  this_size
0x9C follows c43b4e0 (exe's CBaldurMessage this extent, pack(2)).

Masks (width/frame only):
* Peek subtype (stack slot 2, arg_masks index 3): MASKED both sides per
  THE FINDING above.  Receiver (net blk, same offset), &sX (STACK*) and
  type compare raw.
* op=(LPCTSTR) source (slot 1): per-side image literal (exe tombstone
  0x8c5cf8 vs ours 0xc444cb), masked; receiver comparable.
* CStringCompare: in the no-host set BOTH args are per-side image
  literals (sX was filled by op=(LPCTSTR)) -> [0,0]; in every table-arm
  set arg0 is the planted nameblob ptr (comparable) and only the
  tombstone literal arg1 is masked -> [None, 0].  Scripted ret decides
  match/mismatch.
* HandleBlockingMessages this: exe receiver baldur+0x4888 vs ours `this`
  (both are the embedded CBaldurMessage member in the real flow), masked.
* ctd RECORDED (no inline_ok): unlike c4297c0 the dtor counts MATCH on
  every path here -- exactly one sX dtor per exit on both sides (exe
  0x43d7ba/0x43d7e0 shared exits, ours 0x6752a6 shared exit); recording
  pins the 1v1 stream.
* Fetch &dwSize (slot 4): masked like c437fd0's Find &out (rets_writes
  out slot; the write lands on the stack lane, dropped).
* Sleep/delete keep the SAME stream name both sides with per-side kind
  (iat slot vs code) and pop -- the recorded arg is the shared 0x3c push
  (orig Sleep's only arg; ours' SleepEx second push is not recorded),
  ret 0 comparable.
* ours-only stubs (inline_ok, one-sided -- exe inlines): CString()
  default ctor, GetSessionOpen, GetSessionHosting, GetObjectGame,
  GetOptions.  exe-only stub (inline_ok, one-sided -- the port omits it):
  FindPlayerLocationByID.

Layout: net embed at chitin+0x952, guards +0x1032/+0x1033, host index
+0x10E0, name table +0x1088, stale +0x193A, game fold +0x1C54 -- all
asserted against ours' PDB layout per side (c43b4e0/c437fd0 rule); the
KEPT DIVERGENCE offsets (ours m_cOptions 0x43C4 / m_nNightmareMode 0xC4)
asserted too.  Plants: gchitin/gbaldur pointer blks, the guard bytes,
hostidx, a fake CStringData header (nRefs 1, len == alloc == la) + chars
for the host name, and the fetch payload blk (header 3 bytes + the
nightmare byte at +3).

Image constants asserted live, never planted: exe-side [0x84cf7a] = 0x4d,
[0x84cf8a] = 0x6e (send + peek bytes), [0x84cf89] = 0x4e (fetch byte),
[0x85e670] = 3 (SPEC length, the exe's payload index), all exe-only
(ours folds the literals); BOTH sides [SEND_GUARANTEED] = 0x200
(out-of-line const on ours, really loaded).  Ours' SPEC static is
behaviorally pinned: a wrong index moves ours' payload read and DIFFs the
store value on the nightmare sets.

Expected verdicts: the three guard/name bails land EQUAL (empty streams);
every reaching set lands EQUAL -- same call sequence, same scalar args,
same store byte, same u8 ret.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
NET_REL = 0x952          # CChitin::cNetwork
GUARD_OPEN = 0x1032      # + CNetwork::m_bConnectionEstablished
GUARD_HOST = 0x1033      # + CNetwork::m_bIsHost
HOSTIDX_REL = 0x10E0     # + CNetwork::m_nHostPlayer
NAMETAB_REL = 0x1088     # + CNetwork::m_psPlayerName
STALE_REL = 0x193A       # CChitin::m_bDisplayStale
HBM_REL = 0x4888         # CBaldurChitin embedded CBaldurMessage (exe recv)
CHITIN_GAME = 0x1C54     # CBaldurChitin::m_pObjectGame (both sides)
EXE_OPT_FIND = 0x43E8    # exe folded opts (0x43EA) minus ours' +2 member
STORE_REL = 0x44AC       # exe absolute game+0x44AC = 0x43EA + 0xC2

CASE = {
    'name': 'CBaldurMessage::DemandSettingsNightmareMode',
    'short': 'DemandSettingsNightmareMode',
    'exe': 0x43D590,
    'ours': ('map', '?DemandSettingsNightmareMode@CBaldurMessage@@QAEEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'opstr': 0x7FCD07,
        'opstr_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'oplit': 0x7FCD57,
        'oplit_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'strcmp': 0x7E7A54,
        'strcmp_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'ssm': 0x7A84F0,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'peek': 0x7A81C0,
        'peek_ours': ('map',
                      '?PeekSpecificMessage@CNetwork@@QAEEABVCString@@EE@Z'),
        'fetch': 0x7A8060,
        'fetch_ours': ('map',
                       '?FetchSpecificMessage@CNetwork@@QAEPAEABVCString@@EEAAI@Z'),
        'hbm': 0x43C4A0,
        'hbm_ours': ('map', '?HandleBlockingMessages@CBaldurMessage@@QAEXXZ'),
        # exe-only: the redundant host-location self-comparison the port
        # omits (T166 waiver) -- inline_ok, never recorded
        'find': 0x7A7320,
        'del': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'sleep': 0x8472C4,          # KERNEL32!Sleep IAT slot (pefile)
        'sleep_ours': ('map', '?SleepEx@@YAIIH@Z'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        # ours-only inline_ok: exe inlines all of these (see Masks)
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'getopen_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gethost_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'getgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getopts_ours': ('map', '?GetOptions@CInfGame@@QAEPAVCGameOptions@@XZ'),
        # image constants: exe-only asserts (ours folds the literals),
        # except guar which ours really loads
        'msgtype': 0x84CF7A,
        'msgdemand': 0x84CF8A,
        'msgnight': 0x84CF89,
        'spec': 0x85E670,
        'guar': 0x85E664,
        'guar_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    # net embed / guards / host fields / stale / game fold agree per side;
    # the KEPT DIVERGENCE offsets are pinned on ours (see docstring)
    if side == 'ours':
        import layout
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == NET_REL, 'CChitin::cNetwork == 0x952'
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN, \
            'm_bConnectionEstablished -> 0x1032'
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST, 'm_bIsHost -> 0x1033'
        assert net_rel + net['m_nHostPlayer'][0] == HOSTIDX_REL, \
            'm_nHostPlayer -> 0x10E0'
        assert net_rel + net['m_psPlayerName'][0] == NAMETAB_REL, \
            'm_psPlayerName -> 0x1088'
        assert layout.our_offsets(pdb, 'CChitin')['m_bDisplayStale'][0] \
            == STALE_REL, 'm_bDisplayStale == 0x193a'
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == CHITIN_GAME, 'm_pObjectGame == 0x1c54'
        assert layout.our_offsets(pdb, 'CInfGame')['m_cOptions'][0] == 0x43C4, \
            'KEPT DIVERGENCE: ours m_cOptions == 0x43c4 (exe 0x43ea)'
        assert layout.our_offsets(pdb, 'CGameOptions')['m_nNightmareMode'][0] \
            == 0xC4, 'KEPT DIVERGENCE: ours m_nNightmareMode == 0xc4 (exe 0xc2)'

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1C60)   # spans hostidx 0x10E0 / guards / nametab
    baldur = blk_alloc(0x1C60)   # spans m_pObjectGame 0x1C54 (HBM 0x4888 is
                                 # receiver-only -- no memory touched there)
    game = blk_alloc(0x44B0)     # store lands at game+0x44AC both sides
    strb = blk_alloc(12 + 8)     # fake CStringData header + host-name chars
    data = blk_alloc(8)          # fetch payload: 3-byte header + nightmare
    awat = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('bWait', awat, 4, 'val')])

    # -- image constants (asserted, never planted) -------------------------
    if side == 'orig':
        assert struct.unpack('<B', m.uc.mem_read(a('msgtype'), 1))[0] == 0x4D
        assert struct.unpack('<B', m.uc.mem_read(a('msgdemand'), 1))[0] == 0x6E
        assert struct.unpack('<B', m.uc.mem_read(a('msgnight'), 1))[0] == 0x4E
        assert struct.unpack('<I', m.uc.mem_read(a('spec'), 4))[0] == 3
    # SEND_GUARANTEED: real out-of-line load on BOTH sides (send arm)
    assert struct.unpack('<I', m.uc.mem_read(a('guar'), 4))[0] == 0x200

    # -- plants ------------------------------------------------------------
    m.set_arg('bWait', 0, struct.pack('<I', inp['wait']))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('gbaldur'), struct.pack('<I', baldur))
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST, struct.pack('<B', inp['host']))
    m.uc.mem_write(chitin + HOSTIDX_REL, struct.pack('<i', inp['hostidx']))
    if inp['hostidx'] >= 0:
        # the table entry is a CString object whose m_pchData is the
        # planted host-name chars; BOTH sides copy from it (exe inline
        # GHPN table arm / ours real GHPN table arm)
        m.uc.mem_write(chitin + NAMETAB_REL + 4 * inp['hostidx'],
                       struct.pack('<I', strb + 12))
    m.uc.mem_write(strb + 0, struct.pack('<iii', 1, 7, 7))
    m.uc.mem_write(strb + 12, b'PLAYER1')
    m.uc.mem_write(baldur + CHITIN_GAME, struct.pack('<I', game))
    # fetch payload: SPEC header (skipped) + the nightmare byte at +3
    m.uc.mem_write(data + 0, b'\x00\x00\x00')
    m.uc.mem_write(data + 3, struct.pack('<B', inp['night']))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CString::operator=(const CString&)', 'kind': 'code',
                'addr': a('opstr'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'assign_ecx', 'deref': True})
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': a('oplit'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': False})
    # scripted match/mismatch; the no-host set compares two per-side
    # image literals, the table sets keep the planted nameblob arg0
    m.add_stub({'name': 'CStringCompare', 'kind': 'code', 'addr': a('strcmp'),
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [0, 0] if inp['hostidx'] < 0 else [None, 0],
                'rets': [inp['cmpret']]})
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                'default': {'ret': 0}})
    # scripted peek sequence per set (hit ends the wait loop); the subtype
    # slot is MASKED on both sides per THE FINDING (exe peeks 110, ours 78)
    m.add_stub({'name': 'CNetwork::PeekSpecificMessage', 'kind': 'code',
                'addr': a('peek'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, 0], 'rets': inp['peekrets']})
    # fetch subtype compares RAW (0x4e both sides); writes dwSize = 4+1
    # through the &dwSize out slot (stack index 3, masked) and returns the
    # payload blk (same offset both sides)
    m.add_stub({'name': 'CNetwork::FetchSpecificMessage', 'kind': 'code',
                'addr': a('fetch'), 'conv': 'thiscall', 'nargs': 4,
                'pop': 16, 'arg_masks': [None, None, None, None, 0],
                'rets': [data], 'rets_writes': [[(3, [5])]]})
    m.add_stub({'name': 'CBaldurMessage::HandleBlockingMessages',
                'kind': 'code', 'addr': a('hbm'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                # exe receiver baldur+0x4888 vs ours `this` (see Masks)
                'arg_masks': [0], 'default': {'ret': 0}})
    if side == 'orig':
        # exe-only waived mechanism (T166): scripted EQUAL returns so the
        # exe's third store condition passes and the store fires like ours
        m.add_stub({'name': 'CNetwork::FindPlayerLocationByID',
                    'kind': 'code', 'addr': a('find'), 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'rets': [5, 5], 'inline_ok': True})
    # exe 1-arg delete vs ours sized delete (push 1; push pData) --
    # one-sided arg-count asymmetry, inline_ok
    m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': a('del'),
                'conv': 'cdecl', 'nargs': 1 if side == 'orig' else 2,
                'pop': 0, 'action': 'free', 'inline_ok': True})
    # exe calls kernel32!Sleep(0x3c) through the IAT slot (esi preload at
    # 0x43d68e, ONE arg); ours calls its cdecl SleepEx(0x3c, 0).  nargs 1
    # records the shared 0x3c push both sides; ours' cdecl caller still
    # pops both pushes, orig's stdcall callee pops its one.
    m.add_stub({'name': 'kernel32!Sleep',
                'kind': 'iat' if side == 'orig' else 'code', 'addr': a('sleep'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl', 'nargs': 1,
                'pop': 4 if side == 'orig' else 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines CString() (tombstone stores); ours calls it for sX
        m.add_stub({'name': 'CString::CString()', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # exe reads the guard bytes inline; ours calls the real one-liners
        # -- scripted from the same planted bytes (static per run: the
        # mid-wait session drop is UNDRIVABLE, c4297c0 precedent)
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['getopen_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['open']},
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gethost_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['host']},
                    'inline_ok': True})
        # exe folds the game/options loads into constants; ours calls the
        # real one-liners.  GetObjectGame returns the planted game;
        # GetOptions returns game+0x43E8 (exe opts - 2) so ours'
        # +0xC4 store folds onto the exe's absolute game+0x44AC -- the
        # KEPT DIVERGENCE reconciliation (see docstring)
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getgame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': game},
                    'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetOptions', 'kind': 'code',
                    'addr': addrs['getopts_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0,
                    'default': {'ret': game + EXE_OPT_FIND},
                    'inline_ok': True})
    return m


W = dict(open=1, host=0, hostidx=2, wait=1, cmpret=1, night=7,
         peekrets=[0, 1])

SETS = {
    # session closed -> FALSE before anything else
    'closed': dict(W, open=0),
    # we ARE the host -> FALSE
    'is-host': dict(W, host=1),
    # no host player -> tombstone name, CStringCompare mismatch -> FALSE
    'no-host': dict(W, hostidx=-1, cmpret=0),
    # demand goes out, don't wait: success without peeking (bWait 0)
    'send-nowait': dict(W, wait=0),
    # full demand: send, one loop iteration (HBM + stale + SleepEx), fetch,
    # store game options nightmare byte 7, delete
    'demand-fetch': dict(W),
    # reply already queued: peek hits first try, no loop iteration
    'wait-instant': dict(W, peekrets=[1]),
    # two full loop iterations, nightmare byte 0
    'multi-loop': dict(W, peekrets=[0, 0, 1], night=0),
    # payload byte 0: the store must write a dword 0 (not skip the store)
    'nightmare-0': dict(W, peekrets=[1], night=0),
    # full-width payload byte: the movzx'd dword store must carry 0xFF
    'nightmare-ff': dict(W, peekrets=[0, 1], night=0xFF),
}
