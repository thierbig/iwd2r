"""0x432BA0 CBaldurMessage::OnCharacterPartyOrderReply -- the party-order
reply handler that unpicks a pending character-pick popup and restarts
the world timer (evidence docs/evidence/432BA0.md).

Vanilla (exe disasm, evidence 432BA0.md listing 0x432BA0..0x432C4A):
`mov eax,[0x8cf6dc]` (g_pBaldurChitin); hosting gate
`cmp byte [eax+0x1033],1; je fail` (cNetwork.m_bIsHost == TRUE fails);
open gate `mov cl,[eax+0x1032]; test cl,cl; je fail`
(cNetwork.m_bConnectionEstablished); sender gate `mov edx,[0x8cf6d8]
(g_pChitin); xor ecx,ecx; mov cl,[edx+0x10e0]; cmp [esp+4],ecx`
(nMsgFrom dword vs m_nHostPlayer BYTE widened -- a 0x107 sender fails
against host 7); payload `mov ecx,[esp+8]; mov edx,[0x85e670];
mov bl,[edx+ecx]` (bTimeout = pData[CNetwork::SPEC_MSG_HEADER_LENGTH],
the static read FROM MEMORY at .rdata 0x85E670, value 3); engine gate
`mov ecx,[eax+0x3c4] (pActiveEngine); mov esi,[eax+0x1c88]
(m_pEngineWorld); cmp; jne done-TRUE`; `mov ecx,esi; call 0x7abb90`
(the GetType virtual, evidence 432BA0.md) into edi; `call 0x691130`
CScreenWorld::GetActivePanelID; `cmp eax,edi; jne done-TRUE`;
`mov dword [esi+0x1138],0xffffffff` (m_nPickPartyNumCharacters = -1);
`call 0x691090` CancelPopup; `test bl,bl; jne done-TRUE`;
`mov eax,[0x8cf6dc]; mov ecx,[eax+0x1c54] (m_pObjectGame);
add ecx,0x1b78` -- the CTimerWorld StartTime `this` INLINED
(&CInfGame::m_worldTime, exe drift +0x1C vs ours 0x1B5C);
`call 0x54f970` StartTime; `mov dword [esi+0x13e],0` (m_bPaused = 0);
`mov al,1; ret 0xc`.  Ours (src/CMessage.cpp:5094): same five guards in
order, same payload index via the CNetwork::SPEC_MSG_HEADER_LENGTH
static (compiled 0xC611A8 -- the ours listing reads it from memory, NOT
folded, so the discriminator set is honest), same popup/time pauses;
GetObjectGame/GetWorldTimer run LIVE before StartTime; GetSessionOpen/
GetSessionHosting run LIVE too (real getters over the seeded cNetwork
bytes, both offsets equal to the exe absolutes).

Fixture shape -- the world object AS `this`: the handler never reads
ECX on either side (exe reads everything through the two chitin
globals; ours the same), so `this` is a free slot -- and the two
CScreenWorld stores DRIFT (exe 0x1138/0x13E vs ours 0x1128/0x13C, both
in the header's /* 1138 */ /* 013E */ comments).  Heap is ONE flat
compare region, so external-object writes would false-DIFF; making the
world blk the case's `this` with this_class CScreenWorld +
field_mapped routes the exe's 0x1138/0x13E writes through the field_map
to ours' 0x1128/0x13C in the compare (machine.py maps 'this'-region
writes only).  m_bPaused seeds 0x55555555 at each side's OWN offset so
the full arm's 0 store is observable; m_nPickPartyNumCharacters seeds
zero against the 0xFFFFFFFF store.

The chitin object: one zeroed blk serves BOTH globals (CBaldurChitin
IS-A CChitin; the exe loads g_pBaldurChitin 0x8CF6DC and g_pChitin
0x8CF6D8, ours maps both).  Chitin/cNetwork offsets equal the exe
absolutes exactly (PDB-verified: 0x952/0x1033/0x1032/0x10E0/0x3C4/
0x1C88/0x1C54), but ours-side offsets are still resolved LIVE via
layout.nested_offset/our_offsets -- no ours-side hard-coding.

StartTime `this` -- the task-76b fake-game rule (c5319a0/c52fc20/
c52e230): exe inline pushes game+0x1B78; ours runs the real
GetObjectGame/GetWorldTimer pair, so ours' [chitin + m_pObjectGame]
seeds fake = game + (EXE_STARTTIME_THIS 0x1B78 - ours m_worldTime,
PDB-resolved 0x1B5C) and the real getters' lea lands on the same
StartTime `this` the exe pushes.  StartTime ECX is compared
(arg_masks [None]); s04 is the set that fails if ours' chain drifts.

Stubs -- GetType is exe-only (ours folds the 0): stub ret 0 +
inline_ok, the call executes but its event drops from calls_eq; the
cmp eax,edi arm is still driven by GetActivePanelID returning the set
input on both sides.  GetActivePanelID/CancelPopup/StartTime are
stubbed on BOTH sides at the entries the compiled code actually enters
-- ours goes through ILT thunks (0x40A731/0x401D39/0x41203F), bare
jmps to the map-resolved bodies, so the stubs still see the handler's
return address and ECX exactly as a direct call would deliver them
(c7acc40 precedent).  ECX compares on all three (the world pointer,
per-side the same blk).

No Catch2 test: the handler needs a live chitin + active-engine pair
and queues nothing observable engine-side; THIS differential case is
the verification (s04 catches a store-order/offset rot, s08 a folded
SPEC_MSG_HEADER_LENGTH).

Sets -- defaults hosting=0 open=1 host=1 frm=host timeout=0 panel=0
hdr=3, buffer zeroed:
  s01 hosting=1            first gate: FALSE, zero calls, zero stores
  s02 open=0               second gate: FALSE
  s03 not-from-host        host=7 frm=8: third gate: FALSE
  s04 defaults             THE arm: m_nPick=-1, CancelPopup, StartTime,
                           m_bPaused 0x55555555->0, TRUE
  s05 timeout=1            bTimeout: popup-only -- m_nPick=-1,
                           CancelPopup, m_bPaused UNTOUCHED, TRUE
  s06 engine-mismatch      pActiveEngine != m_pEngineWorld: TRUE,
                           no calls no stores (world2 planted)
  s07 panel=2              GetType+GetActivePanelID arm (GetType
                           invisible via inline_ok), no stores, TRUE
  s08 hdr=5 b3=0xFF        THE discriminator: both sides read the
                           static from memory -- byte at INDEX 5 (=0,
                           full arm), while index 3 holds 0xFF (the
                           timeout arm) -- a side folding 3 flips arms
  s09 frm=0x107            dword-vs-byte sender compare: 0x107 != host
                           7 -> FALSE both (a byte-truncated sender
                           would pass)
"""

import struct
from pathlib import Path

import layout

# exe-side seams, frozen listing literals (evidence 432BA0.md).
EXE_HOSTING = 0x1033          # [g_pBaldurChitin + 0x1033] cNetwork.m_bIsHost
EXE_OPEN = 0x1032             # cNetwork.m_bConnectionEstablished
EXE_HOSTPLAYER = 0x10E0       # cNetwork.m_nHostPlayer (byte, via g_pChitin)
EXE_ACTIVE_ENGINE = 0x3C4     # CChitin::pActiveEngine
EXE_ENGINE_WORLD = 0x1C88     # CBaldurChitin::m_pEngineWorld
EXE_OBJECT_GAME = 0x1C54      # CBaldurChitin::m_pObjectGame
EXE_STARTTIME_THIS = 0x1B78   # inlined `add ecx,0x1B78` = &CInfGame::m_worldTime
EXE_GETTYPE = 0x7ABB90        # the GetType virtual the exe calls (ours folds 0)
EXE_GETPANEL = 0x691130       # CScreenWorld::GetActivePanelID
EXE_CANCELPOPUP = 0x691090    # CScreenWorld::CancelPopup
EXE_STARTTIME = 0x54F970      # CTimerWorld::StartTime

CASE = {
    'name': 'CBaldurMessage::OnCharacterPartyOrderReply',
    'short': '0x432BA0 OnCharacterPartyOrderReply',
    'exe': 0x432BA0,
    'ours': ('map', '?OnCharacterPartyOrderReply@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    # the world object AS `this` -- never read, only written; carries the
    # two drifted CScreenWorld stores through the field_map (docstring)
    'this_class': 'CScreenWorld',
    'this_size': 0x1140,
    'members': ('m_nPickPartyNumCharacters', 'm_bPaused'),
    'field_mapped': True,
    'vptr_norm': False,
    'returns': 'u8',             # BOOL via AL; EAX upper bits are stale
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'hdr_orig': 0x85E670,
        'hdr_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        'getpanel_orig': EXE_GETPANEL,
        'getpanel_ours': ('map', '?GetActivePanelID@CScreenWorld@@QAEHXZ'),
        'cancelpopup_orig': EXE_CANCELPOPUP,
        'cancelpopup_ours': ('map', '?CancelPopup@CScreenWorld@@QAEXXZ'),
        'starttime_orig': EXE_STARTTIME,
        'starttime_ours': ('map', '?StartTime@CTimerWorld@@QAEXXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    world = blk_alloc(size)                # the stand-in CScreenWorld = `this`
    world2 = blk_alloc(0x40)               # the engine-mismatch plant (s06)
    chitin = blk_alloc(0x2000)             # one blk for BOTH chitin globals
    game = blk_alloc(0x4000)               # the fake CInfGame
    buf = blk_alloc(0x20)
    nmsg = blk_alloc(4)
    dwsize = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', world, size,
                [('nMsgFrom', nmsg, 4, 'val'),
                 ('pData', buf, 0x20, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])

    # per-side layout: exe absolutes frozen (listing-verified); ours ALL
    # live from the build PDB (they happen to equal the exe absolutes for
    # CChitin/CBaldurChitin, but never hard-code that)
    if side == 'orig':
        hosting = EXE_HOSTING
        open_ = EXE_OPEN
        hostp = EXE_HOSTPLAYER
        active = EXE_ACTIVE_ENGINE
        eworld = EXE_ENGINE_WORLD
        ogame = EXE_OBJECT_GAME
        ogame_val = game                   # exe: StartTime this = game+0x1B78
    else:
        hosting = layout.nested_offset(pdb, 'CChitin',
                                       ('cNetwork', 'm_bIsHost'))
        open_ = layout.nested_offset(pdb, 'CChitin',
                                     ('cNetwork', 'm_bConnectionEstablished'))
        hostp = layout.nested_offset(pdb, 'CChitin',
                                     ('cNetwork', 'm_nHostPlayer'))
        active = layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0]
        eworld = layout.our_offsets(pdb, 'CBaldurChitin')['m_pEngineWorld'][0]
        ogame = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        # fake-game rule: ours runs the real GetObjectGame/GetWorldTimer
        # pair over [chitin + m_pObjectGame]; seed it so the real
        # GetWorldTimer's `lea eax,[ecx+m_worldTime]` lands on the same
        # StartTime `this` the exe's inline `add ecx,0x1B78` pushes.
        wt = layout.our_offsets(pdb, 'CInfGame')['m_worldTime'][0]
        ogame_val = game + (EXE_STARTTIME_THIS - wt)

    host = inp.get('host', 1)
    m.set_arg('nMsgFrom', 0, struct.pack('<I', inp.get('frm', host)))
    m.set_arg('dwSize', 0, struct.pack('<I', inp.get('dwsize', 0x20)))
    payload = bytearray(0x20)
    if inp.get('b3'):
        payload[3] = inp['b3']
    payload[inp.get('hdr', 3)] = inp.get('timeout', 0)
    m.set_arg('pData', 0, bytes(payload))

    # both globals -> the SAME chitin blk (CBaldurChitin IS-A CChitin)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['hdr_' + side],
                   struct.pack('<I', inp.get('hdr', 3)))
    m.uc.mem_write(chitin + hosting, bytes([inp.get('hosting', 0)]))
    m.uc.mem_write(chitin + open_, bytes([inp.get('open', 1)]))
    m.uc.mem_write(chitin + hostp, bytes([host]))
    active_val = world2 if inp.get('mismatch') else world
    m.uc.mem_write(chitin + active, struct.pack('<I', active_val))
    m.uc.mem_write(chitin + eworld, struct.pack('<I', world))
    m.uc.mem_write(chitin + ogame, struct.pack('<I', ogame_val))

    # member seeds at each side's OWN offset: m_bPaused sentinel makes the
    # full arm's 0 store observable; m_nPickPartyNumCharacters stays zero
    # against the 0xFFFFFFFF store (the zeroed `this` is the detector)
    off = ctx['off'][side]
    m.set_this(off['m_bPaused'], struct.pack('<I', 0x55555555))

    if side == 'orig':
        # exe-only GetType: stub ret 0 + inline_ok (no ours-side call);
        # the panel arm is driven by GetActivePanelID's set input
        m.add_stub({'name': 'CScreenWorld::GetType', 'kind': 'code',
                    'addr': EXE_GETTYPE, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    m.add_stub({'name': 'CScreenWorld::GetActivePanelID', 'kind': 'code',
                'addr': addrs['getpanel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': inp.get('panel', 0)}})
    m.add_stub({'name': 'CScreenWorld::CancelPopup', 'kind': 'code',
                'addr': addrs['cancelpopup_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None]})
    # StartTime ECX compared: exe game+0x1B78 vs ours' real-getter chain
    # over the fake-game planting above
    m.add_stub({'name': 'CTimerWorld::StartTime', 'kind': 'code',
                'addr': addrs['starttime_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None]})
    return m


SETS = {
    's01-hosting-true': dict(hosting=1),
    's02-session-closed': dict(open=0),
    's03-not-from-host': dict(host=7, frm=8),
    's04-full-arm': {},
    's05-timeout': dict(timeout=1),
    's06-engine-mismatch': dict(mismatch=1),
    's07-panel-nonzero': dict(panel=2),
    's08-hdr-discriminator': dict(hdr=5, b3=0xFF),
    's09-from-word-wide': dict(host=7, frm=0x107),
}
