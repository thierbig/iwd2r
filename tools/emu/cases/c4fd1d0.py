"""0x4FD1D0 CMessageDoorOpen::Run() (evidence docs/evidence/4FD1D0.md;
scratch listings /tmp/{exe,ours}-4fd1d0.txt, all addresses
listing-verified).

Shape (both sides, arm-for-arm identical): deny-lock m_targetId via
CGameObjectArray::GetDeny(id, ta, &ppDoor, -1) -- retry while SHARED
(4) or DENIED (5); a status that is neither those nor SUCCESS (0)
bails to the epilogue WITHOUT any release.  On deny SUCCESS: if the
door's m_dwFlags bit 0 already equals this->m_bOpen, skip straight
to ReleaseDeny(m_targetId).  Else share-lock m_sourceId via
GetShare(id, ta, &ppSource, -1) with the same retry wheel; a failed
share also skips straight to ReleaseDeny.  On share SUCCESS:
source->GetAIType() (virtual slot 4, +0x10), local CAIObjectType::
Set(that), door->ToggleDoor(type, FALSE), ReleaseShare(m_sourceId),
falling into ReleaseDeny(m_targetId).  The local CAIObjectType is
default-constructed at entry and destroyed at scope end on every
path -- both STUBBED on both sides (see waivers).

Scripted boundaries: GetDeny/GetShare (real addresses, ours via its
1-instruction ILT thunks) script status codes with rets_writes
delivering the door / sprite pointer into the caller's &ppObj slot
(stack index 2; the slot's own address is masked to 0 -- exe frame
slot [esp+0x4]/[esp+0x8] vs ours locals [ebp-0x54]/[ebp-0x58], both
'stack' anyway); CAIObjectType::Set is stubbed BOTH sides (exe
0x40B6E0 / ours 0x4754D0 -- driving the deep copy real would drag
CString assign traffic into both images for zero compare signal,
since the copy lands in the dropped stack local and nothing reads
it before ToggleDoor, whose stub ignores it); CGameDoor::ToggleDoor
is stubbed BOTH sides (exe 0x489680 / ours 0x5523D0 -- the real
function does pathing/sound/linked-door sync, pure boundary here);
per-sprite GetAIType sits at a STUB_PAGE pocket behind a planted
vtable.  The GetObjectGame/GetObjectArray chain ours re-walks per
retry is real code on ours and plain data reads on the exe --
neither side records a stub call for it (c5765f0 doctrine); the
game_pad trick lands both sides on the same computed-never-
dereferenced receiver game+0x372C.

Waivers: (1) CGameDoor::m_dwFlags exe literal 0x5C4 vs ours live
0x61C (+0x58, the family shift) -- same member, planted per side;
(2) the status statics need NO planting at all here: SUCCESS/SHARED/
DENIED/THREAD_ASYNCH are baked enum constants in both .rdata images
(exe 0x85186C/70/71/73 = 0/4/5/0, ours 0xC568E8/EC/ED/EF = same),
unlike the runtime-initialized cutoffs of c5765f0; (3) CMessageDoor-
Open's m_targetId/m_sourceId/m_bOpen are exe 4/8/0xC AND ours live
4/8/0xC -- identical, planted from each side's own numbers; (4) the
local CAIObjectType's implicit lifetime is stubbed BOTH sides (exe
ctor 0x40AE80 / ours 0x472D50 = ??0CAIObjectType@@QAE@EEEEEEEEHEH@Z
via ILT 0x41CB48, both called with 11 zero pushes; exe dtor 0x7FCC1A
/ ours 0x473370 = ??1CAIObjectType@@QAE@XZ via ILT 0x40FBFF) -- the
exe ctor's real body initializes a CString member from a literal
(0x40AF22 call 0x7FCD57), which reaches the chitin-embedded string
pool object at chitin+0x4980 (0x4A3748 lea 0x4980(%eax),%ecx ->
0x4F7500 virtual GetOrAdd through live engine state), a runtime-
constructed global the fixture cannot plant faithfully; the local is
never read on any path (Set and ToggleDoor are stubbed, and the
copy lands in the dropped frame), so the lifetime boundary carries
zero compare signal -- matching the evidence file's parity_waiver.

SETS cover: full toggle path (deny ok, flags differ, share ok, Set +
ToggleDoor(FALSE) + both releases); deny SHARED-retry twice into the
flags-equal shortcut (ReleaseDeny only); deny NO_MEMORY bail (no
release at all); share retry wheel into the toggle path; share
NO_MEMORY (ReleaseDeny only); flags-equal shortcut with no share
call; the closing direction (flags bit 1 vs m_bOpen 0); and one
retry on each lock into the full path.
"""

import struct
from pathlib import Path

# exe-side frozen literals (listing-verified; evidence 4FD1D0.md)
EXE_FLAGS = 0x5C4        # CGameDoor::m_dwFlags (exe)
EXE_CHITIN_GAME = 0x1C54  # CBaldurChitin::m_pObjectGame exe offset
EXE_ARRAY_OFF = 0x372C    # CInfGame::m_cObjectArray exe offset

# STUB_PAGE pocket, identical address both sides (planted vtable)
OFF_GV = 0x110

CASE = {
    'name': 'CMessageDoorOpen::Run',
    'short': 'CMessageDoorOpen::Run',
    'exe': 0x4FD1D0,
    'ours': ('map', '?Run@CMessageDoorOpen@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageDoorOpen',
    'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@'
                    'I@Z'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map',
                    '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@'
                    'I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'st_orig': 0x40B6E0,
        'st_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'td_orig': 0x489680,
        'td_ours': ('map', '?ToggleDoor@CGameDoor@@QAEXABVCAIObjectType@'
                           '@H@Z'),
        'ct_orig': 0x40AE80,
        'ct_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'dt_orig': 0x7FCC1A,
        'dt_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    door = blk_alloc(0x700)
    vt = blk_alloc(0x40)
    spr = blk_alloc(0x10)
    pay = blk_alloc(0x10)
    game = blk_alloc(0x10)
    chb = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # ours-side live offsets; the orig branch uses frozen literals only
    # (pe.path on the orig side is the vanilla exe, which has no PDB)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        msg = layout.our_offsets(pdb, 'CMessageDoorOpen')
        tid_rel = msg['m_targetId'][0]
        sid_rel = msg['m_sourceId'][0]
        open_rel = msg['m_bOpen'][0]
        doorfl = layout.our_offsets(pdb, 'CGameDoor')['m_dwFlags'][0]
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        tid_rel = 0x4
        sid_rel = 0x8
        open_rel = 0xC
        doorfl = EXE_FLAGS
        ch_game = EXE_CHITIN_GAME
        game_pad = 0

    # message fields: m_targetId (door), m_sourceId (source), m_bOpen
    m.uc.mem_write(this + tid_rel, pack('<I', inp['tid']))
    m.uc.mem_write(this + sid_rel, pack('<I', inp['sid']))
    m.uc.mem_write(this + open_rel, bytes([inp['open']]))

    # the door: m_dwFlags with the current open state in bit 0
    # (waiver 1: per-side offsets)
    m.uc.mem_write(door + doorfl, pack('<I', inp['cur']))

    # the source sprite: vtable with GetAIType (slot 4, +0x10) at a
    # STUB_PAGE pocket; its CAIObjectType payload is unseen (Set is
    # stubbed) but planted for realism
    m.uc.mem_write(vt + 0x10, pack('<I', STUB_PAGE + OFF_GV))
    m.uc.mem_write(spr, pack('<I', vt))
    m.uc.mem_write(pay + 4, bytes([0x60]))

    # chitin -> game chain; both sides end at the same computed-never-
    # dereferenced receiver game+0x372C (c405A10 doctrine)
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chb))
    if side == 'ours':
        m.uc.mem_write(chb + ch_game, pack('<I', game + game_pad))
    else:
        m.uc.mem_write(chb + EXE_CHITIN_GAME, pack('<I', game))

    # GetDeny: scripted status codes (0 SUCCESS, 4 SHARED, 5 DENIED,
    # 6 NO_MEMORY -- baked constants in both images, waiver 2); the
    # door pointer is delivered to the &ppObj slot (stack index 2)
    # on the SUCCESS code only
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'rets': list(inp['dq']),
                'rets_writes': [[(2, [door])] if c == 0 else []
                                for c in inp['dq']]})

    # GetShare: same wheel, delivers the sprite on SUCCESS
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'rets': list(inp['sq']),
                'rets_writes': [[(2, [spr])] if c == 0 else []
                                for c in inp['sq']]})

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare',
                'kind': 'code', 'addr': addrs['rs_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny',
                'kind': 'code', 'addr': addrs['rd_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    # CAIObjectType::Set -- stubbed both sides (deep-copy boundary;
    # the copy lands in the dropped stack local and is never read)
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['st_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})

    # CGameDoor::ToggleDoor(this, const CAIObjectType&, BOOL) -- stubbed
    # both sides (pathing/sound boundary); the &type arg is 'stack'
    m.add_stub({'name': 'CGameDoor::ToggleDoor', 'kind': 'code',
                'addr': addrs['td_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'default': {'ret': 0}})

    # the local CAIObjectType's implicit lifetime -- stubbed BOTH sides
    # (waiver 4): ctor called with 11 zero pushes on each side; this
    # is the frame local, normalized to 'STACK*' on both sides, and
    # the 11 args are literal zeros; nothing reads the local
    m.add_stub({'name': 'CAIObjectType::ctor', 'kind': 'code',
                'addr': addrs['ct_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44,
                'arg_masks': [None] * 12,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::dtor', 'kind': 'code',
                'addr': addrs['dt_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': STUB_PAGE + OFF_GV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': pay}})
    return m


W = dict(tid=0x4001, sid=0x4002, open=1, cur=0,
         dq=(0,), sq=(0,))

SETS = {
    # full path: deny ok, flags bit0 0 != m_bOpen 1, share ok, Set +
    # ToggleDoor(type, FALSE), ReleaseShare then ReleaseDeny
    'ok': dict(W),
    # deny SHARED-retries twice then succeeds; the door is ALREADY in
    # the wanted state (bit0 1 == m_bOpen 1) -> ReleaseDeny only, no
    # share call at all
    'deny-retry2': dict(W, cur=1, dq=(4, 4, 0)),
    # deny NO_MEMORY (neither retry code nor SUCCESS): bail with NO
    # release of anything
    'deny-fail': dict(W, dq=(6,)),
    # both wheels spin once, then the full toggle path
    'mixed': dict(W, dq=(4, 0), sq=(4, 0)),
    # deny ok, flags differ, share DENIED-retries twice then succeeds
    'share-retry2': dict(W, sq=(5, 5, 0)),
    # deny ok, flags differ, share NO_MEMORY -> ReleaseDeny only
    'share-fail': dict(W, sq=(6,)),
    # flags-equal shortcut on the FIRST arm (no GetShare, no toggle)
    'flags-equal': dict(W, cur=1),
    # closing direction: door open (bit0 1), m_bOpen 0 -> still the
    # full toggle path
    'toggle-off': dict(W, cur=1, open=0),
}
