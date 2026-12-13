"""0x435040 CBaldurMessage::OnChapterAnnounceStatus(nMsgFrom, pData, dwSize)
-- the client-side chapter-announce handler (exe 0x435040, ret 0xc; ours
src/CMessage.cpp:6314, evidence docs/evidence/435040.md).  Client-only:
session must be open AND we must NOT be hosting, otherwise FALSE.  On
success: chapter = pData[3], len = pData[4], SetCurrentChapter(chapter)
on the CInfGame, pActiveEngine->SelectEngine(m_pEngineChapter), then
CScreenChapter::StartChapter(CResRef(pData+5, len)); returns TRUE.

Payload-source reconciliation (the row's one surprise, verified against
raw bytes AND the live exe image): the exe does NOT read pData
directly -- it loads the dword at 0x85E670 first (listing 0x435067,
raw `a1 70 e6 85 00`) and indexes *(P+arg1)[0]/[1], copying from
P+2+arg1.  That dword is a .rdata CONSTANT 3 (checked: section .rdata,
raw bytes 03000000) -- a header-size literal the compiler kept in
memory; Ghidra constant-folded it, which is why the evidence decompile
shows *(param_2+3)/(param_2+4)/param_2+5 with no DAT_0085e670.  So the
exe reads pData[3]/pData[4]/pData+5 -- byte-identical semantics to
ours' pData[3]/[4]/memcpy(pData+5, min(len,8)); both sides read the
SAME planted payload blob at the SAME offsets, no dual-plant needed.
The payload header bytes [0..2] are planted nonzero and distinct from
the chapter byte precisely so a wrong offset (reading pData[0]) DIFFs
the recorded SetCurrentChapter chapter arg.

Kept divergence (documented, P4-10): the exe rep movs `len` UNCLAMPED
bytes into a 9-byte stack buffer (len >= 10 smashes saved esi/edi and
the return address -- it would crash under emulation, so every set
keeps len <= 8); ours clamps the memcpy to sizeof(resRefBytes)=8 with
a source comment.  Never copy undefined behaviour, so the clamp stays.

Shape, verified instruction-by-instruction on both listings
(/tmp/t97e/435040.asm, /tmp/t97e/ours686960.asm): guards [g_pChitin]
+0x1032 != 0 (test/je) and [chitin]+0x1033 == 1 (cmp/je -> bail, the
client-only polarity OPPOSITE of 0x436D40's host-only), shared bail
tail xor al,al / ret 0xc.  Game = [g_pBaldurChitin]+0x1c54 read INLINE
by the exe while ours CALLS GetObjectGame; SetCurrentChapter receiver
= that game on both sides; exe pushes (chapter & 0xff), ours movzx.
SelectEngine is a VCALL on pActiveEngine: exe reads
[g_pBaldurChitin]+0x3c4 and calls [vt+0x2c]; ours reads
[g_pChitin]+0x3c4 (SAME offset 0x3c4, different global -- both globals
are planted to the one chitin blob) and calls [vt+0x24] (slot drift
+0x2c vs +0x24).  m_pEngineChapter: exe [baldur]+0x1ca0, ours
[baldur]+0x1c9c -- dual-planted to the same engine blob so the pushed
arg compares unmasked.  CResRef ctor (exe 0x78a9d0, ours ILT 0x40551a
-> real 0x6ebc80 -> MakeUpper 0x6ec270) and the /GS cookie check run
REAL on both sides and touch only stack -- run.py drops stack/TIB
writes from the diff unless --strict, so they are invisible by
construction.  Ours' ctor/memcpy/memset go through CRT import thunks,
which machine.py's unmapped IAT turns into jumps into raw file RVAs --
so the case stubs memcpy/memset as 'copy'/'fill' iat stubs (inline_ok,
c44bd40 precedent) reproducing the byte effects the exe inlines as rep
movs; see the stub plan below.  VC6 stack-slot
reuse: the exe stores the len byte over its own arg slot and re-reads
it with `and 0xff` (deterministic); ours reads it from esi+4.  mov
al,1 / ret 0xc on both success tails.

Stub plan -- identical stub NAME per side so the recorded call streams
compare:
  ours-only mechanical stubs, inline_ok (invisible in call lists,
  c43b080/c436d40 precedent): CNetwork::GetSessionOpen /
  CNetwork::GetSessionHosting / CBaldurChitin::GetObjectGame -- exe
  tests the guard bytes inline (0x435045/0x435056) while ours calls
  the real accessors (ILT 0x40f06a/0x418dc2/0x40ca1d); rets scripted
  from the same planted bytes that drive the exe's inline tests.
  CRT imports memcpy/memset (the resref copy + MakeUpper's NUL-pad):
  ours-only 'iat' stubs with the built-in 'copy'/'fill' actions
  (c44bd40 precedent) -- the exe inlines both (rep movsd/movsb, inline
  zeroing) and hits no import; without the stubs ours' thunk
  `jmp [slot]` lands on the unmapped slot's raw file RVA and executes
  data (memset faults at 0xc33ef2 -- first run's 4 ERRORs).
  CInfGame::SetCurrentChapter (exe 0x435110 / ours ILT 0x40e43a ->
  0x6494f0): RECORDED, 1 arg -- THE chapter observable; receiver is
  the same planted game blob both sides (compares unmasked) and the
  chapter arg is the payload-offset pin.  Body out of scope both
  sides.
  CActiveEngine::SelectEngine (vcall): RECORDED via a fake object and
  fake vtable -- plant [chitin+0x3c4] = fake-obj pointer, fake-obj[0]
  = fake-vt blob, and add the stub with kind 'iat' at fake-vt + slot
  (exe +0x2c, ours +0x24; machine.add_stub writes the hook magic into
  the slot, exactly the IAT pattern).  Receiver ecx = chitin+0x3c4 on
  both sides (same blob, compares unmasked); arg0 = the engine blob
  (same address both sides, compares unmasked).
  CScreenChapter::StartChapter (exe 0x5d4380 / ours ILT 0x401253 ->
  0x6f9110): RECORDED, 1 arg -- THE arm observable; receiver is the
  same planted engine blob both sides; arg0 is &CResRef -- a stack
  local whose address differs per side (exe esp-frame entry-0x14 vs
  ours ebp-frame entry-0x18), so arg0 is MASKED (arg_masks[1] = 1)
  while the receiver still compares.

No CList node-pool traffic (no CString, no list ops on either side) --
the parked mfc_list rewrite is out of scope.

Expected verdict EQUAL(state,layout) on every set: neither side writes
any state outside stack (all callees stubbed, payloads pre-planted),
the call streams reduce to [SetCurrentChapter, SelectEngine,
StartChapter] (or the empty prefix on the two guard sets), and the u8
return matches per set.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_G_BALDUR = 0x8CF6DC          # g_pBaldurChitin
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_NET_HOST = 0x1033            # [chitin] cNetwork.m_bIsHost
EXE_CH_GAME = 0x1C54             # CBaldurChitin::m_pObjectGame
EXE_PA_ACTIVE = 0x3C4            # CChitin::pActiveEngine (exe reads it off
                                 # g_pBaldurChitin, ours off g_pChitin -- same
                                 # object, same offset, verified both listings)
EXE_CH_ENGCHAP = 0x1CA0          # CBaldurChitin::m_pEngineChapter (exe)
EXE_SELENG_SLOT = 0x2C           # pActiveEngine vtable slot (exe; ours +0x24)
EXE_SETCHAP = 0x435110           # CInfGame::SetCurrentChapter
EXE_STARTCHAP = 0x5D4380         # CScreenChapter::StartChapter(const CResRef&)
EXE_PDATA_HDR = 3                # the .rdata constant at 0x85E670 -- see docstring

CASE = {
    'name': 'CBaldurMessage::OnChapterAnnounceStatus',
    'short': 'client chapter announce: client-only guards, chapter from '
             'pData[3] into SetCurrentChapter, SelectEngine(m_pEngineChapter), '
             'StartChapter(CResRef(pData+5, len))',
    'exe': 0x435040,
    'ours': ('map', '?OnChapterAnnounceStatus@CBaldurMessage@@QAEEHPAEI@Z'),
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
        'setch_orig': EXE_SETCHAP,
        'setch_ours': ('map', '?SetCurrentChapter@CInfGame@@QAEXH@Z'),
        'startch_orig': EXE_STARTCHAP,
        'startch_ours': ('map',
                         '?StartChapter@CScreenChapter@@QAEXABVCResRef@@@Z'),
        # ours-only mechanical calls (exe does these inline; see stub plan)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'getobj_ours': ('map',
                        '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        # ours' CRT imports hit by the resref build (see stub plan)
        'memcpy_ours': ('import', 'memcpy'),
        'memset_ours': ('import', 'memset'),
    },
}

W = dict(session=1, host=0, chapter=2, len=6, resref=b'CHAP00\x11\x12')
SETS = {
    'happy':         dict(W),
    'session-closed': dict(W, session=0),          # guard 1 -> FALSE
    'is-host':       dict(W, host=1),              # guard 2 -> FALSE
    'len-zero':      dict(W, chapter=5, len=0),    # empty resref -> TRUE
    'len-max8':      dict(W, chapter=7, len=8,
                          resref=b'AR0000AA'),    # full 8-byte resref -> TRUE
    'chapter-255':   dict(W, chapter=0xFF, len=4),  # (chapter & 0xff) pin
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)   # spans 0x1032/0x1033, 0x1c54, 0x3c4, 0x1ca0
    game = blk_alloc(0x100)
    engine = blk_alloc(0x100)    # m_pEngineChapter target + StartChapter receiver
    fake_obj = blk_alloc(0x10)   # pActiveEngine stand-in: [0] = fake-vt pointer
    fake_vt = blk_alloc(0x40)    # slot +0x2c (exe) / +0x24 (ours) = stub hook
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
    # bytes/pointers and are pinned where the compiled code reads them
    engchap = EXE_CH_ENGCHAP
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == EXE_NET_OPEN
        assert net_rel + net['m_bIsHost'][0] == EXE_NET_HOST
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME
        assert bc['m_pEngineChapter'][0] == 0x1C9C
        engchap = bc['m_pEngineChapter'][0]
        assert layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0] \
            == EXE_PA_ACTIVE

    # plants
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_NET_OPEN, bytes([inp['session']]))
    m.uc.mem_write(chitin + EXE_NET_HOST, bytes([inp['host']]))
    m.uc.mem_write(chitin + EXE_CH_GAME, pack('<I', game))
    # pActiveEngine: same offset on both sides, exe off g_pBaldurChitin,
    # ours off g_pChitin -- both globals point here, so one plant covers both
    m.uc.mem_write(chitin + EXE_PA_ACTIVE, pack('<I', fake_obj))
    m.uc.mem_write(fake_obj, pack('<I', fake_vt))
    # m_pEngineChapter: exe 0x1ca0 / ours 0x1c9c -- dual-planted to the SAME
    # engine blob so SelectEngine/StartChapter receivers compare unmasked
    m.uc.mem_write(chitin + EXE_CH_ENGCHAP, pack('<I', engine))
    if side == 'ours':
        m.uc.mem_write(chitin + engchap, pack('<I', engine))
    # payload: header bytes distinct from the chapter byte so a wrong
    # offset (reading pData[0]) DIFFs the recorded chapter arg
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
        # tests at 0x435045/0x435056, game load at 0x4350b0+0x1c54) while
        # ours calls the real accessors through the ILT (0x40f06a/
        # 0x418dc2/0x40ca1d).  Mechanism divergence, not a port diff;
        # inline_ok keeps them out of the call streams and the scripted
        # rets come from the same planted bytes that drive the exe's
        # inline tests, so each guard's outcome is measured identically
        # by the branch taken.
        stub('CNetwork::GetSessionOpen', addrs['gso_ours'], 'thiscall',
             0, 0, default={'ret': inp['session']}, inline_ok=True)
        stub('CNetwork::GetSessionHosting', addrs['gsh_ours'], 'thiscall',
             0, 0, default={'ret': inp['host']}, inline_ok=True)
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'], 'thiscall',
             0, 0, default={'ret': game}, inline_ok=True)
        # ours' CRT imports on the resref-build path (memcpy at ILT-free
        # 0xbc34c5 -> jmp [0x102f9fc], memset in CResRef::MakeUpper's NUL-pad
        # tail 0xbc34b9 -> jmp [0x102fa28]): machine.py maps the PE WITHOUT
        # resolving imports, so an un-stubbed `jmp [slot]` jumps to the
        # slot's raw file RVA (0xc33f04/0xc33ef0) and executes data -- memset
        # faults at 0xc33ef2, memcpy silently no-ops.  The exe does the
        # equivalent inline (rep movsd/movsb at 0x4350a7/0x4350ae, inline
        # zeroing at 0x43507b-0x435086, VC6 ctor pads without CRT) and hits
        # no import, so these are mechanism divergence too: inline_ok keeps
        # them out of the call streams (c44bd40/c44be10 precedent), and the
        # 'copy'/'fill' actions reproduce the real bytes onto the stack
        # buffer where the exe's rep movs would have put them.
        stub('memcpy', addrs['memcpy_ours'], 'cdecl', 3, 0,
             kind='iat', action='copy', inline_ok=True)
        stub('memset', addrs['memset_ours'], 'cdecl', 3, 0,
             kind='iat', action='fill', inline_ok=True)

    # THE chapter observable, recorded: receiver = the planted game blob
    # both sides (exe [baldur]+0x1c54 inline, ours via scripted
    # GetObjectGame) -- compares unmasked; the chapter arg is the
    # payload-offset pin (nonzero header bytes at pData[0..2] would DIFF
    # if either side indexed the wrong offset).  Body out of scope both.
    stub('CInfGame::SetCurrentChapter', addrs['setch_' + side],
         'thiscall', 1, 4, default={'ret': 0})
    # THE SelectEngine vcall, recorded through the fake vtable: kind 'iat'
    # writes the hook magic into the planted slot (fake_vt + slot), so
    # `call [edx+slot]` lands on the stub.  Slots drift (+0x2c exe vs
    # +0x24 ours) while the NAME matches for calls_eq; receiver and the
    # engine-pointer arg are the same planted addresses both sides.
    slot = EXE_SELENG_SLOT  # #248: ours dispatches on the exe's slot now
    m.add_stub({'name': 'CActiveEngine::SelectEngine', 'kind': 'iat',
                'addr': fake_vt + slot, 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'default': {'ret': 0}})
    # THE arm observable, recorded: receiver = the planted engine blob
    # both sides (compares unmasked); arg0 = &CResRef, a stack local whose
    # address differs per side (exe esp-frame vs ours ebp-frame) -- masked.
    stub('CScreenChapter::StartChapter', addrs['startch_' + side],
         'thiscall', 1, 4, arg_masks=[None, 1], default={'ret': 0})
    return m
