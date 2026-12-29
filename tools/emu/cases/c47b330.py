"""emu case 0x47B330 CGameAreaNotes::Add (CString, WORD, WORD,
const CString&, UINT, UINT).

Adds a map note: client/host/announce prologue gates, then the common
region keyed on this+0x4 (the initialized flag) -- uninit path probes
the list via sub_47B150 (real on both sides) and on a miss fills the
inline note + news/copies a 0x34 CAreaUserNote + AddTail; initialized
path goes through GetGridSquare and the UI tails.

All four call arms pass the normal (startX, startY) pair, and the
incoming frame is the natural six-slot (area, startX, startY, szNote&,
flags, strRef): runtime-verified by hooking the arg loads -- ebx
@0x47b381 reads esp0+0x14 (flags), esi @0x47b388 reads esp0+0x8
(startX), the probe's y arg @0x47b4d2 reads esp0+0xC (startY); the
probe walk compares m_startX against ax=[probe_esp+4] (the LAST push,
esi=startX) and m_startY against cx=[probe_esp+8] (ecx=startY,
listing 0x47b19f-0x47b1bb, AT&T operand order).  An earlier draft fed
the exe a shifted frame (no area slot, a bogus 'strres' slot) -- the
probe then compared the sz pointer's low word against m_startX,
missed, and descended the real miss-tail operator_new into the
unbound HeapAlloc IAT (junk target 0x4a3a90); the fixture, not the
exe, was wrong.

Waivers:

1. SCOPE -- the initialized arm (this+0x4 != 0) and the uninit
   probe-MISS tail are excluded.  (a) Initialized: GetGridSquare
   0x47ae30/0x53a740, the CUIManager walks, AddButton, the slot-0xCC
   vs slot-0xC4 GetManager virtual ABI (exe thiscall(this,UINT)
   callee-pops-4, listing 0x47b725; ours argless -- known CBaldur
   finding), DeleteANote, GetNoteButtonText (exe inlines the UI walk,
   ours is an out-of-line call), the UI control's m_pArea/flag reads
   (exe control+0x71A/+0x7BC, ours +0x71C/+0x7C4 -- the +2/+8 known
   CUIControlButtonMapArea divergence).  (b) Uninit miss: the
   new+copy+AddTail tail's write SHAPE diverges at compiler-traffic
   level -- exe zeroes/copies with rep stosd/rep movsd, 13 dword
   writes each (listing 0x47b558/0x47b576); ours memset + 3 movups
   16-byte + 1 dword (0x539abf-0x539ae6) -- write-tuple granularity
   can never compare EQUAL and source cannot express either shape, a
   kept compiler-traffic divergence.  The init-grid-* sets drive the
   initialized arm up to its conn==0 exit (GetGridSquare + grid read
   + engine compare + probe + szNote gate + staging + Add); what
   stays excluded is only the UI-walk tails after conn==TRUE (map/else
   arms, update/delete path) and the uninit probe-MISS new+copy+AddTail
   tail -- every other set probes-HIT or exits at Send.
2. The probe sub_47B150 is REAL and stubbed identically on both sides
   (Fetch/AddUserEntry/Add + ours-only GetTlkTable/default-ctor, per
   c47b150 waivers 4/5); the list fixture sits at this+0x20 on both
   (c47b150 waiver 6) and the walk is real and read-only
   (c47b150 waiver 7).
3. AnnounceAreaMapNote/SendAreaMapNoteToServer are stubbed
   inline_ok=True on BOTH sides: the exe builds by-value CString
   temps through the reserve-then-construct idiom (copy ctor
   0x7FC98F, listing 0x47b413) and destroys them, while ours pushes
   its param refs directly -- raw arg classification is incomparable;
   their presence is proven by the COMPARED GetBaldurMessage stub on
   every arm that reaches them plus the same exit path.  The
   exe-side CString copy-ctor stub runs action 'assign_ecx': it
   fabricates the by-value temp (temp.m_pchData = the source slot's
   m_pchData word), which the probe's matched-note GetLength header
   probe (mov ecx,[temp]; mov eax,[ecx-8], 0x47b209) really reads --
   a plain inline_ok stub would leave the temp garbage.  ours' build
   copies the by-value CString inline (no out-of-line ctor call, no
   nRefs bump on the planted header), so the call stays one-sided
   inline_ok.
4. GetBaldurMessage is compared (NOT inline_ok): receiver = the
   planted g_pBaldurChitin block on both sides (exe derefs 0x8CF6DC
   at 0x47b407, ours 0xec71a4); the scripted return is a FIXED
   constant on both sides (GBM_RET) -- a planted CBaldurMessage block
   would land at different per-side BLK offsets under the shared
   per-set bump budget and could never compare, and the value is only
   consumed by the masked receiver args of the inline_ok Send/
   Announce stubs.  CSound ctor/dtor (exe 0x7A8BB0/0x7A8E20) are
   compared like c47b150 waiver 4 -- both sides really construct one
   for the STR_RES local before the conn gate.
5. CBaldurChitin announce-byte divergence: exe reads
   [g_pBaldurChitin+0x488C] (listing 0x47b3ab), ours
   [g_pBaldurChitin+0x48D8] (+0x4C, ours 0x539937).  Read-only; each
   side's planted baldur block carries the byte at its own offset, so
   the BRANCH compares, the byte address does not (kept divergence,
   noted in the run report).
6. ours-only stubs: CString default ctor (the exe inlines the empty
   init from its global, c47b150 waiver 4 precedent) and
   CBaldurChitin::GetTlkTable scripted to chitin+0x1CA8 -- the exe
   inlines lea ecx,[edx+0x1D06] for the CTlkFileOverride::Add
   receiver (listing 0x47b447) while ours calls GetTlkTable and loads
   +0x84 m_override; receiver masked on Add/AddUserEntry/Fetch
   either way (c47b150 waiver 5).
7. By-value szNote ABI identical (c47b150 waiver 2): the 4-byte
   CString slot IS m_pchData on both sides, fake CStringData header
   planted once; the param dtor stub is inline_ok on both.  The
   szNote& slot (arg 3) is dereferenced only by the copy-ctor stub
   (assign_ecx reads its one m_pchData word); the area CString slot
   (arg 0) is never dereferenced on any covered path -- it is a
   passthrough arg to the masked Send/Announce stubs -- so both
   carry planted CStringData fixtures ('val').
8. ours' /GS epilogue __security_check_cookie left UNSTUBBED
   (c47b150 waiver 8); exe function carries no cookie.
"""

import struct

# exe listing literals (0x47B330 listing; see docs/evidence/47B330.md).
EXE_LIST = 0x20        # m_areaNoteList base: head +4, count +0xC
EXE_FETCH = 0x7B5690   # CTlkFileOverride::Fetch
EXE_AUE = 0x7B58D0     # CTlkFileOverride::AddUserEntry
EXE_ADD = 0x7B5B10     # CTlkFileOverride::Add
EXE_SND = 0x7A8BB0     # CSound::CSound
EXE_SNDD = 0x7A8E20    # CSound::~CSound
EXE_CTC = 0x7FCD07     # CString::operator=(const CString&)
EXE_CTD = 0x7FCC1A     # CString_Destruct
EXE_CC = 0x7FC98F      # CString::CString(const CString&) (temp idiom)
EXE_GBM = 0x425CA0     # CBaldurChitin::GetBaldurMessage
EXE_ANN = 0x43A5C0     # CBaldurMessage::AnnounceAreaMapNote
EXE_SEND = 0x43A210    # CBaldurMessage::SendAreaMapNoteToServer
EXE_G_PCHITIN = 0x8CF6D8   # g_pChitin
EXE_BALDUR = 0x8CF6DC  # g_pBaldurChitin

NOTE_SX = 10
NOTE_SY = 20              # probe's startY argument, per (startX, startY)
GBM_RET = 0x00102030      # scripted GetBaldurMessage return (waiver 4)
NOTE_STRREF = 0x55AA55AA   # planted m_note (compared through Fetch's arg)
NOTE_FLAGS = 0x11111111    # planted m_dwflags (overwritten on every hit)
NEW_FLAGS = 0xABCD1234     # dwFlags argument
ADD_RET = 0xBEEF           # scripted CTlkFileOverride::Add return
USER_STRREF = 0x1234       # strRef argument on host-aue
LEN = 5                    # szNote length in every included set

CASE = {
    'name': 'CGameAreaNotes::Add',
    'short': 'map-note Add: conn/host/announce gates, probe-hit exit, '
             'Send + announce arms, init-grid arm to the conn exit; '
             'UI tails + probe-miss new+copy tail excluded (waiver 1)',
    'exe': 0x47B330,
    'ours': ('map', '?Add@CGameAreaNotes@@QAEXVCString@@GG0II@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAreaNotes',
    'this_size': 0x90,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'fetch': EXE_FETCH,
        'fetch_ours': ('map', '?Fetch@CTlkFileOverride@@QAEEIAAUSTR_RES@@@Z'),
        'aue': EXE_AUE,
        'aue_ours': ('map', '?AddUserEntry@CTlkFileOverride@@QAEXIAAUSTR_RES@@@Z'),
        'add': EXE_ADD,
        'add_ours': ('map', '?Add@CTlkFileOverride@@QAEIABVCString@@@Z'),
        'snd': EXE_SND,
        'snd_ours': ('map', '??0CSound@@QAE@XZ'),
        'sndd': EXE_SNDD,
        'sndd_ours': ('map', '??1CSound@@UAE@XZ'),
        'ctc': EXE_CTC,
        'ctc_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'ctd': EXE_CTD,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'cc': EXE_CC,
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'gbm': EXE_GBM,
        'gbm_ours': ('map', '?GetBaldurMessage@CBaldurChitin@@QAEPAVCBaldurMessage@@XZ'),
        'ann': EXE_ANN,
        'ann_ours': ('map', '?AnnounceAreaMapNote@CBaldurMessage@@QAEEVCString@@GG0II@Z'),
        'send': EXE_SEND,
        'send_ours': ('map', '?SendAreaMapNoteToServer@CBaldurMessage@@QAEEVCString@@GG0II@Z'),
        'pchitin': EXE_G_PCHITIN,
        'pchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitin': EXE_BALDUR,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'gtt_ours': ('map', '?GetTlkTable@CBaldurChitin@@QAEAAVCTlkTable@@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    # run_case builds BOTH sides under one per-set bump budget
    # (BLK_PTR is reset per set, not per side), so keep allocations
    # tight: chitin only carries the conn/host bytes (+0x1032/33);
    # the announce byte at +0x488C (exe) / its PDB offset (ours) lands in
    # mapped scratch past the 0x2000 baldur block -- both sides have
    # the identical layout (waiver 5) and nothing else touches those
    # addresses.
    chitin = blk_alloc(0x1040)
    baldur = blk_alloc(0x2000)
    this = blk_alloc(CASE['this_size'])

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('area', blk_alloc(4), 4, 'val'),
                 ('sx', blk_alloc(4), 4, 'val'),
                 ('sy', blk_alloc(4), 4, 'val'),
                 # waiver 7: by-value szNote, the slot IS m_pchData.
                 ('sz', blk_alloc(4), 4, 'val'),
                 ('flags', blk_alloc(4), 4, 'val'),
                 ('strref', blk_alloc(4), 4, 'val')])
    m.set_arg('sx', 0, struct.pack('<H', inp['sx']))
    m.set_arg('sy', 0, struct.pack('<H', inp['sy']))
    m.set_arg('flags', 0, struct.pack('<I', inp['flags']))
    m.set_arg('strref', 0, struct.pack('<I', inp['strref'] & 0xFFFFFFFF))

    # fake CStringData + text for the by-value szNote param (waiver
    # 7, dereferenced only by the copy-ctor stub) and for the by-value
    # area CString slot (arg 0, passthrough to masked Send/Announce,
    # waiver 7).
    hdr = blk_alloc(12 + LEN + 1)
    m.uc.mem_write(hdr, struct.pack('<iii', 1, LEN, LEN + 1))
    m.uc.mem_write(hdr + 12, b'NOTE!\0\0\0')
    m.set_arg('sz', 0, struct.pack('<I', hdr + 12))
    hdr2 = blk_alloc(12 + LEN + 1)
    m.uc.mem_write(hdr2, struct.pack('<iii', 1, LEN, LEN + 1))
    m.uc.mem_write(hdr2 + 12, b'AREA!\0\0\0')
    m.set_arg('area', 0, struct.pack('<I', hdr2 + 12))

    # per-side globals (waivers 3/5): g_pChitin and g_pBaldurChitin
    # both point into the planted blocks; the conn/host bytes and the
    # announce byte go to each side's own (divergent) offsets.
    m.uc.mem_write(a('pchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('chitin'), struct.pack('<I', baldur))
    m.uc.mem_write(chitin + 0x1032, struct.pack('<B', inp['conn']))
    m.uc.mem_write(chitin + 0x1033, struct.pack('<B', inp['host']))
    # ours-side offset read live from the PDB: the literal 0x48D8 went
    # stale when CFile shrank to its exe 0x10 layout (CTlkTable embeds
    # CFile-derived members ahead of m_cBaldurMessage).
    if side == 'orig':
        ann_off = 0x488C
    else:
        import layout
        from pathlib import Path
        ann_off = layout.nested_offset(
            Path(pe.path).with_suffix('.pdb'), 'CBaldurChitin',
            ('m_cBaldurMessage', 'm_bInOnAreaMapNoteAnnounce'))
    m.uc.mem_write(baldur + ann_off, struct.pack('<B', inp['ann']))

    # initialized gate this+0x4.
    m.uc.mem_write(this + 4, struct.pack('<I', inp['gate']))

    # initialized-arm fixture (sets init-grid-*): m_ptCellSize (+8) /
    # m_ptButtonSize (+0x18) for the real GetGridSquare call, and a
    # 4x4 grid at this+0 whose every cell reads id -1 (one shared row
    # block) so ANY computed square lands on a miss regardless of
    # which side's arithmetic; a sq divergence still shows through the
    # compared out-CPoint stack writes.
    if inp['gate']:
        row = blk_alloc(16)
        m.uc.mem_write(row, b'\xff' * 16)
        grid = blk_alloc(16)
        m.uc.mem_write(grid, struct.pack('<4I', row, row, row, row))
        m.uc.mem_write(this + 0x0, struct.pack('<I', grid))
        m.uc.mem_write(this + 0x8, struct.pack('<ii', 20, 20))
        m.uc.mem_write(this + 0x18, struct.pack('<ii', 2, 2))

    # engine-map compare (exe listing 0x47b5d6-0x47b5e7): both
    # operands are CBaldurChitin members at identical offsets on both
    # sides (exe [baldur+0x3c4] pActiveEngine vs [baldur+0x1c74]
    # m_pEngineMap; ours static_assert-verified 0x3c4 / header 0x1c74).
    m.uc.mem_write(baldur + 0x3C4,
                   struct.pack('<I', inp.get('eng_a', 0)))
    m.uc.mem_write(baldur + 0x1C74,
                   struct.pack('<I', inp.get('eng_b', 0)))

    # m_areaNoteList at this+0x20 on both sides (waiver 2, c47b150
    # waiver 6 fixture).
    def _note(sx, sy):
        n = blk_alloc(0x34)
        m.uc.mem_write(n, struct.pack('<HHIII', sx, sy, NOTE_STRREF,
                                      NOTE_FLAGS, 0) + bytes(0x34 - 16))
        return n

    def _node(data):
        node = blk_alloc(12)
        m.uc.mem_write(node, struct.pack('<III', 0, 0, data))
        return node

    prev = None
    for sx, sy in inp['notes']:
        node = _node(_note(sx, sy))
        if prev is None:
            m.uc.mem_write(this + EXE_LIST + 4, struct.pack('<I', node))
        else:
            m.uc.mem_write(prev, struct.pack('<I', node))
        prev = node
    m.uc.mem_write(this + EXE_LIST + 0xC, struct.pack('<I', inp['count']))

    m.add_stub({'name': 'CTlkFileOverride::Fetch', 'kind': 'code',
                'addr': a('fetch'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [0, None, 0],
                'default': {'ret': inp['fetch']}})
    m.add_stub({'name': 'CTlkFileOverride::AddUserEntry', 'kind': 'code',
                'addr': a('aue'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [0, None, 0]})
    m.add_stub({'name': 'CTlkFileOverride::Add', 'kind': 'code',
                'addr': a('add'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': ADD_RET}})
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code', 'addr': a('snd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code', 'addr': a('sndd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CString::operator=(const CString&)',
                'kind': 'code', 'addr': a('ctc'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0], 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('ctd'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'inline_ok': True})
    # waiver 3: the copy-ctor stub FABRICATES the by-value temp
    # (assign_ecx: temp.m_pchData = [src]) -- the probe's GetLength
    # header probe reads it, and ours inlines its copy one-sided.
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': a('cc'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'inline_ok': True,
                'action': 'assign_ecx'})
    # waiver 4: GetBaldurMessage compared -- receiver + scripted ret
    # are the planted blocks on both sides.
    m.add_stub({'name': 'CBaldurChitin::GetBaldurMessage', 'kind': 'code',
                'addr': a('gbm'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [0],
                'default': {'ret': GBM_RET}})
    # waiver 3: announce/send dropped from the compared stream.
    m.add_stub({'name': 'CBaldurMessage::AnnounceAreaMapNote', 'kind': 'code',
                'addr': a('ann'), 'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                'arg_masks': [0] * 7, 'inline_ok': True})
    m.add_stub({'name': 'CBaldurMessage::SendAreaMapNoteToServer',
                'kind': 'code', 'addr': a('send'), 'conv': 'thiscall',
                'nargs': 6, 'pop': 24, 'arg_masks': [0] * 7,
                'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': a('cto'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'inline_ok': True})
        # waiver 6: GetTlkTable out-of-line vs exe's inline +0x1D06.
        m.add_stub({'name': 'CBaldurChitin::GetTlkTable', 'kind': 'code',
                    'addr': a('gtt'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': chitin + 0x1CA8}})
    return m


SETS = {
    # conn != 1 -> common region, this+0x4 == 0, probe HIT (Fetch hit:
    # m_dwflags stored on the note, AddUserEntry on the planted
    # m_note).
    'probe-hit': dict(conn=0, host=0, ann=0, gate=0,
                      notes=[(NOTE_SX, NOTE_SY)], count=1,
                      sx=NOTE_SX, sy=NOTE_SY, flags=NEW_FLAGS,
                      strref=-1, fetch=1),
    # probe walk iterates a non-matching first node (waiver 2).
    'probe-hit-second': dict(conn=0, host=0, ann=0, gate=0,
                             notes=[(1, 1), (NOTE_SX, NOTE_SY)], count=2,
                             sx=NOTE_SX, sy=NOTE_SY, flags=NEW_FLAGS,
                             strref=-1, fetch=1),
    # conn == 1, host == 0, announce == 0 -> the client Send arm,
    # straight to the teardown from there.
    'client-send': dict(conn=1, host=0, ann=0, gate=0,
                        notes=[], count=0,
                        sx=NOTE_SX, sy=NOTE_SY, flags=NEW_FLAGS,
                        strref=-1, fetch=1),
    # conn == 1, host == 0, announce != 0 -> Send suppressed, common
    # region, probe HIT.
    'announce-active': dict(conn=1, host=0, ann=1, gate=0,
                            notes=[(NOTE_SX, NOTE_SY)], count=1,
                            sx=NOTE_SX, sy=NOTE_SY, flags=NEW_FLAGS,
                            strref=-1, fetch=1),
    # host arm, strRef == -1 -> CTlkFileOverride::Add (scripted
    # ADD_RET) + announce temps, then probe HIT.
    'host-add': dict(conn=1, host=1, ann=0, gate=0,
                     notes=[(NOTE_SX, NOTE_SY)], count=1,
                     sx=NOTE_SX, sy=NOTE_SY, flags=NEW_FLAGS,
                     strref=-1, fetch=1),
    # host arm, strRef != -1 -> AddUserEntry(strRef), then probe HIT.
    'host-aue': dict(conn=1, host=1, ann=0, gate=0,
                     notes=[(NOTE_SX, NOTE_SY)], count=1,
                     sx=NOTE_SX, sy=NOTE_SY, flags=NEW_FLAGS,
                     strref=USER_STRREF, fetch=1),
    # gate=1 initialized arm, conn=0: GetGridSquare (real both sides)
    # -> grid read id==-1 -> pActiveEngine != m_pEngineMap -> probe
    # MISS -> szNote length>0 -> m_cAreaNote staging +
    # CTlkFileOverride::Add -> conn==0 exits before any UI walk
    # (waiver 1's UI tails stay excluded).  (32,48) with button (2,2)
    # -> square (2,3); the (10,20) note misses.
    'init-grid-miss': dict(conn=0, host=0, ann=0, gate=1,
                           notes=[(NOTE_SX, NOTE_SY)], count=1,
                           sx=32, sy=48, flags=NEW_FLAGS,
                           strref=-1, fetch=1,
                           eng_a=0x11110000, eng_b=0x22220000),
    # same, but pActiveEngine == m_pEngineMap -> the je 0x47b627
    # skip-probe arm: straight to the szNote-length gate, staging,
    # Add, conn exit; the probe call site never fires.
    'init-grid-engine': dict(conn=0, host=0, ann=0, gate=1,
                             notes=[(NOTE_SX, NOTE_SY)], count=1,
                             sx=32, sy=48, flags=NEW_FLAGS,
                             strref=-1, fetch=1,
                             eng_a=0x66660000, eng_b=0x66660000),
    # same square but the note list MATCHES (32,48): engine != ->
    # probe HIT -> field_8E=1 (exe 0x47b613) and out; the szNote
    # gate/staging/Add tail never runs.
    'init-grid-hit': dict(conn=0, host=0, ann=0, gate=1,
                          notes=[(32, 48)], count=1,
                          sx=32, sy=48, flags=NEW_FLAGS,
                          strref=-1, fetch=1,
                          eng_a=0x11110000, eng_b=0x22220000),
}
