"""0x434D80 CBaldurMessage::OnChapterRequestToServer(nMsgFrom, pData, dwSize)
-- the host-side chapter-request handler (exe 0x434D80, ret 0xc; ours
src/CMessage.cpp:6222, evidence docs/evidence/434D80.md).  Host-only:
session open AND hosting, otherwise FALSE.  On success: chapter =
pData[3], len = pData[4], resRef = pData[5..5+len); bCanStart = NOT
(m_gameSave.m_mode in {0x182, 0x502}) AND m_multiplayerSettings
.m_bHostPermittedDialog != TRUE AND m_pEngineWorld->m_bHardPaused !=
TRUE.  If current chapter < nChapter: SetPendingChapterChange when
!bCanStart || hardPaused; StartChapterMultiplayerHost when bCanStart
&& !hardPaused.  Returns TRUE.

Shape, verified instruction-by-instruction on both listings
(/tmp/t97e/434d80.asm, /tmp/t97e/ours686960.asm + /tmp/t97e/
ours6tail.asm): guards [g_pChitin]+0x1032 != 0 (test/je) and
[chitin]+0x1033 != 0 (test/je, HOST-only like 0x436F50), shared bail
tail xor al,al / ret 0xc.  Ours spells the hosting guard
GetSessionHosting() != TRUE (cmp al,1/jne) where the exe tests the
byte != 0 -- identical on the accessor's 0/1 domain, kept as written
(never weaken ours to mimic the exe).

Payload-source reconciliation, the c435040 precedent (verified there
against raw bytes AND the live exe image): the exe loads the .rdata
CONSTANT 3 from 0x85E670 (listing 0x434da8, raw `a1 70 e6 85 00` --
the same constant slot 0x435040 uses) and reads pData[3]/pData[4]/
pData+5; ours reads the same offsets directly.  The payload header
bytes [0..2] are planted nonzero and distinct from the chapter byte
so a wrong offset DIFFs the recorded downstream chapter arg.

Kept divergence (documented, P4-10): the exe rep movs `len` UNCLAMPED
bytes into a 9-byte stack buffer (len >= 10 smashes saved edi/esi/ebx
and the return address -- it would crash under emulation, so every
set keeps len <= 8); ours clamps the memcpy to sizeof(resRef)=8 with
a source comment.  Never copy undefined behaviour, so the clamp
stays.

Field-offset drift, all NAME-verified against ours' source and pinned
live from the PDB (exe offsets are listing literals): exe
[game]+0x43e2 m_mode / ours +0x43bc (m_gameSave.m_mode); exe
[game]+0x1c58 m_bHostPermittedDialog / ours +0x1c5c; exe
[world]+0x146 BYTE m_bHardPaused / ours +0x144 DWORD; exe
[baldur]+0x1ca0 m_pEngineChapter / ours +0x1c9c; m_pObjectGame 0x1c54
and m_pEngineWorld 0x1c88 are the SAME offset both sides.  Each
drifted field is dual-planted at its own side's offset with the same
inp-driven value (blobs stay zero elsewhere, so a wrong-offset read
reads 0 and the branch outcome DIFFs -- the mode sets pin this); the
engine blob is planted at BOTH m_pEngineChapter offsets so the
StartChapterMultiplayerHost receiver compares unmasked.

Mechanism divergences, all normalized with inline_ok stubs (excluded
from the recorded call streams, c435040/c436f50 precedent):
  - GetSessionOpen/GetSessionHosting/GetObjectGame: exe runs all
    three INLINE (byte tests at 0x434d85/0x434d96, game load at
    0x434df4) while ours calls the real accessors through the ILT
    (0x40f06a/0x418dc2/0x40ca1d); rets scripted from the same planted
    bytes / blob that drive the exe's inline reads.
  - CRT memcpy: ours calls the cdecl import (thunk 0xbc34c5) for the
    resRef copy; the exe inlines it as rep movsd/movsb.  'iat' stub
    with the built-in 'copy' action reproduces the byte effects onto
    ours' stack buffer (memset added as insurance for the zero-init,
    though ours compiles the resRef zero as a movlpd, no CRT call).
  - GetCurrentChapter CALL COUNT: the exe gates its first call behind
    A-block entry (0x434e38 reached via the world-byte jump or the
    bl==0 fallthrough) while ours calls it unconditionally at both
    sites (0x686b57/0x686b8e).  A pure read -- stubbed kind 'code'
    inline_ok on BOTH sides, ret scripted from inp['current']; the
    branch outcomes are measured by the RECORDED downstream calls.

The exe's VC6 slot reuse (len byte stored over its own pData arg slot
at 0x434db8, re-read with `and 0xff`) is a raw STACK-arg-slot write --
stack/TIB writes are dropped from the diff by run.py unless --strict,
so it never diverges.  Both downstream callees take (BYTE nChapter,
BYTE* resRef): the exe pushes the PACKED dword esi (chapter | resRef
bytes << 8.., from the `and 0xff` compares) while ours pushes a dword
load of its chapter slot with unspecified upper bytes -- arg_masks
0xFF pins the chapter byte-width and 0 masks the per-side stack-local
resRef pointer (both sides `lea` a stack buffer: exe [esp+0x10] =
entry-0xc, ours [ebp-0xc]).

Stub plan -- identical stub NAME per side so the recorded call streams
compare:
  ours-only mechanical stubs, inline_ok: the three accessors above
  plus the CRT imports.
  CScreenWorld::SetPendingChapterChange (exe 0x693090 / ours ILT
  0x4135d9 -> 0x7bd4f0): RECORDED, 2 args, THE pending observable --
  receiver = m_pEngineWorld (0x1c88 both sides, same planted world
  blob, compares unmasked), chapter arg 0xFF-masked, resRef pointer
  masked.  Body out of scope both sides.
  CScreenChapter::StartChapterMultiplayerHost (exe 0x5d4450 / ours
  ILT 0x40749b -> 0x6f91c0): RECORDED, 2 args, THE start observable --
  receiver = the dual-planted engine blob (same address both sides,
  compares unmasked), same masks.  Body out of scope both sides.
  CInfGame::GetCurrentChapter (exe 0x428620 / ours 0x6391c0):
  inline_ok both sides, ret = inp['current'] (see above).

No CList node-pool traffic (no CString, no list ops on either side) --
the parked mfc_list rewrite is out of scope.

Expected verdict EQUAL on every set: neither side writes any state
outside stack (all callees stubbed, payloads pre-planted, the exe's
len-byte slot write is stack-filtered), the call streams reduce to
[SetPendingChapterChange] / [StartChapterMultiplayerHost] / empty
per set, and the u8 return matches per set.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin (guards)
EXE_G_BALDUR = 0x8CF6DC          # g_pBaldurChitin (game/world/engine)
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_NET_HOST = 0x1033            # [chitin] cNetwork.m_bIsHost
EXE_CH_GAME = 0x1C54             # CBaldurChitin::m_pObjectGame (same both)
EXE_CH_WORLD = 0x1C88            # CBaldurChitin::m_pEngineWorld (same both)
EXE_CH_ENGCHAP = 0x1CA0          # CBaldurChitin::m_pEngineChapter (exe)
EXE_MODE = 0x43E2                # [game] m_gameSave.m_mode (exe)
EXE_DIALOG = 0x1C58              # [game] m_bHostPermittedDialog (exe)
EXE_PAUSED = 0x146               # [world] m_bHardPaused (exe, byte)
EXE_SPC = 0x693090               # CScreenWorld::SetPendingChapterChange
EXE_SCH = 0x5D4450               # CScreenChapter::StartChapterMultiplayerHost
EXE_GCC = 0x428620               # CInfGame::GetCurrentChapter

CASE = {
    'name': 'CBaldurMessage::OnChapterRequestToServer',
    'short': 'host chapter request: host-only guards, chapter from '
             'pData[3], bCanStart from mode/dialog/hardPaused, then '
             'SetPendingChapterChange or StartChapterMultiplayerHost',
    'exe': 0x434D80,
    'ours': ('map', '?OnChapterRequestToServer@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: mov al,1 / xor al,al both sides
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_orig': EXE_G_BALDUR,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'spc_orig': EXE_SPC,
        'spc_ours': ('map',
                     '?SetPendingChapterChange@CScreenWorld@@QAEXEPAE@Z'),
        'sch_orig': EXE_SCH,
        'sch_ours': ('map',
                     '?StartChapterMultiplayerHost@CScreenChapter@@'
                     'QAEXEPAE@Z'),
        # pure read, inline_ok on BOTH sides (call-count divergence, see
        # docstring)
        'gcc_orig': EXE_GCC,
        'gcc_ours': ('map', '?GetCurrentChapter@CInfGame@@QAEHXZ'),
        # ours-only mechanical calls (exe does these inline; see stub plan)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'getobj_ours': ('map',
                        '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        # ours' CRT import on the resRef copy (memset as insurance)
        'memcpy_ours': ('import', 'memcpy'),
        'memset_ours': ('import', 'memset'),
    },
}

W = dict(session=1, host=1, mode=0x777, dialog=0, paused=0, current=0,
         chapter=5, len=4, resref=b'AR00')
SETS = {
    'happy':           dict(W),                        # -> StartChapter
    'pending-mode':    dict(W, mode=0x182),            # -> SetPending
    'paused-world':    dict(W, paused=1),              # -> SetPending
    'dialog-set':      dict(W, dialog=1),              # -> SetPending
    'caught-up':       dict(W, mode=0x182, current=5, chapter=5),  # -> none
    'current-greater': dict(W, current=9),             # -> none
    'session-closed':  dict(W, session=0),             # guard 1 -> FALSE
    'not-host':        dict(W, host=0),                # guard 2 -> FALSE
    'len-zero':        dict(W, mode=0x182, chapter=1, len=0),      # empty res
    'len-max8':        dict(W, mode=0x182, chapter=7, len=8,
                            resref=b'AR0000AA'),      # full 8-byte resref
    'chapter-255':     dict(W, mode=0x182, chapter=0xFF),  # 0xFF mask pin
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    bc = blk_alloc(0x2000)   # chitin AND baldur: 0x1032/0x1033, 0x1c54,
                             # 0x1c88, 0x1c9c/0x1ca0 (c435040 pattern)
    game = blk_alloc(0x4400)     # m_mode at 0x43bc/0x43e2, dialog 0x1c5c/0x1c58
    world = blk_alloc(0x200)     # m_bHardPaused at 0x144/0x146
    engine = blk_alloc(0x100)    # m_pEngineChapter target, StartChapter recv
    payload = blk_alloc(0x20)    # pData: hdr[0..2], chapter[3], len[4], res[5:]
    b_nmsg = blk_alloc(4)
    b_dws = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nMsgFrom', b_nmsg, 4, 'val'),
                 ('pData', payload, 0x20, 'ref'),
                 ('dwSize', b_dws, 4, 'val')])
    m.set_arg('nMsgFrom', 0, pack('<I', 3))
    m.set_arg('dwSize', 0, pack('<I', 0x10))

    # ours-side offsets, all read live (never literal): the exe offsets
    # above are listing literals; ours' must fold to the same guard
    # bytes/pointers/fields and are pinned where the compiled code reads
    # them (c435040/c436f50 pattern)
    engchap = EXE_CH_ENGCHAP
    mode_off = EXE_MODE
    dialog_off = EXE_DIALOG
    paused_off = EXE_PAUSED
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == EXE_NET_OPEN
        assert net_rel + net['m_bIsHost'][0] == EXE_NET_HOST
        bco = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bco['m_pObjectGame'][0] == EXE_CH_GAME
        assert bco['m_pEngineWorld'][0] == EXE_CH_WORLD
        engchap = bco['m_pEngineChapter'][0]       # 0x1c9c (exe 0x1ca0)
        assert engchap == 0x1C9C
        ci = layout.our_offsets(pdb, 'CInfGame')
        mode_off = ci['m_gameSave'][0] \
            + layout.our_offsets(pdb, 'CGameSave')['m_mode'][0]
        assert mode_off == 0x43BC                  # exe 0x43e2
        dialog_off = ci['m_multiplayerSettings'][0] \
            + layout.our_offsets(
                pdb, 'CMultiplayerSettings')['m_bHostPermittedDialog'][0]
        assert dialog_off == 0x1C5C                # exe 0x1c58
        paused_off = layout.our_offsets(pdb, 'CScreenWorld')['m_bHardPaused'][0]
        assert paused_off == 0x144                 # exe 0x146 (byte vs dword)

    # plants
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', bc))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', bc))
    m.uc.mem_write(bc + EXE_NET_OPEN, bytes([inp['session']]))
    m.uc.mem_write(bc + EXE_NET_HOST, bytes([inp['host']]))
    m.uc.mem_write(bc + EXE_CH_GAME, pack('<I', game))
    m.uc.mem_write(bc + EXE_CH_WORLD, pack('<I', world))
    # m_pEngineChapter: exe 0x1ca0 / ours 0x1c9c -- dual-planted to the SAME
    # engine blob so StartChapterMultiplayerHost's receiver compares unmasked
    m.uc.mem_write(bc + EXE_CH_ENGCHAP, pack('<I', engine))
    if side == 'ours':
        m.uc.mem_write(bc + engchap, pack('<I', engine))
    # game fields: mode + dialog drift per side (exe literal vs live PDB
    # offset) -- dual-planted with the same inp value; the blob stays zero
    # elsewhere so a wrong-offset read reads 0 and the mode sets DIFF
    m.uc.mem_write(game + mode_off, pack('<I', inp['mode']))
    m.uc.mem_write(game + dialog_off, bytes([inp['dialog']]))
    # hard-paused: exe byte at world+0x146 / ours dword at world+0x144
    m.uc.mem_write(world + paused_off, pack('<I', inp['paused']))
    # payload: header bytes distinct from the chapter byte so a wrong
    # offset (reading pData[0]) DIFFs the recorded downstream chapter arg
    m.uc.mem_write(payload + 0, bytes([0x30, 0x00, 0x02]))
    m.uc.mem_write(payload + 3, bytes([inp['chapter']]))
    m.uc.mem_write(payload + 4, bytes([inp['len']]))
    res = bytes(inp['resref']).ljust(8, b'\x00')[:8]
    m.uc.mem_write(payload + 5, res)
    m.uc.mem_write(payload + 13, bytes([0xEE]))   # sentinel past max len

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        # ours-only mechanical calls -- the exe runs these INLINE (byte
        # tests at 0x434d85/0x434d96, game load at 0x434df4) while ours
        # calls the real accessors through the ILT (0x40f06a/0x418dc2/
        # 0x40ca1d).  Mechanism divergence, not a port diff; inline_ok
        # keeps them out of the call streams and the scripted rets come
        # from the same planted bytes/blob that drive the exe's inline
        # reads, so each guard's outcome is measured identically by the
        # branch taken.
        stub('CNetwork::GetSessionOpen', addrs['gso_ours'], 'thiscall',
             0, 0, default={'ret': inp['session']}, inline_ok=True)
        stub('CNetwork::GetSessionHosting', addrs['gsh_ours'], 'thiscall',
             0, 0, default={'ret': inp['host']}, inline_ok=True)
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'], 'thiscall',
             0, 0, default={'ret': game}, inline_ok=True)
        # ours' CRT import on the resRef copy: machine.py maps the PE
        # WITHOUT resolving imports, so an un-stubbed `jmp [slot]` jumps
        # to the slot's raw file RVA and executes data (c435040
        # precedent).  The exe inlines the copy as rep movsd/movsb and
        # hits no import -- mechanism divergence, inline_ok, and the
        # 'copy' action reproduces the real bytes onto ours' stack
        # buffer.  memset is insurance for the zero-init (ours compiles
        # it as a movlpd, no CRT call -- if it never fires, fine).
        stub('memcpy', addrs['memcpy_ours'], 'cdecl', 3, 0,
             kind='iat', action='copy', inline_ok=True)
        stub('memset', addrs['memset_ours'], 'cdecl', 3, 0,
             kind='iat', action='fill', inline_ok=True)

    # pure read, inline_ok on BOTH sides: the exe gates its first call
    # behind A-block entry while ours calls unconditionally at both sites
    # (0x686b57/0x686b8e) -- conditions commute, the branch outcomes are
    # measured by the RECORDED downstream calls below.
    stub('CInfGame::GetCurrentChapter', addrs['gcc_' + side], 'thiscall',
         0, 0, default={'ret': inp['current']}, inline_ok=True)
    # THE pending observable, recorded: receiver = m_pEngineWorld (0x1c88
    # both sides, same planted world blob -- compares unmasked); chapter
    # arg is 0xFF-masked (exe pushes the packed dword esi, ours a dword
    # load with unspecified upper bytes) and the resRef pointer is fully
    # masked (per-side stack-local buffer).  Body out of scope both.
    stub('CScreenWorld::SetPendingChapterChange', addrs['spc_' + side],
         'thiscall', 2, 8, arg_masks=[None, 0xFF, 0], default={'ret': 0})
    # THE start observable, recorded: receiver = the dual-planted engine
    # blob (same address both sides, compares unmasked); same arg masks.
    stub('CScreenChapter::StartChapterMultiplayerHost', addrs['sch_' + side],
         'thiscall', 2, 8, arg_masks=[None, 0xFF, 0], default={'ret': 0})
    return m
