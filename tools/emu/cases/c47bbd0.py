"""emu case 0x47BBD0 CGameAreaNotes::DeleteANote (DWORD id) -> BOOL.

Finds the map note with the given id in m_areaNoteList and removes it:
count==0 or walk-exhaust -> FALSE; on a hit the conn/host/announce
gates send the removal message first (host -> Announce, client outside
an announcement -> Send + early TRUE), then the note is deleted and
RemoveAt'd, the map control refreshed and the TLK override removed.

Waivers:

1. SCOPE -- every arm that reaches the removal region (host announce
   fallthrough, announce-active fallthrough, conn==0 removal, and the
   popup tail) is excluded.  All of them end in the exe's real
   CPtrList::RemoveAt 0x7FB3E3 (whose CObList::FreeNode 0x7FBE35
   RECYCLES the node) plus operator_delete 0x7FC984, while ours'
   compat CList::RemoveAt deletes the one news'd node -- allocation
   SHAPE, owned by parked/clist-recycle (c477550 waiver 1, c47b150
   waiver 1 precedent; compat/mfc_list.h is frozen for this branch).
   The excluded arms are pinned by the unit test instead
   (tests/test_ui_misc.cpp DeleteANote: connected client finds the
   note TRUE without touching the list; removal pinned through
   sub_47B150's empty-text arm).
2. The list walk is REAL and read-only on both sides, fixture at
   this+0x20 both (exe [ebp+0x24] head / [ebp+0x2C] count, listing
   0x47bc1c/0x47bc0e; ours the same offsets, c47b150 waiver 6).
   Notes are 0x34 bytes with m_id at +0xC on both (exe cmp [esi+0xC],
   listing 0x47bc2a).  'missing-id' drives conn==1/host==1 to prove
   the walk exhausts BEFORE any gate fires (a FALSE return with no
   GetBaldurMessage call is the compared outcome on both sides).
3. The empty CString temp is built by the exe's reserve-then-construct
   idiom (default-arg ctor 0x7FCC88, listing 0x47bc76: this = the
   pre-pushed temp slots via mov ecx,esp, ONE stack arg 0x8C5CF8,
   callee pops it) and left undestructed on the client's early return
   (listing 0x47be5a mov eax,1 -- no dtor call); ours declares
   sEmptyText inside the conn gate and destroys it on scope exit.
   The ctor stub is inline_ok=True under ONE name with PER-SIDE ABI
   (exe nargs=1 pop=4, ours ??0CString@@QAE@XZ nargs=0 pop=0 --
   presence is not compared); the dtor/copy stubs are inline_ok=True
   too (c42fa60 waivers 9/10 precedent), exe-side only ever firing
   never on a covered path.
4. CResRef::GetResRefStr is stubbed under ONE name per side
   (c4a4fc0 precedent): receiver this+0x80 on both (exe lea
   ecx,[ebp+0x80], listing 0x47bc9a; ours m_rArea at 0x80,
   src/CGameAreaNotes.h), hidden retbuf ABI identical (thiscall
   nargs=1 pop=4), per-side fake CString blocks keyed ret_by_ecx --
   with the per-side bump-cursor reset in build() (c4a4fc0 line idiom)
   the receiver and ret blk tokens compare exactly.  Its result feeds
   only the masked (arg_masks [0]*7) Send/Announce args, so the
   per-side chars block is never dereferenced on a covered path.
5. CBaldurChitin::GetBaldurMessage is inline_ok (c47b330 waiver 3's
   precedent shape): the exe evaluates the GetResRefStr ARGUMENT
   before the receiver call (listing 0x47bc9a grs, then 0x47bcd8
   GBM), ours evaluates the receiver FIRST (C++ unspecified
   evaluation order -- the raw call ORDER can never compare).  The
   arm is proven by the COMPARED GetResRefStr call (fires on every
   matched-note arm -- host announce and client send alike) plus the
   TRUE return; Announce/Send are
   inline_ok=True arg_masks [0]*7 like c47b330 waiver 3 (the exe
   passes the temp CString by raw stack slots, ours by param refs --
   raw args incomparable).
6. Announce-byte divergence: exe [baldur+0x488C] (listing 0x47bda3),
   ours [baldur+0x48D8] (+0x4C) -- read-only, each side's planted
   block carries the byte at its own offset, the BRANCH compares
   (c47b330 waiver 5).
7. ours' /GS epilogue __security_check_cookie left UNSTUBBED
   (c47b150 waiver 8); exe function carries no cookie.

Reread 0x47BBD0-0x47BE71 instruction by instruction against ours
(src/CGameAreaNotes.cpp:542): matches arm for arm.  The doc's
argless vtable call at [m_pEngineMap vtbl+0xCC] is GetManager()
-- the exe pushes the CHAIN's args up front (push 2/push 2 =
GetPanel(2) then GetControl(2); push ebx/push 2 = GetPanel(2)
then RemoveControl(id)), each callee popping only its own
(listing 0x47bccd-0x47bce0, 0x47bd22-0x47bd39), so ours'
GetManager()->GetPanel(2)->GetControl/RemoveControl spelling is
the same chain.  The exe's pre-advanced walk cursor (edi =
found->next at 0x47bc39, found node recovered as [edi+4] prev
back-link or the [ebp+0x28] tail at 0x47bd86 for the delete +
RemoveAt POSITION) resolves to exactly ours' posNote.  Not
drivable without waiver 1: every matched-note path except the
client ann=0 early TRUE ends in the excluded removal region.
"""

import struct

# exe listing literals (0x47BBD0 listing; see docs/evidence/47BBD0.md).
EXE_LIST = 0x20        # m_areaNoteList base: head +4, count +0xC
EXE_CTC = 0x7FCC88     # CString empty temp ctor (default-arg idiom)
EXE_CTD = 0x7FCC1A     # CString::~CString (exe never calls it covered)
EXE_CC = 0x7FC98F      # CString::CString(const CString&) (not fired)
EXE_GRS = 0x78AA30     # CResRef::GetResRefStr
EXE_GBM = 0x425CA0     # CBaldurChitin::GetBaldurMessage
EXE_ANN = 0x43A5C0     # CBaldurMessage::AnnounceAreaMapNote
EXE_SEND = 0x43A210    # CBaldurMessage::SendAreaMapNoteToServer
EXE_G_PCHITIN = 0x8CF6D8   # g_pChitin
EXE_BALDUR = 0x8CF6DC  # g_pBaldurChitin

NOTE_SX = 5
NOTE_SY = 9
GBM_RET = 0x00102030   # scripted GetBaldurMessage return (waiver 5)
NOTE_STRREF = 0x55AA55AA
NOTE_FLAGS = 0x11111111
NOTE_ID_A = 11         # 'client-send' lookup key
NOTE_ID_B = 22
MISS_ID = 33           # 'missing-id' lookup key

CASE = {
    'name': 'CGameAreaNotes::DeleteANote',
    'short': 'map-note DeleteANote: empty-list FALSE, walk-exhaust '
             'FALSE past the conn gates, client Send arm; removal '
             'arms excluded (waiver 1)',
    'exe': 0x47BBD0,
    'ours': ('map', '?DeleteANote@CGameAreaNotes@@QAEHI@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAreaNotes',
    'this_size': 0x90,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'grs': EXE_GRS,
        'grs_ours': ('map', '?GetResRefStr@CResRef@@QBE?AVCString@@XZ'),
        'gbm': EXE_GBM,
        'gbm_ours': ('map', '?GetBaldurMessage@CBaldurChitin@@QAEPAVCBaldurMessage@@XZ'),
        'ann': EXE_ANN,
        'ann_ours': ('map', '?AnnounceAreaMapNote@CBaldurMessage@@QAEEVCString@@GG0II@Z'),
        'send': EXE_SEND,
        'send_ours': ('map', '?SendAreaMapNoteToServer@CBaldurMessage@@QAEEVCString@@GG0II@Z'),
        'ctc': EXE_CTC,
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'ctd': EXE_CTD,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'cc': EXE_CC,
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'pchitin': EXE_G_PCHITIN,
        'pchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitin': EXE_BALDUR,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    # reset the bump cursor PER SIDE (c4a4fc0 idiom): run.py resets it
    # once per set, so without this ours would allocate after orig and
    # every blk-normalized token would shift.  With it both sides lay
    # out identical addresses.  chitin carries the conn/host bytes
    # (+0x1032/33); the announce byte sits at +0x488C (exe) / +0x48D8
    # (ours) in the mapped scratch past the 0x2000 baldur block --
    # identical layout both sides (waiver 6), nothing else touches
    # those addresses.
    chitin = blk_alloc(0x1040)
    baldur = blk_alloc(0x2000)
    this = blk_alloc(CASE['this_size'])

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('id', blk_alloc(4), 4, 'val')])
    m.set_arg('id', 0, struct.pack('<I', inp['id']))

    # per-side globals: g_pChitin and g_pBaldurChitin both point into
    # the planted blocks; conn/host bytes and the announce byte go to
    # each side's own (divergent) offsets (waivers 5/6).
    m.uc.mem_write(a('pchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('chitin'), struct.pack('<I', baldur))
    m.uc.mem_write(chitin + 0x1032, struct.pack('<B', inp['conn']))
    m.uc.mem_write(chitin + 0x1033, struct.pack('<B', inp['host']))
    ann_off = 0x488C if side == 'orig' else 0x48D8
    m.uc.mem_write(baldur + ann_off, struct.pack('<B', inp['ann']))

    # initialized gate this+0x4: TRUE in every covered set (the
    # uninit assert arm is a pure gate, driven TRUE to reach the walk).
    m.uc.mem_write(this + 4, struct.pack('<I', 1))

    # m_areaNoteList at this+0x20 on both sides (waiver 2).
    def _note(sx, sy, nid):
        n = blk_alloc(0x34)
        m.uc.mem_write(n, struct.pack('<HHIII', sx, sy, NOTE_STRREF,
                                      NOTE_FLAGS, nid) + bytes(0x34 - 16))
        return n

    def _node(data):
        node = blk_alloc(12)
        m.uc.mem_write(node, struct.pack('<III', 0, 0, data))
        return node

    prev = None
    for sx, sy, nid in inp['notes']:
        node = _node(_note(sx, sy, nid))
        if prev is None:
            m.uc.mem_write(this + EXE_LIST + 4, struct.pack('<I', node))
        else:
            m.uc.mem_write(prev, struct.pack('<I', node))
        prev = node
    m.uc.mem_write(this + EXE_LIST + 0xC, struct.pack('<I', inp['count']))

    # waiver 4: CResRef::GetResRefStr under ONE name per side, hidden
    # retbuf ABI (nargs=1 pop=4), ret_by_ecx keyed on the receiver
    # this+0x80; the fake CString block's first dword is the chars
    # pointer (c4a4fc0 fixture).  With the per-side cursor reset the
    # receiver and ret blk tokens compare exactly cross-side.
    def _cblk():
        cblk = blk_alloc(8)
        chars = blk_alloc(8)
        m.uc.mem_write(chars, b'AR1000\0\0')
        m.uc.mem_write(cblk, struct.pack('<I', chars))
        return cblk

    cblk = _cblk()
    m.add_stub({'name': 'CResRef::GetResRefStr', 'kind': 'code',
                'addr': a('grs'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4,
                'ret_by_ecx': {this + 0x80: {'ret': cblk}},
                'default': {'ret': cblk}})
    # waiver 5: GetBaldurMessage inline_ok -- the raw call ORDER
    # diverges (exe evaluates the grs argument first, ours the
    # receiver first); the arm is proven by the COMPARED grs call.
    m.add_stub({'name': 'CBaldurChitin::GetBaldurMessage', 'kind': 'code',
                'addr': a('gbm'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': GBM_RET}})
    # waiver 5: announce/send dropped from the compared stream.
    m.add_stub({'name': 'CBaldurMessage::AnnounceAreaMapNote', 'kind': 'code',
                'addr': a('ann'), 'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                'arg_masks': [0] * 7, 'inline_ok': True})
    m.add_stub({'name': 'CBaldurMessage::SendAreaMapNoteToServer',
                'kind': 'code', 'addr': a('send'), 'conv': 'thiscall',
                'nargs': 6, 'pop': 24, 'arg_masks': [0] * 7,
                'inline_ok': True})
    # waiver 3: CString temp ctor/dtor/copy idioms inline_ok both
    # sides; the default ctor carries PER-SIDE ABI under one name
    # (exe 0x7FCC88 pushes one default arg and pops it, ours' plain
    # default ctor pops nothing).
    if side == 'orig':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': a('ctc'), 'conv': 'thiscall', 'nargs': 1,
                    'pop': 4, 'arg_masks': [0, 0], 'inline_ok': True})
    else:
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': a('cto'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True})
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': a('cc'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'inline_ok': True})
    return m


SETS = {
    # count==0 -> FALSE before any gate (exe 0x47bc0e, ours GetCount).
    'empty-list': dict(conn=0, host=0, ann=0, notes=[], count=0,
                       id=MISS_ID),
    # walk exhausts -> FALSE, driven with conn==1/host==1 so a gate
    # that sat BEFORE the walk (either side) would fire the compared
    # GetBaldurMessage and DIFF.
    'missing-id': dict(conn=1, host=1, ann=0,
                       notes=[(NOTE_SX, NOTE_SY, NOTE_ID_A),
                              (NOTE_SX + 2, NOTE_SY + 1, NOTE_ID_B)],
                       count=2, id=MISS_ID),
    # hit + conn==1, host==0, announce==0 -> temp ctor, GetResRefStr,
    # GetBaldurMessage, Send, early TRUE (no removal, no dtor).
    'client-send': dict(conn=1, host=0, ann=0,
                        notes=[(NOTE_SX, NOTE_SY, NOTE_ID_A)],
                        count=1, id=NOTE_ID_A),
}
