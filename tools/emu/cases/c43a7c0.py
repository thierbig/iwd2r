"""0x43A7C0 CBaldurMessage::OnAnnounceAreaMapNote(INT nMsgFrom, BYTE* pData, DWORD dwSize).

    if (!g_pChitin->cNetwork.m_bConnectionEstablished)    ([0x8CF6D8]+0x1032)
        return FALSE;                                     (exe: stale AL, still 0)
    nOffset = CNetwork::SPEC_MSG_HEADER_LENGTH;           (.data static = 3 on both
                                                           sides -- exe loads it from
                                                           [0x85E670] at run time, ours
                                                           folds the const; no planting)
    nAreaLength = pData[nOffset];                         (wire +3, BYTE)
    CString sArea(pData+nOffset+1, nAreaLength);          (wire +4..)
    nStartX = *(WORD*)(pData+4+nAreaLength);              (wire +4+areaLen)
    nStartY = *(WORD*)(pData+6+nAreaLength);              (wire +6+areaLen)
    nNoteLength = *(DWORD*)(pData+8+nAreaLength);         (wire +8+areaLen)
    CString sNote(pData+12+nAreaLength, nNoteLength);     (wire +12+areaLen..)
    dwFlags    = *(DWORD*)(pData+12+nAreaLength+nNoteLength);
    m_bInOnAreaMapNoteAnnounce = TRUE;                    (this+4, exe 0x43A86C --
                                                           before the temp staging)
    g_pBaldurChitin->GetObjectGame()->GetArea(sArea)->GetAreaNotes()
        ->Add(sArea, nStartX, nStartY, sNote, dwFlags, -1);
    m_bInOnAreaMapNoteAnnounce = FALSE;                   (exe 0x43A8D4 -- after
                                                           Add, before the dtors)
    return TRUE;

The host-announce twin of OnSendAreaMapNote (0x43A470): identical wire decode
and Add chain, plus the m_bInOnAreaMapNoteAnnounce 1->0 window around the Add
(CGameAreaNotes::Add checks it to keep the receiving machine from echoing the
note back to the host; the trailing STRREF is unread, -1 lets Add resolve the
text itself).  The 0x5A sentinel planted at the flag proves both directions:
the guard-false set leaves it untouched on both sides, every add path ends it
at 0 on both sides (set TRUE, then FALSE, around the same four chain calls).

NEEDS-STATE group: the function drives four live objects (chitin guard byte,
baldur chitin, CInfGame, CGameArea, CGameAreaNotes) through two global
pointers, all planted as fixture blocks with the guard offset resolved per
side -- exe literal 0x1032 (= CChitin::cNetwork 0x952 + CNetwork
::m_bConnectionEstablished 0x6E0) vs ours layout.nested_offset(pdb, 'CChitin',
('cNetwork', 'm_bConnectionEstablished')).  dwSize is never read (kept for ABI
fidelity, set to the true wire length 16+areaLen+noteLen).

Comparison surface = the full call chain with wire-derived args: two
CString(char*,int) constructions (interior pData pointer + length, comparable
because blocks are allocated in the same order on both sides), the
GetObjectGame/GetArea/GetAreaNotes/Add chain (Add takes SIX stack args +
receiver, pop 24 -- see docs/evidence/47B330.md), the u8 return, and Add's
scalar args at declared width.  Add's WORD x/y args are masked to 0xFFFF: the
exe loads them with `mov cx/mov ax` (stale upper halves), ours movzx.

Three codegen-shape asymmetries, all stub/compare-level (never restructure
ours to mimic VC6):

* Evaluation order.  VC6 stages ALL THREE by-value CString temporaries
  (0x43A870/8A6/890 -- copy-constructed straight into Add's argument block)
  BEFORE the GetObjectGame->GetArea->GetAreaNotes->Add chain; MSVC 2022
  builds ours' temps at each call site.  C++ leaves argument evaluation
  order unspecified; same 9 calls, same strings, same result.  The
  copy-ctor stub is inline_ok on both sides (drops the 3+3 rows from the
  order-sensitive compare; the locals' construction itself stays pinned by
  the two comparable ctorptrlen rows).
* Uninitialized by-value object slots.  With the ctors stubbed, the CString
  object bytes riding through GetArea's/Add's by-value slots are never
  written by either side.  They are deterministic frame-reuse garbage, and
  each compiler reuses the frame differently: the exe literally overlaps
  its sArea object with the pData arg slot (0x43A7FE `mov [esp+0x34],cl`
  stamps the wire length byte over the stale pData pointer -> the slot
  dword reads blk+0x106), ours' temp lands at the untouched pData slot
  (blk+0x100).  Per the assign_ecx contract the string internals stay out
  of the case by construction, so those slots compare-nothing:
  arg_masks [0] on GetArea's arg1 and Add's arg1/arg4.  What IS compared:
  which stubs run, in what order, with which scalar args.
* Leak asymmetry.  The exe LEAKS the three temporaries -- its two epilogue
  dtors (lea ecx,[esp+0x10] / [esp+0x34] after Add's pop 24) target exactly
  the sNote and sArea locals; no dtor ever runs on the temps.  Ours
  destroys all five (3 temps + 2 locals), which is the correct behavior --
  the CString dtor stub is inline_ok on both sides (2-vs-5 counts, never
  compared; never mimic the leak).

Returns 'u8': TRUE on the add path; the guard-false arm returns with AL=0 on
both sides (exe keeps the guard byte it loaded into AL, ours returns FALSE).
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: resolved live in build().
GUARD_OFF_ORIG = 0x1032   # CChitin::cNetwork + CNetwork::m_bConnectionEstablished

CASE = {
    'name': 'CBaldurMessage::OnAnnounceAreaMapNote',
    'short': 'BaldurMessage::OnAnnounceAreaMapNote',
    'exe': 0x43A7C0,
    'ours': 'CBaldurMessage::OnAnnounceAreaMapNote',
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x88,
    'members': ('m_bInOnAreaMapNoteAnnounce',),
    'field_mapped': True,
    'extra': {'guardchitin_orig': 0x8CF6D8,
              'guardchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
              'gbaldur_orig': 0x8CF6DC,
              'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getgame_orig': 0x40CB10,
              'getgame_ours': ('map', 'CBaldurChitin::GetObjectGame'),
              'getarea_orig': 0x5B7510,
              # full mangled form: CInfGame::GetArea has a SHORT overload too
              'getarea_ours': ('map', '?GetArea@CInfGame@@QAEPAVCGameArea@@VCString@@@Z'),
              'getnotes_orig': 0x43A5B0,
              'getnotes_ours': ('map', 'CGameArea::GetAreaNotes'),
              'add_orig': 0x47B330,
              # full mangled form: CGameAreaNotes::Add() (no-arg) exists too
              # -- our DWORD/STRREF typedefs are unsigned int (I, not K) and
              # the 2nd CString back-refs the first (0)
              'add_ours': ('map', '?Add@CGameAreaNotes@@QAEXVCString@@GG0II@Z'),
              'ctorptrlen_orig': 0x7FA7F5,
              'ctorptrlen_ours': ('map', '??0CString@@QAE@PBDH@Z'),
              'ctorcopy_orig': 0x7FC98F,
              'ctorcopy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ')},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        guard_off = layout.nested_offset(pdb, 'CChitin',
                                         ('cNetwork', 'm_bConnectionEstablished'))
    else:
        guard_off = GUARD_OFF_ORIG
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pdata = blk_alloc(0x40)               # header +3, wire +4..
    dwsize = blk_alloc(4)
    nmsgfrom = blk_alloc(4)
    chitin = blk_alloc(0x1040)            # guard byte lives at +0x1032 (exe)
    baldur = blk_alloc(0x10)
    game = blk_alloc(0x10)
    area = blk_alloc(0x10)
    notes = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nMsgFrom', nmsgfrom, 4, 'val'),
                 ('pByteMessage', pdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp['msgFrom']))
    area_s, note_s = inp['area'], inp['note']
    al, nl = len(area_s), len(note_s)
    wire_len = 16 + al + nl               # never read by either body
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    off = ctx['off'][side]
    m.set_this(off['m_bInOnAreaMapNoteAnnounce'], b'\x5A')   # 1->0 on add paths
    m.uc.mem_write(pdata + 0, b'\x01\x02\x03')               # spec header
    m.uc.mem_write(pdata + 3, struct.pack('<B', al))
    m.uc.mem_write(pdata + 4, area_s)
    m.uc.mem_write(pdata + 4 + al, struct.pack('<H', inp['startX']))
    m.uc.mem_write(pdata + 6 + al, struct.pack('<H', inp['startY']))
    m.uc.mem_write(pdata + 8 + al, struct.pack('<I', nl))
    m.uc.mem_write(pdata + 12 + al, note_s)
    m.uc.mem_write(pdata + 12 + al + nl, struct.pack('<I', inp['flags']))
    m.uc.mem_write(chitin + guard_off,
                   b'\x01' if inp['guard'] else b'\x00')
    m.uc.mem_write(addrs['guardchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', baldur))

    m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                'addr': addrs['getgame_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': game}})
    # arg1 = the by-value CString object slot: never written by either side
    # (stubbed ctors), deterministic frame-reuse garbage per compiler --
    # compare-nothing per the docstring
    m.add_stub({'name': 'CInfGame::GetArea(CString)', 'kind': 'code',
                'addr': addrs['getarea_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': area},
                'arg_masks': [None, 0]})
    m.add_stub({'name': 'CGameArea::GetAreaNotes', 'kind': 'code',
                'addr': addrs['getnotes_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': notes}})
    m.add_stub({'name': 'CGameAreaNotes::Add', 'kind': 'code',
                'addr': addrs['add_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24, 'default': {'ret': 0},
                # args 1/4 = by-value CString object slots (uninitialized
                # stub traffic, mask 0); WORD x/y: exe loads them with
                # mov cx/mov ax (garbage upper halves), ours movzx -- compare
                # at the declared width only
                'arg_masks': [None, 0, 0xFFFF, 0xFFFF, 0, None, None]})
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['ctorptrlen_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    # VC6 stages all 3 temps before the chain, ours builds them at call
    # sites -- C++-unspecified argument evaluation order, inline_ok on both
    # sides (docstring)
    m.add_stub({'name': 'CString::CString(CString const&)', 'kind': 'code',
                'addr': addrs['ctorcopy_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'inline_ok': True})
    # count asymmetry only -- exe leaks the 3 by-value temps (2 dtors), ours
    # destroys them (5)
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    return m


SETS = {
    # guard up, plain area + note
    'set1-normal': dict(guard=True, msgFrom=1, area=b'AR3000',
                        startX=100, startY=200, note=b'Hello note', flags=0x1),
    # guard down: return FALSE, zero stub calls on both sides
    'set2-guard-false': dict(guard=False, msgFrom=2, area=b'AR3000',
                             startX=100, startY=200, note=b'Hello note',
                             flags=0x1),
    # both strings empty: length bytes 0, coords sit at +4, flags at +8
    'set3-empty-strings': dict(guard=True, msgFrom=0, area=b'',
                               startX=0, startY=0, note=b'', flags=0),
    # full-width WORD coords, odd note length, top-bit flags, negative sender
    'set4-edge': dict(guard=True, msgFrom=-2, area=b'AR6104',
                      startX=0x7FFF, startY=0x8000, note=b'Odd len note!',
                      flags=0x80000000),
    # max WORD coords, 20-byte note, INT_MAX flags/sender
    'set5-max-lengths': dict(guard=True, msgFrom=0x7FFFFFFF, area=b'AR1000',
                             startX=0xFFFF, startY=0xFFFF,
                             note=b'x' * 20, flags=0x7FFFFFFF),
}
