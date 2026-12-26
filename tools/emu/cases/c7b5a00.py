"""emu case 0x7B5A00 CTlkFileOverride::Remove(strId).

exe (listing-verified, /tmp/t152bin/disx.py): gates m_header.m_bOpen
(this+0x18, `test byte [esi+0x18],...` at 0x7B5A0A) and m_text.m_bOpen
(this+0x4A) else `pop esi; ret 4` at 0x7B5A14.  Open path: FindKey
(this+8, strId) 0x7B5A1E -> 0x7B6140 with the arg pushed from
[esp+arg]; entry NULL check 0x7B5A23-0x7B5A26 else straight to the
pop/ret.  Found: `mov ecx,[eax+4]` (dwFlags), `or ch,0x80` =
|= 0x8000 on the high word byte, store `mov [eax+4],ecx` (DWORD store,
0x7B5A2F); then `mov dx,[0x85DD72]` -- the native ENTRY_HAVE_TEXT word
= 1 (bytes at 0x85DD72 verified 01 00) -- `test ecx,edx`, je skips the
RemoveString arm.  Arm: `mov eax,[eax+0x18]` (offsetToStr),
`lea ecx,[esi+0x36]` (m_text), push eax, call 0x7B6500 RemoveString;
`pop esi; ret 4`.

ours (src/CTlkFileOverride.cpp Remove, rebuilt 0x7E5930 in the map):
identical shape per c7b58d0's docstring -- FindKey OUT-OF-LINE via ILT
0x415041 -> 0x7E5BB0, `or dword [entry+4],0x8000`, flag test, then
RemoveString(this+0x36, [entry+0x18]) via its real body.  Both sides
store the final dwFlags as one DWORD write at entry+4, so the write
sequence matches record-for-record.

Stub notes:
1. FindKey stubbed paired/compared (exe 0x7B6140 / ours 0x7E5BB0,
   thiscall nargs 1 pop 4): its body is row 9's target (0x7B6140 gets
   its own real-entries case), here it only supplies the found/miss
   entry pointer.
2. RemoveString stubbed paired/compared (exe 0x7B6500 / ours
   ?RemoveString@CTlkFileOverrideText@@QAEXI@Z, thiscall nargs 1
   pop 4): already emu-verified by c7b6500.py; here its call record
   (this = this+0x36, arg = offsetToStr) is what Remove must produce.
3. Entry fixture is a pre-filled blk: dwFlags per set, offsetToStr
   0x230 -- the exe's or-ch/store path and ours' or-dword path both
   leave (0x8000|dwFlags) at entry+4 with the upper word 0.
"""

import struct

CASE = {
    'name': 'CTlkFileOverride::Remove',
    'short': 'remove',
    'exe': 0x7B5A00,
    'ours': ('map', '?Remove@CTlkFileOverride@@QAEXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CTlkFileOverride',
    'this_size': 0x4C,
    'members': ('m_header', 'm_text'),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'lock_ours': ('map', '?s_tlkFileLock@@3VCCriticalSection@@A'),
        'findkey_ours': ('map', '?FindKey@CTlkFileOverrideHeader@@QAEPAVCTlkFileOverrideHeaderEntry@@I@Z'),
        'removestring_ours': ('map', '?RemoveString@CTlkFileOverrideText@@QAEXI@Z'),
    },
}

ENTRY_DWFLAGS = 0x4
ENTRY_OFFSET = 0x18
ENTRY_SIZE = 0x1C


LOCKVT = 0x61000200  # fake CCriticalSection vtable (ours, planted)
LOCKL = 0x61000210   # ... slot 1 = Lock
LOCKU = 0x61000220   # ... slot 2 = Unlock


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import layout

    pdb = ctx['pdb']
    if side == 'orig':
        gate_h, gate_t = 0x18, 0x4A
        e_flags, e_off = ENTRY_DWFLAGS, ENTRY_OFFSET
    else:
        gate_h = layout.nested_offset(pdb, 'CTlkFileOverride', ('m_header', 'm_bOpen'))
        gate_t = layout.nested_offset(pdb, 'CTlkFileOverride', ('m_text', 'm_bOpen'))
        assert gate_h == 0x18 and gate_t == 0x4A, (gate_h, gate_t)
        e_flags = layout.nested_offset(pdb, 'CTlkFileOverrideHeaderEntry', ('dwFlags',))
        e_off = layout.nested_offset(pdb, 'CTlkFileOverrideHeaderEntry', ('offsetToStr',))
        assert (e_flags, e_off) == (ENTRY_DWFLAGS, ENTRY_OFFSET), (e_flags, e_off)

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    argb = blk_alloc(4)
    entry = blk_alloc(ENTRY_SIZE)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                (('strId', argb, 4, 'val'),))
    m.uc.mem_write(argb, struct.pack('<I', inp['strId'] & 0xFFFFFFFF))
    # gates: m_header.m_bOpen / m_text.m_bOpen
    m.uc.mem_write(this + gate_h, bytes([inp['open']]))
    m.uc.mem_write(this + gate_t, bytes([inp['open']]))
    # found-entry fixture: dwFlags per set, offsetToStr drives the
    # RemoveString arg (0x230 = a plausible text-region offset).
    m.uc.mem_write(entry + e_flags, struct.pack('<I', inp['flags']))
    m.uc.mem_write(entry + e_off, struct.pack('<I', 0x230))

    m.add_stub({'name': 'CTlkFileOverrideHeader::FindKey', 'kind': 'code',
                'addr': 0x7B6140 if side == 'orig' else addrs['findkey_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': entry if inp['fk'] else 0}})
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
    'gates-closed': dict(strId=0x2A31, open=0, fk=1, flags=1),
    'nokey': dict(strId=0x2A32, open=1, fk=0, flags=1),
    'no-text': dict(strId=0x2A33, open=1, fk=1, flags=0),
    'have-text': dict(strId=0x2A34, open=1, fk=1, flags=1),
    'already-flagged': dict(strId=0x2A35, open=1, fk=1, flags=0x8001),
}
