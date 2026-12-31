"""emu case 0x7B58D0 CTlkFileOverride::AddUserEntry(strId, strRes).

exe (listing-verified, /tmp dump + idb): gates on m_header.m_bOpen
(this+0x18) and m_text.m_bOpen (this+0x4A) at 0x7B58DA-0x7B58EA, else
`ret 8` at 0x7B59EE.  Open path: FindKey(this+8, strId) 0x7B5901 ->
0x7B6140; if found the Remove body is INLINED here (re-FindKey
0x7B591B, `or [entry+4],0x8000` via or ch,0x80 at 0x7B592B-0x7B5933,
the ENTRY_HAVE_TEXT branch on native word [0x85DD72]=1 at 0x7B5936,
RemoveString(this+0x36, [entry+0x18]) 0x7B5946 -> 0x7B6500).  Then
new(0x1C) 0x7B5956 -> 0x7FC95B, [entry]=strId, and the ENTRY_HAVE_*
flags accumulate in ebx: CStringCompare(m_pchData, "") 0x7B5967 ->
0x7E7A54 (the "" literal at 0x8C5CF8 is 12 zero bytes), win -> ebx =
word [0x85DD72] (=1); CResRef::operator!=(&cSound, "") 0x7B5993 ->
0x78AB40, win -> ebx |= [0x85DD74] (low word 2); one store
`and ebx,0xffff; mov [entry+4],ebx` at 0x7B59A0-0x7B59A6 BEFORE the
CResRef::GetResRef(&cSound, &entry.sndResRef) copy 0x7B59AC ->
0x78AEB0; volume/pitch copies from [strRes+0x54]/[strRes+0x50]
0x7B59B6-0x7B59C5; CStringCompare again 0x7B59D2 -> 0x7E7A54, win ->
AddString(this+0x36, &szText) 0x7B59DC -> 0x7B62A0 and
[entry+0x18]=eax; AddKey(this+8, entry) 0x7B5BE7 -> 0x7B6070; ret 8.

ours (src/CTlkFileOverride.cpp AddUserEntry, rebuilt 0x7E5720 in
/mnt/c/.../iwd2r.map) has the identical shape: the gates as byte
compares, FindKey via ILT 0x4123A0, Remove OUT-OF-LINE via ILT
0x415041 (its real body re-runs FindKey, does `or dword [entry+4],
0x8000`, tests the flag as the immediate `test byte [entry+4],1` --
same records as the exe's inlined copy, so ours' Remove is left
UNSTUBBED and runs for real), operator new via ILT 0x408652, both
CStringCompare calls via ILT 0x4171BB with the per-image "" literal
pushed (exe 0x8C5CF8, ours 0xC494EB -- both first byte 0x00), CResRef
operator!= via ILT 0x40A420, the GetResRef copy via ILT 0x405371,
AddString via ILT 0x41E8AD, AddKey via ILT 0x40EF4D, `ret 8`.  After
the 4b682822b fix ours also stores dwFlags exactly once (cmove-built
edx, `mov [entry+4],edx` at 0x7E5798) before the GetResRef copy at
0x7E579C, matching the exe's single-store sequence.

Stub notes:
1. operator new stubbed `bump_new` on both sides (exe 0x7FC95B / ours
   ??2@YAPAXI@Z, c423210 waiver 2): identical fixed bump order -> the
   new'd entry lands at the same address on both sides, so every raw
   pointer record (entry, entry+8) compares EQUAL.
2. The compare helpers' static "" argument is per-image (arg_cstr --
   c41df20/c424610 precedent, same 0x8C5CF8 literal): arg_cstr derefs
   it to 'cstr:' on each side; the OTHER argument is fixture-blk
   identical.  Each compare's return drives its branch (set-driven
   stub default), mirroring what the real byte compares decide on the
   planted szText.
3. ENTRY_HAVE_TEXT/SOUND live natively in the exe image (bytes at
   0x85DD72..80 verified: 01 00 | 02 00 01 00) and as immediates in
   ours -- no image lane, nothing writes them.
4. The found-entry FindKey return is a pre-filled blk (dwFlags=1 so
   the ENTRY_HAVE_TEXT arm fires; offsetToStr=0x230), so ours' real
   Remove and the exe's inlined copy take the same path on the SAME
   entry.  Entry-body writes are 'blk+0x..' on both sides; the exe's
   ebx flag accumulator lives on its stack and drops (non-strict
   keep), ours' lives in edx.

Second read (listing 0x7B58D0-0x7B59F2 against src/CTlkFileOverride.cpp):
same.  The two gates, the FindKey and the inlined Remove (flags |= 0x8000,
then RemoveString only when the text bit is set), the entry made with new,
strId at +0, the two flags gathered in a register and stored once, the sound
resref copied, volume from +0x54 then pitch from +0x50, the text compare a
second time before AddString, AddKey last.  New sets: each gate closed
alone, each flag alone, neither, and an old entry with the sound bit only or
the 0x8000 bit only (no RemoveString call).  11 sets EQUAL, 25 of 25 blocks.
Not tested: the bodies of the callees (FindKey's second answer is the
stub's), the lock ours takes and the exe does not (deviation, 7B5690).
"""

import struct

CASE = {
    'name': 'CTlkFileOverride::AddUserEntry',
    'short': 'adduserentry',
    'exe': 0x7B58D0,
    'ours': ('map', '?AddUserEntry@CTlkFileOverride@@QAEXIAAUSTR_RES@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CTlkFileOverride',
    'this_size': 0x4C,
    'members': ('m_header', 'm_text'),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'lock_ours': ('map', '?s_tlkFileLock@@3VCCriticalSection@@A'),
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'cmpstr_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'cmpsnd_ours': ('map', '??9CResRef@@QBEHPBD@Z'),
        'getresref_ours': ('map', '?GetResRef@CResRef@@QBEXPAE@Z'),
        'findkey_ours': ('map', '?FindKey@CTlkFileOverrideHeader@@QAEPAVCTlkFileOverrideHeaderEntry@@I@Z'),
        'addkey_ours': ('map', '?AddKey@CTlkFileOverrideHeader@@QAEHPAVCTlkFileOverrideHeaderEntry@@@Z'),
        'addstring_ours': ('map', '?AddString@CTlkFileOverrideText@@QAEIABVCString@@@Z'),
        'removestring_ours': ('map', '?RemoveString@CTlkFileOverrideText@@QAEXI@Z'),
    },
}

# exe-derived layout constants (frozen ABI, verified in the listing).
ENTRY_STRID = 0x0
ENTRY_DWFLAGS = 0x4
ENTRY_SND = 0x8
ENTRY_OFFSET = 0x18
ENTRY_SIZE = 0x1C
SRES_VOLUME = 0x54   # exe reads [strRes+0x54] / [strRes+0x50]
SRES_PITCH = 0x50
SRES_SIZE = 0x60     # fixture span, identical on both sides
TEXT_AT = 0x20       # planted szText bytes inside the STR_RES block


LOCKVT = 0x61000200  # fake CCriticalSection vtable (ours, planted)
LOCKL = 0x61000210   # ... slot 1 = Lock
LOCKU = 0x61000220   # ... slot 2 = Unlock


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import layout

    # NOTE: the exe's STR_RES keeps the sound CResRef blob at strRes+0x10;
    # ours reaches the same bytes through CSound (compat CString is 4 bytes,
    # so cSound sits at +4 and the CResHelper::cResRef member at inner +0xC
    # -> &strRes.cSound.cResRef == +0x10).  Each side's fixture plants at its
    # own real offsets; the helper calls take the resref address as `this`
    # (exe lea ebp,[edi+0x10] / ours lea ecx,[esi+0x10]).
    pdb = ctx['pdb']
    if side == 'orig':
        gate_h, gate_t = 0x18, 0x4A
        off_text, off_snd = 0x0, 0x10
        off_vol, off_pitch = SRES_VOLUME, SRES_PITCH
        e_strid, e_flags, e_snd, e_off = ENTRY_STRID, ENTRY_DWFLAGS, ENTRY_SND, ENTRY_OFFSET
    else:
        gate_h = layout.nested_offset(pdb, 'CTlkFileOverride', ('m_header', 'm_bOpen'))
        gate_t = layout.nested_offset(pdb, 'CTlkFileOverride', ('m_text', 'm_bOpen'))
        assert gate_h == 0x18 and gate_t == 0x4A, (gate_h, gate_t)
        off_text = layout.nested_offset(pdb, 'STR_RES', ('szText',))
        off_snd = layout.nested_offset(pdb, 'STR_RES', ('cSound', 'cResRef'))
        off_vol = layout.nested_offset(pdb, 'STR_RES', ('cSound', 'm_nVolumeVariance'))
        off_pitch = layout.nested_offset(pdb, 'STR_RES', ('cSound', 'm_nPitchVariance'))
        # the rebuilt AddUserEntry really reads [strRes+0x54]/[strRes+0x50]
        # (0x7E57A4/0x7E57AA in the map-resolved listing) -- pin the lookups
        assert off_vol == SRES_VOLUME and off_pitch == SRES_PITCH, (off_vol, off_pitch)
        assert off_text == 0x0, off_text
        e_strid = layout.nested_offset(pdb, 'CTlkFileOverrideHeaderEntry', ('strId',))
        e_flags = layout.nested_offset(pdb, 'CTlkFileOverrideHeaderEntry', ('dwFlags',))
        e_snd = layout.nested_offset(pdb, 'CTlkFileOverrideHeaderEntry', ('sndResRef',))
        e_off = layout.nested_offset(pdb, 'CTlkFileOverrideHeaderEntry', ('offsetToStr',))
        assert (e_strid, e_flags, e_snd, e_off) == (ENTRY_STRID, ENTRY_DWFLAGS,
                                                    ENTRY_SND, ENTRY_OFFSET), \
            (e_strid, e_flags, e_snd, e_off)

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    argb = blk_alloc(4)
    sres = blk_alloc(SRES_SIZE)
    entry = blk_alloc(ENTRY_SIZE)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                (('strId', argb, 4, 'val'), ('strRes', sres, SRES_SIZE, 'ref')))
    m.uc.mem_write(argb, struct.pack('<I', inp['strId'] & 0xFFFFFFFF))
    # gates: m_header.m_bOpen / m_text.m_bOpen
    m.uc.mem_write(this + gate_h, bytes([inp.get('open_h', inp['open']) & 0xFF]))
    m.uc.mem_write(this + gate_t, bytes([inp.get('open_t', inp['open']) & 0xFF]))
    # STR_RES: szText CString (first dword = buffer ptr, read by the compare),
    # cSound blob (read only by stubbed helpers), volume/pitch (real loads on
    # both sides) -- each at that side's own offsets.
    text_ptr = (sres + TEXT_AT) if inp['have_text'] else 0
    m.uc.mem_write(sres + off_text, struct.pack('<I', text_ptr))
    if inp['have_text']:
        m.uc.mem_write(sres + TEXT_AT, b'Hello\x00')
    m.uc.mem_write(sres + off_snd, b'SND_\x00\x00\x00\x00')  # the CResRef blob
    m.uc.mem_write(sres + off_vol, struct.pack('<i', 77))
    m.uc.mem_write(sres + off_pitch, struct.pack('<i', 99))
    # found-entry fixture: dwFlags=ENTRY_HAVE_TEXT so the Remove path's
    # RemoveString arm fires on both sides; offsetToStr drives its arg.
    m.uc.mem_write(entry + e_strid, struct.pack('<I', inp['strId'] & 0xFFFFFFFF))
    m.uc.mem_write(entry + e_flags, struct.pack('<I', inp.get('entry_flags', 1)))
    m.uc.mem_write(entry + e_off, struct.pack('<I', 0x230))

    m.add_stub({'name': 'operator_new', 'kind': 'code',
                'addr': 0x7FC95B if side == 'orig' else addrs['new_ours'],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'action': 'bump_new'})
    m.add_stub({'name': 'CStringCompare', 'kind': 'code',
                'addr': 0x7E7A54 if side == 'orig' else addrs['cmpstr_ours'],
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_cstr': [None, True], 'default': {'ret': inp['cmp_text']}})
    m.add_stub({'name': 'CResRef::operator!=', 'kind': 'code',
                'addr': 0x78AB40 if side == 'orig' else addrs['cmpsnd_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                # [this -> 'SND_' bytes, pushed "" literal -> '' on both
                # sides] (c424610 precedent: deref the per-image literal)
                'arg_cstr': [True, True],
                'default': {'ret': inp['cmp_sound']}})
    m.add_stub({'name': 'CResRef::GetResRef', 'kind': 'code',
                'addr': 0x78AEB0 if side == 'orig' else addrs['getresref_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CTlkFileOverrideHeader::FindKey', 'kind': 'code',
                'addr': 0x7B6140 if side == 'orig' else addrs['findkey_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': entry if inp['fk'] else 0}})
    m.add_stub({'name': 'CTlkFileOverrideHeader::AddKey', 'kind': 'code',
                'addr': 0x7B6070 if side == 'orig' else addrs['addkey_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CTlkFileOverrideText::AddString', 'kind': 'code',
                'addr': 0x7B62A0 if side == 'orig' else addrs['addstring_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': inp['addstr']}})
    m.add_stub({'name': 'CTlkFileOverrideText::RemoveString', 'kind': 'code',
                'addr': 0x7B6500 if side == 'orig' else addrs['removestring_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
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
    'gates-closed': dict(strId=0x2A31, open=0, fk=0, cmp_text=1, cmp_sound=1,
                         have_text=1, addstr=0x1234),
    'full-add': dict(strId=0x2A31, open=1, fk=0, cmp_text=1, cmp_sound=1,
                     have_text=1, addstr=0x1234),
    'no-text': dict(strId=0x2A32, open=1, fk=0, cmp_text=0, cmp_sound=1,
                    have_text=0, addstr=0x1234),
    'existing-key': dict(strId=0x2A31, open=1, fk=1, cmp_text=1, cmp_sound=1,
                         have_text=1, addstr=0x1234),
    # second read: each gate alone, each flag alone, the old entry without text
    'header-closed': dict(strId=0x2A31, open=1, open_h=0, fk=1, cmp_text=1, cmp_sound=1,
                          have_text=1, addstr=0x1234),
    'text-closed': dict(strId=0x2A31, open=1, open_t=0, fk=1, cmp_text=1, cmp_sound=1,
                        have_text=1, addstr=0x1234),
    'text-only': dict(strId=0, open=1, fk=0, cmp_text=1, cmp_sound=0, have_text=1,
                      addstr=0),
    'sound-only': dict(strId=0xFFFFFFFF, open=1, fk=0, cmp_text=0, cmp_sound=1,
                       have_text=0, addstr=0x1234),
    'neither': dict(strId=0x7FFFFFFF, open=1, fk=0, cmp_text=0, cmp_sound=0,
                    have_text=0, addstr=0x1234),
    'existing-key-no-text': dict(strId=0x2A31, open=1, fk=1, cmp_text=1, cmp_sound=1,
                                 have_text=1, entry_flags=2, addstr=0x1234),
    'existing-key-tombstone': dict(strId=0x2A31, open=1, fk=1, cmp_text=0, cmp_sound=1,
                                   have_text=0, entry_flags=0x8000, addstr=0x1234),
}
