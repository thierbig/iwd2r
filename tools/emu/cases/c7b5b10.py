"""0x7B5B10 CTlkFileOverride::Add(const CString&).

Allocate the next free user strref.  exe (0x7B5B10-0x7B5C1F, ret 4,
returns the strref in eax): probe loop 0x7B5B29-0x7B5B34 (esi starts
0x2DC6BF; inc then FindKey 0x7B6140 until it returns NULL -- first
candidate 3000000), operator new(0x1C) 0x7FC95B (0x7B5B3C) zeroed
volume/pitch/offset, dwFlags = word [0x85dd72] (the ENTRY_HAVE_TEXT
constant -- no strcmp here), then the m_header/m_text m_bOpen gates
(0x7B5B5D/0x7B5B68 -- closed files: skip everything, delete the probe
entry 0x7FC984, return the strref).  Found strref: the exe's Remove is
inlined at 0x7B5B76-0x7B5BB8 (FindKey again, gates re-check, third
FindKey, dwFlags |= 0x8000, RemoveString 0x7B6500 on HAVE_TEXT).
Then operator new(0x1C) 0x7B5BBF + 7-dword rep movsd copy (0x7B5BC6-
0x7B5BCF), strcmp(sText.m_pchData, "") 0x7E7A54 (0x7B5BDD) gates
AddString 0x7B62A0 (0x7B5BF1) -> [copy+0x18], [copy] = strref
(0x7B5C02), AddKey 0x7B6070 (0x7B5C04), delete the probe entry
(0x7B5C0E), return the strref.
Ours (src/CTlkFileOverride.cpp Add): field-for-field identical; ours'
Remove runs out-of-line (same observable stream) and the empty-string
guard goes through ours' out-of-line CStringCompare (compat
CString operator!=, mfc_string.h:167) -- stubbed with the exe's CRT
strcmp under one 'strcmp'-action stub pair, inline_ok (each side's ""
literal address differs; the compared verdict is the AddString call /
offsetToStr write).  ours' 7-dword copy is a real memcpy -> its IAT
slot is bound inline_ok harmlessly.

Fixture: this = 0x4C CTlkFileOverride with REAL FindKey on both sides
-- m_ppEntries at +0x12 -> a 60-slot array, m_nEntryCount +0x16 = 60,
one planted entry at ITS home slot (strId%60) with dwFlags/offsetToStr
so the probe loop terminates natively and the returned strref (which
IS the probe outcome) is compared as the u32 return.  AddString's ret
becomes the compared offsetToStr of the copied entry.  Sets cover
early/late hit, closed-files early return, and empty-text.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CTlkFileOverride::Add',
    'short': 'TlkFileOverride::Add',
    'exe': 0x7B5B10,
    'ours': ('map', '?Add@CTlkFileOverride@@QAEIABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CTlkFileOverride',
    'this_size': 0x4C,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'lock_ours': ('map', '?s_tlkFileLock@@3VCCriticalSection@@A'),
        'rs': 0x7B6500,   # CTlkFileOverrideText::RemoveString
        'rs_ours': ('map', '?RemoveString@CTlkFileOverrideText@@QAEXI@Z'),
        'as': 0x7B62A0,   # CTlkFileOverrideText::AddString
        'as_ours': ('map', '?AddString@CTlkFileOverrideText@@QAEIABVCString@@@Z'),
        'ak': 0x7B6070,   # CTlkFileOverrideHeader::AddKey
        'ak_ours': ('map', '?AddKey@CTlkFileOverrideHeader@@QAEHPAVCTlkFileOverrideHeaderEntry@@@Z'),
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'dl': 0x7FC984,
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'sc': 0x7E7A54,   # exe CRT strcmp (in-image VC6 CRT)
        'sc_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'mc_ours': ('import', 'memcpy'),   # ours' entry copy
    },
}

COUNT = 60


LOCKVT = 0x61000200  # fake CCriticalSection vtable (ours, planted)
LOCKL = 0x61000210   # ... slot 1 = Lock
LOCKU = 0x61000220   # ... slot 2 = Unlock


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    arr = blk_alloc(4 * COUNT)
    hit = blk_alloc(0x1C)      # the entry the probe loop terminates on
    blob = blk_alloc(32)
    txtcell = blk_alloc(4)     # the CString& arg cell -> blob

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('txt', txtcell, 4, 'ref')])

    m.add_stub({'name': 'RemoveString', 'kind': 'code', 'addr': a('rs'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None]})
    m.add_stub({'name': 'AddString', 'kind': 'code', 'addr': a('as'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None],
                'default': {'ret': inp['asret']}})
    m.add_stub({'name': 'AddKey', 'kind': 'code', 'addr': a('ak'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None]})
    m.add_stub({'name': 'operator new', 'kind': 'code', 'addr': a('nw'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': a('dl'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'free'})
    # empty-string guard (see header): one compared verdict downstream
    m.add_stub({'name': 'strcmp', 'kind': 'code', 'addr': a('sc'),
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'action': 'strcmp', 'inline_ok': True})
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        assert layout.nested_offset(pdb, 'CTlkFileOverride',
                                    ('m_header',)) == 0x8
        assert layout.nested_offset(pdb, 'CTlkFileOverride',
                                    ('m_header', 'm_ppEntries')) == 0x1A
        assert layout.nested_offset(pdb, 'CTlkFileOverride',
                                    ('m_header', 'm_nEntryCount')) == 0x1E
        assert layout.nested_offset(pdb, 'CTlkFileOverride',
                                    ('m_text',)) == 0x36
        assert layout.nested_offset(pdb, 'CTlkFileOverride',
                                    ('m_text', 'm_bOpen')) == 0x4A
        assert layout.our_offsets(
            pdb, 'CTlkFileOverrideHeaderEntry')['offsetToStr'][0] == 0x18
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': a('mc'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'copy', 'inline_ok': True})

    # gates
    m.uc.mem_write(this + 0x18, struct.pack('<B', inp['open']))
    m.uc.mem_write(this + 0x4A, struct.pack('<B', inp['open']))
    # hash table: m_ppEntries -> 60 slots, m_nEntryCount = 60
    m.uc.mem_write(this + 0x1A, struct.pack('<I', arr))
    m.uc.mem_write(this + 0x1E, struct.pack('<I', COUNT))
    m.uc.mem_write(arr + 4 * (inp['sid'] % COUNT), struct.pack('<I', hit))
    m.uc.mem_write(hit, struct.pack('<II', inp['sid'], inp['flg']))
    m.uc.mem_write(hit + 0x18, struct.pack('<I', 0x100))
    # the CString& arg: cell -> CStringData blob
    txt = inp['txt']
    m.uc.mem_write(blob, struct.pack('<iii', 1, len(txt), 16) +
                   txt.encode() + b'\0')
    m.uc.mem_write(txtcell, struct.pack('<I', blob))
    if side == 'ours':
        # ours-only: the entry functions hold s_tlkFileLock (deviation,
        # docs/evidence/7B5690.md). The emu runs no static ctors, so plant
        # a fake vtable over the static and stub its virtuals, as c7b5a50
        # does.
        for slot, addr, nargs in (('Lock', LOCKL, 1), ('Unlock', LOCKU, 0)):
            m.add_stub({'name': 'CCriticalSection::' + slot, 'kind': 'code',
                        'addr': addr, 'conv': 'thiscall', 'nargs': nargs,
                        'pop': 4 * nargs, 'arg_masks': [0] * (nargs + 1),
                        'ret': 1, 'inline_ok': True})
        m.uc.mem_write(addrs['lock_ours'], struct.pack('<I', LOCKVT))
        for off, tgt in ((0x4, LOCKL), (0x8, LOCKU)):
            m.uc.mem_write(LOCKVT + off, struct.pack('<I', tgt))
    return m


SETS = {
    # hit at the first candidate+5 (slots 0-4 NULL): full stream
    'found-early': dict(sid=3000005, flg=0x1, open=1, txt='HELLO',
                        asret=0x200),
    # 64 misses before the hit: same stream, later strref
    'found-late': dict(sid=3000064, flg=0x1, open=1, txt='HELLO',
                       asret=0x300),
    # closed override files: probe still runs, then the early return
    # (new + delete only, no AddKey/AddString/RemoveString)
    'closed': dict(sid=3000005, flg=0x1, open=0, txt='HELLO',
                   asret=0x200),
    # hit, but empty text: no AddString, copied offsetToStr stays 0,
    # tombstone arm skipped (dwFlags 0)
    'found-empty-text': dict(sid=3000005, flg=0x0, open=1, txt='',
                             asret=0x200),
}
