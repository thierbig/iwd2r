"""0x42ABA0 CBaldurMessage::OnResourceSuggest(nMsgFrom, pData, dwSize)
-- the host's area-suggestion handler (exe 0x42ABA0..0x42ADE7, ret 0xc;
ours ?OnResourceSuggest@CBaldurMessage@@QAEEHPAEI@Z 0x68bd40..0x68be2b,
src/CMessage.cpp:1183, evidence docs/evidence/42ABA0.md).

Shape, verified instruction-by-instruction on both listings: guard
[g_pChitin]+0x1032 != 0 (exe inline byte test 0x42ac1d..0x42ac2a; ours
calls CNetwork::GetSessionOpen ILT 0x40f06a) -> closed bails FALSE with an
empty compared stream.  Open path: header read through each side's own
CNetwork::SPEC_MSG_HEADER_LENGTH static (exe dword [0x85E670], ours dword
[0xc5d078]; both asserted == 3 at build, never planted) -- nType = dword
[pData+3], dwFlags = dword [pData+7], the remainder dwSize-11 is the
resref name copied into a stack temp and wrapped as
CString(pData+cnt, dwSize-cnt).  nType == 0x3F2 (1010, CAreaFile) is the
only acting type: bool = (dwFlags >> 8) & 1, then LoadArea(sResName,
(BYTE)dwFlags, bool, FALSE) -- in the exe the push sequence
0x42acd5..0x42ace3 is FALSE(0) / bool / full dwFlags dword /
reserve-by-value-CString-slot (copy ctor 0x7fc98f builds the 4-byte
CString object into the slot before the call) = 4 stack args; ours builds
the same by-value CString slot with its copy ctor ILT 0x4141f0.  Each
side obtains the game pointer two ways (verified 0x42acb8/0x42acfb/
0x42ad07 vs 0x68bdd3/0x68bdf5): the exe inline-loads
[g_pBaldurChitin]+0x1C54 for BOTH flag-byte stores and CALLS
GetObjectGame 0x40cb10 (0x42acfb, ecx=g_pBaldurChitin) for the LoadArea
receiver; ours calls GetObjectGame once (ILT 0x40ca1d at 0x68bdd9) and
holds esi for all three uses.  Around the call both sides store the flag
byte 1 then 0: exe mov byte [eax+0x4bd4],1/0 (0x42ace4/0x42ad12, eax
re-loaded inline), ours mov byte [esi+0x4bb4],1/0 (0x68bdf5/0x68be09).
OURS' live CInfGame offset for the same member is 0x4BB4 -- a 0x20
member drift vs the exe's 0x4BD4 (same drift family as c43b7e0's
voters; known open finding).  The fixture plants ours' CInfGame base
+0x20 into a shared oversized blob so both sides' stores land on the
same absolute address and the write stream compares; GetObjectGame's
ret and LoadArea's receiver therefore differ per side by that shift and
are kept out of the compare (OGG inline_ok both sides, LoadArea receiver
masked 0 -- a layout-drift waiver, not hidden behavior).  Any other
type: skip, dtor, return TRUE.

Stub plan -- identical stub NAME per side so the recorded streams compare:
  RECORDED both sides: CInfGame::LoadArea only (exe 0x5a24d0; ours
  ILT->0x63f6f0) -- 4 stack args, masks [0, 0, None, 0xFF, None]: slot 0
  receiver masked 0 (exe passes its OGG ret = the unshifted game base,
  ours its shifted base +0x20 -- the layout-drift waiver, not hidden
  behavior), slot 1 = the by-value CString object the copy ctor built
  (m_pchData pointer, per-side stack addresses), slot 2 = dwFlags
  COMPARED FULL (both sides push the whole dword read at pData+7: exe
  `push ebp` 0x42acd7, ours `push ebx` 0x68bdf1 -- no zero-extension on
  either side), slot 3 = the bool compared masked 0xFF (exe's bool temp
  reuses a stale stack slot -- `mov byte [esp+0x64], dl` then `push ecx`
  drags garbage upper bits along, ours pushes a clean movzx 0/1), slot 4
  FALSE is clean 0 both sides (compared).  GetObjectGame (exe 0x40cb10;
  ours ILT->0x48e380) is stubbed inline_ok BOTH sides with per-side
  scripted rets (game_base) -- its ret differs per side by the shift and
  no ret-mask mechanism exists, so the layout-drift waiver takes it out
  of the call streams entirely.
  CString ops: exe helper calls (CString_ConstructWithLength 0x7fa7f5
  builds the stack temp, CString_Construct 0x7fc98f copies it into the
  by-value LoadArea arg slot, CString_Destruct 0x7fcc1a) vs ours' compat
  ctor/copy-ctor/dtor through the ILT (0x409435/0x4141f0/0x42058b) --
  stubbed under the same three names with action 'assign_ecx',
  inline_ok=True (c43ba50 precedent); the temp lives on the stack so the
  assign writes are stack-region and already invisible.
  ours-only mechanical: CNetwork::GetSessionOpen, inline_ok, ret from the
  same inp byte the exe's planted guard byte carries.
  exe-only dead locals (waiver in docs/evidence/42ABA0.md front matter):
  the exe declares two CResHelper<CResRef>/CResHelper<C2DArray> locals
  that are born dead -- CResRef::CResRef 0x78a960, CResRef::operator=
  0x78ad40, C2DArray_Destruct 0x7b5370 DO execute (empty CResRef states,
  0x42abcf/0x42abe6/0x42ac0f and the closed-path teardown 0x42ac35/
  0x42ac43), operator!= 0x78ab40 / CRes::CancelRequest 0x77e370 /
  CDimm::ReleaseResObject 0x787ce0 sit behind born-NULL helper pointers
  (never run).  All six stubbed exe-side inline_ok ret 0 so no real
  helper bytes ever execute.

Image constants asserted, never planted: SPEC_MSG_HEADER_LENGTH == 3 on
both sides (pefile-verified 0x85e670; ours map-resolved 0xc5d078).

Plants: g_pChitin/g_pBaldurChitin -> chit (0x1100, spans +0x1032) and
bald (0x1D00, spans +0x1C54) blobs at identical addresses both sides;
game is ONE 0x5020 blob at the same base both sides -- ours' CInfGame
base is planted at game+0x20 (shift = exe field 0x4BD4 - ours' live
0x4BB4, asserted) so both sides' flag-byte stores hit the same absolute
addresses; guard byte planted exe-side only (ours reads it from the gso
stub ret); the spec-message payload (3 header bytes + nType dword +
dwFlags dword + name bytes, dwSize = 11 + len(name)) in a data blob
passed via the pData/dwSize args.  nMsgFrom is consumed by neither
side; the exe reuses the CONSUMED pData slot [esp+0x64] for its bool
temp (0x42accb mov [esp+0x64],dl -- after esi finished with pData), and
ours compiles the bool into its own frame -- hence the LoadArea
index-3 (bool) mask, not an nMsgFrom mask.

Kept divergence, NOT emulated: ours bounds the resref copy at 8 bytes
(P4-10); the exe copies dwSize-11 unchecked.  Every set keeps
len(name) <= 8 so the clamp never engages on either side.

No CList node-pool traffic (CString ops are inline_ok stubs both sides).

Expected verdict: EQUAL per set -- 'closed' returns 0 with an empty
stream; 'wrongtype' returns 1, no writes; 'suggest' returns 1 with
writes [(game+0x4BD4,1),(game+0x4BD4,0)] (same absolute addresses both
sides after the shift) and calls [LoadArea] (OGG is inline_ok);
'flags-bit8' sets the bool arg to 1; 'empty-name' and 'name-8' drive
the arm with 0- and 8-byte resrefs.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_G_BALDUR = 0x8CF6DC          # g_pBaldurChitin
EXE_SHML = 0x85E670              # CNetwork::SPEC_MSG_HEADER_LENGTH (== 3)
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_CH_GAME = 0x1C54             # CBaldurChitin::m_pObjectGame
EXE_FIELD4BD4 = 0x4BD4           # exe flag byte; ours' live offset is
# 0x4BB4 (asserted) -- fixture shifts ours' base by the difference
EXE_OGG = 0x40CB10               # CBaldurChitin::GetObjectGame
EXE_LA = 0x5A24D0                # CInfGame::LoadArea(CString,BYTE,BYTE,BYTE)
EXE_CWLEN = 0x7FA7F5             # CString_ConstructWithLength
EXE_CC = 0x7FC98F                # CString_Construct (copy)
EXE_CTD = 0x7FCC1A               # CString_Destruct
# exe-only dead-local shapes (docs/evidence/42ABA0.md waiver front matter)
EXE_CRR = 0x78A960               # CResRef::CResRef
EXE_CRREQ = 0x78AD40             # CResRef::operator=
EXE_C2DA = 0x7B5370              # C2DArray_Destruct
EXE_CRNEQ = 0x78AB40             # CResRef::operator!= (born-NULL gate)
EXE_CREQ = 0x77E370              # CRes::CancelRequest (born-NULL gate)
EXE_RELRES = 0x787CE0            # CDimm::ReleaseResObject (born-NULL gate)

CASE = {
    'name': 'CBaldurMessage::OnResourceSuggest',
    'short': 'host area-suggest: session guard, header parse, '
             'nType==1010 arm sets field_4BD4 around LoadArea',
    'exe': 0x42ABA0,
    'ours': ('map', '?OnResourceSuggest@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xA0,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: mov al,1 / xor al,al both sides
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_orig': EXE_G_BALDUR,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'shml_orig': EXE_SHML,
        'shml_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        'ogg_orig': EXE_OGG,
        'ogg_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'la_orig': EXE_LA,
        'la_ours': ('map',
                    '?LoadArea@CInfGame@@QAEPAVCGameArea@@VCString@@EEE@Z'),
        'cwlen_orig': EXE_CWLEN,
        'cwlen_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'cc_orig': EXE_CC,
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'ctd_orig': EXE_CTD,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        # ours-only mechanical call (exe inlines the guard byte test)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        # exe-only dead-local shapes; not present in ours (waiver)
        'crr_orig': EXE_CRR,
        'crreq_orig': EXE_CRREQ,
        'c2da_orig': EXE_C2DA,
        'crneq_orig': EXE_CRNEQ,
        'creq_orig': EXE_CREQ,
        'relres_orig': EXE_RELRES,
    },
}

W = dict(open=1, nmsg=2, ntype=0x3F2, flags=0x2F, name='AR1000')
SETS = {
    # Session guard: closed -> FALSE before anything else.
    'closed': dict(W, open=0),
    # nType != 1010 -> skip the arm, return TRUE, no writes.
    'wrongtype': dict(W, ntype=0x3F3),
    # Full arm: field_4BD4 1/0 writes + [GetObjectGame, LoadArea], TRUE.
    'suggest': dict(W),
    # bit 8 of dwFlags -> bool arg 1 (slot masked 0xFF: width-only).
    'flags-bit8': dict(W, flags=0x108),
    # Zero-length resref (dwSize == 11): the arm still runs.
    'empty-name': dict(W, name=''),
    # 8-byte resref: ours' P4-10 clamp boundary (never engages).
    'name-8': dict(W, name='AR001100'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chit = blk_alloc(0x1100)   # spans chitin+0x1032 (guard byte)
    bald = blk_alloc(0x1D00)   # spans exe's inline [baldur]+0x1C54
    game = blk_alloc(0x5020)   # spans field_4BD4; +0x20 pad for ours' base
    data = blk_alloc(0x20)     # 3 hdr + 4 + 4 + name(<=8) = <= 19 bytes
    b_nmsg = blk_alloc(4)
    b_pdata = blk_alloc(4)
    b_dws = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nMsgFrom', b_nmsg, 4, 'val'),
                 ('pData', b_pdata, 4, 'val'),
                 ('dwSize', b_dws, 4, 'val')])
    m.set_arg('nMsgFrom', 0, pack('<I', inp['nmsg']))

    # -- image constants (asserted, never planted) ------------------------
    assert m.uc.mem_read(addrs['shml_' + side], 4) == pack('<I', 3)

    # -- ours-side layout (live PDB, never literal) ------------------------
    # ours' flag-byte member drifted to 0x4BB4 vs the exe's 0x4BD4 (known
    # open finding): derive the shift from the live offset so a rebuild
    # that moves the member fails loudly here.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ouf = layout.our_offsets(pdb, 'CInfGame')['field_4BD4'][0]
        assert ouf == 0x4BB4
        assert layout.our_offsets(pdb, 'CBaldurChitin')[
            'm_pObjectGame'][0] == EXE_CH_GAME
        shift = EXE_FIELD4BD4 - ouf
    else:
        shift = 0

    # -- plants -------------------------------------------------------------
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chit))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', bald))
    # the exe loads the CInfGame pointer INLINE from [g_pBaldurChitin]+0x1C54
    # (0x42acb8 and again at 0x42ad07; ours goes through the GetObjectGame
    # stub instead); ours' base sits +0x20 into the same blob so the
    # flag-byte stores coincide
    game_base = game + shift
    m.uc.mem_write(bald + EXE_CH_GAME, pack('<I', game_base))
    if side == 'orig':
        # the exe's inlined session-guard byte (ours reads the same inp
        # value back from the GetSessionOpen stub)
        m.uc.mem_write(chit + EXE_NET_OPEN, pack('<B', inp['open']))
    payload = (b'\xaa\xbb\xcc' + pack('<I', inp['ntype'])
               + pack('<I', inp['flags']) + inp['name'].encode())
    m.uc.mem_write(data, payload)
    # set_arg's second parameter is the OFFSET INTO the arg blob, not an
    # arg index -- every by-value arg plants at offset 0.
    m.set_arg('pData', 0, pack('<I', data))
    m.set_arg('dwSize', 0, pack('<I', 11 + len(inp['name'])))

    # -- stubs --------------------------------------------------------------
    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # RECORDED observables.  LoadArea(this, CString-by-value, BYTE dwFlags,
    # bool, bool): 4 stack args.  Slot 0 receiver masked 0 (exe's OGG ret
    # = unshifted base, ours' = shifted base -- layout-drift waiver); slot
    # 1 = the 4-byte CString object the copy ctor built into the reserved
    # arg slot (m_pchData pointer, per-side stack address -> masked); slot
    # 2 dwFlags compared FULL (both push the whole dword: exe `push ebp`
    # 0x42acd7, ours `push ebx` 0x68bdf1); slot 3 bool compared masked
    # 0xFF (exe's bool temp reuses a stale stack slot, dragging garbage
    # upper bits, ours pushes a clean movzx 0/1); slot 4 FALSE is clean 0
    # both sides.
    stub('CBaldurChitin::GetObjectGame', addrs['ogg_' + side], 'thiscall',
         0, 0, arg_masks=[None], default={'ret': game_base},
         inline_ok=True)
    stub('CInfGame::LoadArea', addrs['la_' + side], 'thiscall',
         4, 16, arg_masks=[0, 0, None, 0xFF, None], default={'ret': 0})

    # CString ops, both sides under the same names (exe helpers vs ours'
    # ILT-resolved compat calls -- mechanism only); the exe's temp and
    # ours' temp both live on the stack, so the assign_ecx stores are
    # stack-region writes and invisible by default (c43ba50 precedent).
    stub('CString::CString(LPCTSTR,int)', addrs['cwlen_' + side],
         'thiscall', 2, 8, arg_masks=[0, 0, 0], action='assign_ecx',
         deref=False, inline_ok=True)
    stub('CString::CString(const CString&)', addrs['cc_' + side],
         'thiscall', 1, 4, arg_masks=[0, 0], action='assign_ecx',
         deref=True, inline_ok=True)
    stub('CString::~CString', addrs['ctd_' + side], 'thiscall',
         0, 0, arg_masks=[0], default={'ret': 0}, inline_ok=True)

    if side == 'ours':
        # ours-only mechanical call -- the exe runs the guard INLINE (byte
        # test at 0x42ac1d..0x42ac2a) while ours calls the real accessor
        # through the ILT (0x40f06a).  Mechanism divergence, not a port
        # diff; inline_ok keeps it out of the call streams and the ret is
        # scripted from the same planted byte that drives the exe's test.
        stub('CNetwork::GetSessionOpen', addrs['gso_ours'], 'thiscall',
             0, 0, default={'ret': inp['open']}, inline_ok=True)
    else:
        # exe-only dead locals (waiver): the born-dead CResHelper locals'
        # default-state calls DO execute (ctor 0x42abcf, operator=
        # 0x42abe6/0x42ac0f, C2DArray teardown 0x42ac35/0x42ac43 on the
        # closed path); the remaining three sit behind born-NULL helper
        # pointers and never run.  All inline_ok ret 0 so no real helper
        # bytes ever execute.
        stub('CResRef::CResRef', addrs['crr_orig'], 'thiscall',
             0, 0, default={'ret': 0}, inline_ok=True)
        stub('CResRef::operator=', addrs['crreq_orig'], 'thiscall',
             2, 8, default={'ret': 0}, inline_ok=True)
        stub('C2DArray_Destruct', addrs['c2da_orig'], 'thiscall',
             0, 0, default={'ret': 0}, inline_ok=True)
        stub('CResRef::operator!=', addrs['crneq_orig'], 'thiscall',
             2, 8, default={'ret': 0}, inline_ok=True)
        stub('CRes::CancelRequest', addrs['creq_orig'], 'thiscall',
             0, 0, default={'ret': 0}, inline_ok=True)
        stub('CDimm::ReleaseResObject', addrs['relres_orig'], 'thiscall',
             0, 0, default={'ret': 0}, inline_ok=True)
    return m
