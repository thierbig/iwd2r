"""emu case 0x47B150 CGameAreaNotes::sub_47B150.

Map-note square probe: walks m_areaNoteList for a note whose
(m_startX, m_startY) BOTH match the WORD args (the exe reads [edi] and
[edi+2] with two cmps, listing 0x47b1b2-0x47b1bb; ours used to OR them
-- fixed in 4ecd1a513 with a unit test).  On a hit with a non-empty
szNote it stores dwFlags into the note, then CTlkFileOverride::Fetch
on the note's m_note: Fetch hit -> strRes.szText = szNote +
AddUserEntry(m_note); Fetch miss x strRef == -1 -> m_note =
Add(&szNote); Fetch miss x strRef != -1 -> AddUserEntry(strRef) +
m_note = strRef.  BOOL return (1 hit, 0 miss).

Waivers:

1. SCOPE -- the szNote.GetLength()==0 arm is excluded.  There the exe
   calls operator_delete 0x7FC984 + real MFC CPtrList::RemoveAt
   0x7FB3E3, whose CObList::FreeNode 0x7FBE35 RECYCLES the node
   (m_pNodeFree chain writes, count--, RemoveAll at 0) while ours'
   compat CList::RemoveAt deletes the one news'd node -- allocation
   SHAPE, owned by parked/clist-recycle (c477550 waiver 1 precedent;
   compat/mfc_list.h is frozen for this branch).  The arm is pinned by
   the unit test instead.  Every other path is covered: empty list,
   miss-x, miss-y (the AND fix itself), Fetch hit, Fetch miss -> Add
   (strRef -1), Fetch miss -> AddUserEntry (strRef N), and second-node
   walk iteration.  All included sets pass a len-5 szNote, so the
   excluded arm never fires.
2. By-value CString param ABI: IDENTICAL on both sides.  The 4-byte
   compat CString (bare m_pchData, no virtuals) is passed inline in
   the arg slot and the callee destructs that stack copy in place:
   exe `mov ecx,[esp+0x8c]; mov eax,[ecx-8]` length probe (listing
   0x47b209) / `lea ecx,[esp+0x8c]` in-place dtor (0x47b1df); ours
   `mov eax,[ebp+0x10]; cmp [eax-0x8],0` (0x53b3bf) /
   `lea ecx,[ebp+0x10]` (0x53b397).  Fixture mode 'val' on BOTH sides
   holding the planted m_pchData.  The param dtor is stubbed
   inline_ok=True on both (waiver 4), so the destroy shape is not
   compared (ours' stub also silences the compat Release()
   std::free(Header()) that would otherwise run on the planted
   buffer).
3. GetLength probe is REAL on both sides: exe `mov ecx,[esp+0x8c];
   mov eax,[ecx-8]` (listing 0x47b209-0x47b213), ours header-inline
   Header()->nDataLength -- both read nDataLength at data-8 of the
   SAME planted fake CStringData (nRefs at -12, nDataLength -8,
   nAllocLength -4; compat/mfc_string.h shape == VC6).  No stub
   involved.
4. CString ops stubbed inline_ok=True on both sides (c42fa60 waivers
   9/10 precedent): operator=(const CString&) 0x7FCD07/map (fully
   masked -- presence not compared), CString dtor 0x7FCC1A/map, and
   ours-only default CString ctor (the exe inlines its empty-init
   from global 0x8C1758, listing 0x47b16d).  CSound ctor/dtor are NOT
   inline_ok: both sides really construct one CSound for the STR_RES
   local before the gate (exe 0x7a8bb0, listing 0x47b187) and
   destruct it on every exit (0x7a8e20), so the pair is compared.
5. Tlk override receiver: the exe inlines g_pBaldurChitin+0x1D06
   (listing 0x47b24a `lea ecx,[edx+0x1d06]`); ours computes
   GetTlkTable().m_override -- an out-of-line call (map 0x48dd20,
   body `return m_cTlkTable`) stubbed inline_ok=True with a scripted
   return of chitin+0x1CA8 so the caller's +0x84 m_override load
   stays inside the planted chitin block; the receiver (whatever the
   load yields) is masked on Fetch/AddUserEntry/Add.  The strref
   argument of
   Fetch/AddUserEntry is COMPARED (exe pushes [edi+4], ours
   pNote->m_note -- the planted m_note).  Add's and operator='s const&
   arguments are masked (both sides push the same logical object, the
   szNote arg slot; the classification differs -- exe arg area vs
   ours' stack frame).
6. List fixture: m_areaNoteList sits at this+0x20 on BOTH sides (ours
   header literal, exe listing head [ebp+0x24] / count [ebp+0x2C]);
   compat CList layout {vptr, head+4, tail+8, count+0xC} == the exe's
   CPtrList, and nodes are {pNext, pPrev, data} on both (c477550
   waiver 2 precedent).  CAreaUserNote offsets +0/+2/+4/+8 are
   identical (FileFormat.h vs the listing's edi reads), so the heap
   writes on the note (m_dwflags +8 in every hit set; m_note +4 with
   the scripted Add return 0xBEEF in hit-add, listing 0x47b2aa) are
   compared directly -- no field_map.
7. The walk itself is REAL and read-only on both sides (exe
   esi=[ebp+0x24], data [esi+8], next [esi], listing
   0x47b198-0x47b1bf; ours inlines compat GetAt/GetNext), so each
   side takes its own branches; 'hit-second' iterates a
   non-matching first node and matches the second.  The count gate
   (exe `test eax,eax; jle`, ours GetCount()) reads the planted
   [this+0x2C] for real.
8. ours' /GS epilogue calls __security_check_cookie (0xb96e14 in our
   image; the exe function carries no cookie at all -- listing entry
   0x47b150 has no cookie load).  It is left UNSTUBBED, so it is not
   in the compared call stream; the emulator just runs it natively --
   the prologue/epilogue xor pair leaves ecx == the untouched cookie
   global, it is a leaf and writes nothing.
"""

import struct

# exe listing literals (0x47B150 listing, /tmp/t87nsb9w/x47B150.txt).
EXE_LIST = 0x20        # m_areaNoteList base: head +4, count +0xC
EXE_FETCH = 0x7B5690   # CTlkFileOverride::Fetch
EXE_AUE = 0x7B58D0     # CTlkFileOverride::AddUserEntry
EXE_ADD = 0x7B5B10     # CTlkFileOverride::Add
EXE_SND = 0x7A8BB0     # CSound::CSound (callgraph truth, not 0x7A8C90)
EXE_SNDD = 0x7A8E20    # CSound::~CSound
EXE_CTC = 0x7FCD07     # CString::operator=(const CString&)
EXE_CTD = 0x7FCC1A     # CString_Destruct
EXE_BALDUR = 0x8CF6DC  # g_pBaldurChitin

NOTE_SX = 10
NOTE_SY = 20
NOTE_STRREF = 0x55AA55AA   # planted m_note (compared through Fetch's arg)
NOTE_FLAGS = 0x11111111    # planted m_dwflags (overwritten on every hit)
NEW_FLAGS = 0xABCD1234     # dwFlags argument
ADD_RET = 0xBEEF           # scripted CTlkFileOverride::Add return
USER_STRREF = 0x1234       # strRef argument on hit-user
LEN = 5                    # szNote length in every included set

CASE = {
    'name': 'CGameAreaNotes::sub_47B150',
    'short': 'map-note square probe (AND match, fix 4ecd1a513): '
             'Fetch hit / Add / AddUserEntry arms; len==0 delete arm '
             'excluded (waiver 1, unit test pins it)',
    'exe': 0x47B150,
    'ours': ('map', '?sub_47B150@CGameAreaNotes@@QAEHGGVCString@@II@Z'),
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
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'gtt_ours': ('map', '?GetTlkTable@CBaldurChitin@@QAEAAVCTlkTable@@XZ'),
        'chitin': EXE_BALDUR,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    chitin = blk_alloc(0x2000)  # covers the +0x1D2C m_override load
    this = blk_alloc(CASE['this_size'])

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sx', blk_alloc(4), 4, 'val'),
                 ('sy', blk_alloc(4), 4, 'val'),
                 # waiver 2: identical by-value ABI, the slot IS
                 # m_pchData on both sides.
                 ('sz', blk_alloc(4), 4, 'val'),
                 ('flags', blk_alloc(4), 4, 'val'),
                 ('strref', blk_alloc(4), 4, 'val')])
    m.set_arg('sx', 0, struct.pack('<I', inp['sx']))
    m.set_arg('sy', 0, struct.pack('<I', inp['sy']))
    m.set_arg('flags', 0, struct.pack('<I', inp['flags']))
    m.set_arg('strref', 0, struct.pack('<I', inp['strref'] & 0xFFFFFFFF))

    # fake CStringData + text for the szNote param, waiver 3 (same
    # plant for both sides; the slot content is identical too).
    hdr = blk_alloc(12 + LEN + 1)
    m.uc.mem_write(hdr, struct.pack('<iii', 1, LEN, LEN + 1))
    m.uc.mem_write(hdr + 12, b'NOTE!\0\0\0')
    m.set_arg('sz', 0, struct.pack('<I', hdr + 12))

    # chitin chain (waiver 5): each side reads its own global, the
    # Fetch/AddUserEntry/Add receivers are masked.
    m.uc.mem_write(a('chitin'), struct.pack('<I', chitin))

    # m_areaNoteList at this+0x20 on both sides (waiver 6).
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
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': a('cto'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'inline_ok': True})
        # ours calls CBaldurChitin::GetTlkTable out-of-line (map
        # 0x48dd20, body `return m_cTlkTable`); the exe inlines
        # lea ecx,[edx+0x1d06] (listing 0x47b24a).  inline_ok drops
        # it from the compared stream; the scripted return keeps the
        # caller's +0x84 m_override load inside the planted block.
        m.add_stub({'name': 'CBaldurChitin::GetTlkTable', 'kind': 'code',
                    'addr': a('gtt'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': chitin + 0x1CA8}})
    return m


SETS = {
    # count gate: empty list, straight to the FALSE teardown.
    'empty': dict(count=0, notes=[], sx=NOTE_SX, sy=NOTE_SY,
                  flags=NEW_FLAGS, strref=-1, fetch=1),
    # the AND fix (4ecd1a513): each single-coordinate match must MISS.
    'miss-x': dict(count=1, notes=[(NOTE_SX, NOTE_SY)],
                   sx=NOTE_SX + 1, sy=NOTE_SY, flags=NEW_FLAGS,
                   strref=-1, fetch=1),
    'miss-y': dict(count=1, notes=[(NOTE_SX, NOTE_SY)],
                   sx=NOTE_SX, sy=NOTE_SY + 1, flags=NEW_FLAGS,
                   strref=-1, fetch=1),
    # hit x Fetch hit: m_dwflags stored, AddUserEntry on the note's
    # own m_note (0x55AA55AA -- compared through Fetch's arg).
    'hit-fetch': dict(count=1, notes=[(NOTE_SX, NOTE_SY)],
                      sx=NOTE_SX, sy=NOTE_SY, flags=NEW_FLAGS,
                      strref=-1, fetch=1),
    # hit x Fetch miss x strRef == -1: m_note = scripted Add return.
    'hit-add': dict(count=1, notes=[(NOTE_SX, NOTE_SY)],
                    sx=NOTE_SX, sy=NOTE_SY, flags=NEW_FLAGS,
                    strref=-1, fetch=0),
    # hit x Fetch miss x strRef != -1: AddUserEntry + m_note = strRef.
    'hit-user': dict(count=1, notes=[(NOTE_SX, NOTE_SY)],
                     sx=NOTE_SX, sy=NOTE_SY, flags=NEW_FLAGS,
                     strref=USER_STRREF, fetch=0),
    # walk iteration: first node misses, second matches (Fetch hit).
    'hit-second': dict(count=2, notes=[(1, 1), (NOTE_SX, NOTE_SY)],
                       sx=NOTE_SX, sy=NOTE_SY, flags=NEW_FLAGS,
                       strref=-1, fetch=1),
}
