"""0x42D4E0 CBaldurMessage::KickPlayerServerSupport(sPlayerName) --
resolve a player by name and relay MSG_KICK_PLAYER to every other
player (exe 0x42D4E0, ret 4, void; ours src/CMessage.cpp:2473).
Sibling of c42d600/c42cff0 (CNetwork fold) and c42d7a0 (6-slot loop).

Shape, verified instruction-by-instruction (capstone listing
/tmp/t227/d42d4e0.txt): SEH scope entry 0x42d4e0-0x42d4ee (dead
weight -- machine.py maps FS at the TIB).  Local CString sSendTo
default ctor INLINED: `mov eax,[0x8c1758]` @0x42d4f6 (afxEmptyString)
/ `mov [esp+8],eax` @0x42d4fd -- no ctor call on the exe side.
idToKick = FindPlayerIDByName(sPlayerName, FALSE): arg1 CString&
read @0x42d501, `push 0` (bInvisible) / `push ecx` (name&) /
`lea ecx,[edx+0x952]` (cNetwork fold, g_pChitin @0x8cf6d8) /
call 0x7a72b0 @0x42d51c (src/CNetwork.cpp:2076, thiscall 2 stack
args pop 8) -> ebx.  `test ebx,ebx / je 0x42d5d5` @0x42d523/25 --
idToKick==0 skips EVERYTHING (dtor-only tail).  CreateBuffer(4) is
INLINED both sides: `cmp [0x8abe0c],4 / jb` @0x42d52b (exe
STATICBUFFERSIZE = 0x4000 baked in the image, so the pool arm always
wins for len 4) -> edi = 0x8d8fe4 STATICBUFFER (exe-image comment
`// 0x8D8FE4` at src/CMessage.cpp:51); the operator-new arm
(0x7fc95b) is never taken and DestroyBuffer (inlined @0x42d5c3:
`cmp edi,0x8d8fe4 / je` -> skip delete) never calls operator delete
-- no CRT traffic on either side.  `mov [edi],ebx` @0x42d550 stores
idToKick into the buffer.  Loop nPlayer = 0..5 (@0x42d552 xor esi /
0x42d5bd inc / 0x42d5be cmp esi,6 / jl): GetPlayerID 0x7a7220
(src/CNetwork.cpp:2044, thiscall 1 arg pop 4) @0x42d560, then three
guards: `test eax,eax / je 0x42d5bd` (invisible -> 0) @0x42d565,
`cmp eax,[ecx+0x104c] / je` @0x42d56f (m_idLocalPlayer --
chitin+0x104c = cNetwork fold 0x952 + CNetwork+0x6fa, matching ours'
static_assert at src/CNetwork.h:320), `cmp eax,ebx / je`
@0x42d577 (the kicked id).  Only survivors reach
GetPlayerName 0x7a7240 @0x42d587 (src/CNetwork.cpp:2054, (INT,
CString&) = 2 args pop 8, out-param `lea edx,[esp+0xc]` = &sSendTo)
and SendSpecificMessage 0x7a84f0 @0x42d5b8 (src/CNetwork.cpp:2612,
thiscall 6 stack args pop 24): pushes right-to-left @0x42d5a1-b1 =
(dwSize=4, pMessage=edi, [0x84cf70]=0x53 MSG_SUBTYPE_KICK_PLAYER_
SERVER_SUPPORT, [0x84cf6e]=0x4b MSG_TYPE_KICK_PLAYER, [0x85e664]
=0x200 SEND_GUARANTEED, &sSendTo) -- the three exe globals are baked
image data matching ours' definitions (src/CMessage.cpp:535/541,
src/CNetwork.cpp:68), so no plant is needed.  Tail: `cmp
edi,0x8d8fe4 / je` skip-delete, CString dtor 0x7fcc1a @0x42d5e1
(RECORDED both sides), ret 4.

Deliberate non-comparison (per-image tokens): sPlayerName& /
&sSendTo pointers and pMessage (exe pool 0x8d8fe4 vs ours' own
STATICBUFFER -- both inlined, both image-local) are masked; the
CString VALUE is never dereferenced (FindPlayerIDByName/
GetPlayerName bodies are out of scope both sides by symmetry).
What IS measured: FindPlayerIDByName's (name&, FALSE) arg stream
with bInvisible at full width, GetPlayerID's per-slot nPlayerNumber
and ret script, all three loop guards (control flow, not data),
GetPlayerName receiver + call presence, SendSpecificMessage's
(flags=0x200, type=0x4b, subtype=0x53, dwSize=4) at full width with
the receiver = chitin+0x952, dtor presence, void return.  The
chitin blob is planted at the SAME address both sides so the +0x952
fold receivers compare (c42d7a0/c433080 precedent), guarded by a
live-layout assert; m_idLocalPlayer planted at blob+0x104c.

Stub plan (all RECORDED unless noted):
  CNetwork::FindPlayerIDByName (exe 0x7a72b0 / ours
    ?FindPlayerIDByName@CNetwork@@QAEIABVCString@@E@Z): thiscall 2
    pop 8, arg_masks [0, 0, None] (this compares, name& masked,
    bInvisible compares), rets=[idToKick] -- the control-flow
    driver: 0 -> dtor-only stream, id -> full loop.
  CNetwork::GetPlayerID (exe 0x7a7220 / ours
    ?GetPlayerID@CNetwork@@QAEIH@Z): thiscall 1 pop 4, arg_masks
    [0, None], rets = the 6 per-slot values (script exhausts to 0
    but exactly 6 calls happen on every reaching path).
  CNetwork::GetPlayerName (exe 0x7a7240 / ours
    ?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z): thiscall 2 pop
    8, arg_masks [0, None, 0] (n compares, CString& out-param
    masked), void.
  CNetwork::SendSpecificMessage (exe 0x7a84f0 / ours
    ?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z):
    thiscall 6 pop 24, arg_masks [0, 0, None, None, None, 0, None]
    (this + flags/type/subtype/size compare; name& and pMessage
    per-image), default ret 0 (BOOLEAN return unread both sides).
  CString::dtor (exe 0x7fcc1a / ours ??1CString@@QAE@XZ): 0 pop 0,
    arg_masks [0] (c4043e0 pairing).
  ours-only inline_ok CString::ctor() ??0CString@@QAE@XZ: exe
    inlines the default ctor (mov eax,[0x8c1758]); ours may call it
    (compat) -- absorbed (c433080 precedent).

Sets (idToKick / m_idLocalPlayer / GetPlayerID script):
  skip-zero       id=0          -> dtor-only stream (the flip arm)
  full-6-send     id=0x51A0, local=0x51B0, all visible -> 6 sends
  invisible-first pids[0]=0     -> 5 sends (guard 1)
  local-skip      pids[0]=local -> 5 sends (guard 2)
  self-skip       id=0x51A1     -> 5 sends (guard 3)
  mixed           pids = [0, local, id, 0x51A2, 0, 0x51A3]
                                -> 2 sends (all guards at once)
  Verbose record counts prove the ret flip (skip-zero vs full-6-send
  differ by 6*(GPID+GPN+SSM) records).

Expected verdict EQUAL per set.

Precedents: c42d600 (CNetwork fold + ret-0xc sibling), c42d7a0
(6-slot loop + chitin blob + live-offset asserts), c433080 (CString
dtor pairing + ours-only inline_ok default ctor), c403fb0 (map
mangle pairing).
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8        # g_pChitin
EXE_CNET_FOLD = 0x952          # [chitin] cNetwork (lea ecx,[edx+0x952])
EXE_IDLOCAL = 0x104C           # [chitin] cNetwork.m_idLocalPlayer (0x952+0x6FA)
EXE_FIND = 0x7A72B0            # CNetwork::FindPlayerIDByName(const CString&, BOOLEAN)
EXE_GPID = 0x7A7220            # CNetwork::GetPlayerID(INT)
EXE_GPN = 0x7A7240             # CNetwork::GetPlayerName(INT, CString&)
EXE_SSM = 0x7A84F0             # CNetwork::SendSpecificMessage(...)
EXE_DTOR = 0x7FCC1A            # CString::~CString

CASE = {
    'name': 'CBaldurMessage::KickPlayerServerSupport',
    'short': 'name-lookup kick relay to all other players',
    'exe': 0x42D4E0,
    'ours': ('map', '?KickPlayerServerSupport@CBaldurMessage'
             '@@QAEXABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # no member access on either side
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'find_orig': EXE_FIND,
        'find_ours': ('map', '?FindPlayerIDByName@CNetwork'
                      '@@QAEIABVCString@@E@Z'),
        'gpid_orig': EXE_GPID,
        'gpid_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
        'gpn_orig': EXE_GPN,
        'gpn_ours': ('map', '?GetPlayerName@CNetwork'
                     '@@QAEXHAAVCString@@@Z'),
        'ssm_orig': EXE_SSM,
        'ssm_ours': ('map', '?SendSpecificMessage@CNetwork'
                     '@@QAEEABVCString@@IEEPAXI@Z'),
        'dtor_orig': EXE_DTOR,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        # ours-only mechanical (exe inlines the default ctor)
        'dctor_ours': ('map', '??0CString@@QAE@XZ'),
    },
}

W = dict(idkick=0x51A0, local=0x51B0,
         pids=[0x51A1, 0x51A2, 0x51A3, 0x51A4, 0x51A5, 0x51A6])
SETS = {
    'skip-zero':       dict(W, idkick=0),          # dtor-only stream
    'full-6-send':     dict(W),                    # 6 sends
    'invisible-first': dict(W, pids=[0, 0x51A1, 0x51A2, 0x51A3,
                                     0x51A4, 0x51A5]),   # 5 sends
    'local-skip':      dict(W, pids=[0x51B0, 0x51A1, 0x51A2,
                                      0x51A3, 0x51A4, 0x51A5]),  # 5 sends
    'self-skip':       dict(W, idkick=0x51A1,
                            pids=[0x51A1, 0x51A2, 0x51A3, 0x51A4,
                                  0x51A5, 0x51A6]),  # 5 sends
    'mixed':           dict(W, idkick=0x51A1,
                            pids=[0, 0x51B0, 0x51A1, 0x51A2, 0, 0x51A3]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oo_chitin = layout.our_offsets(pdb, 'CChitin')
        oo_net = layout.our_offsets(pdb, 'CNetwork')
        assert oo_chitin['cNetwork'][0] == EXE_CNET_FOLD, 'cNetwork fold'
        assert oo_chitin['cNetwork'][0] + oo_net['m_idLocalPlayer'][0] \
            == EXE_IDLOCAL, 'm_idLocalPlayer'

    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x1100)   # spans m_idLocalPlayer at 0x104C
    b_name = blk_alloc(8)        # fake CString token; pointer is masked
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sPlayerName', b_name, 4, 'val')])
    m.set_arg('sPlayerName', 0, pack('<I', b_name))

    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_IDLOCAL, pack('<I', inp['local']))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # Control-flow driver: 0 -> dtor-only tail, id -> full relay loop.
    stub('CNetwork::FindPlayerIDByName', addrs['find_' + side], 'thiscall',
         2, 8, arg_masks=[0, 0, None], rets=[inp['idkick']])

    # Per-slot lookup: script IS the visibility answer (0 = invisible).
    stub('CNetwork::GetPlayerID', addrs['gpid_' + side], 'thiscall',
         1, 4, arg_masks=[0, None], rets=list(inp['pids']))

    stub('CNetwork::GetPlayerName', addrs['gpn_' + side], 'thiscall',
         2, 8, arg_masks=[0, None, 0], default={'ret': 0})

    # (flags, type, subtype, size) compare at full width; name& and
    # pMessage are per-image tokens (both pools are image-local).
    stub('CNetwork::SendSpecificMessage', addrs['ssm_' + side], 'thiscall',
         6, 24, arg_masks=[0, 0, None, None, None, 0, None],
         default={'ret': 0})

    stub('CString::dtor', addrs['dtor_' + side], 'thiscall',
         0, 0, arg_masks=[0], default={'ret': 0})

    if side == 'ours':
        stub('CString::ctor()', addrs['dctor_ours'], 'thiscall',
             0, 0, default={'ret': 0x7FA60}, inline_ok=True)
    return m
