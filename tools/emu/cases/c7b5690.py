"""CTlkFileOverride::Fetch (exe 0x7B5690) - thiscall(DWORD, STR_RES&), ret 8.

Reads one of the player's texts back.

- 0x7B569A / 0x7B56A6 FALSE unless both files are open.
- 0x7B56B7 FindKey; FALSE when the id is unknown.
- 0x7B56D3 an entry with a sound (flag 2): the entry's name replaces the one in
  the STR_RES.  The old resource's request is cancelled when there is one and
  its name is set; the new one comes from CDimm::GetResObject(name, 4, TRUE)
  and is stored without a request (0x7B57A6); not found clears both.  Then
  pitch = entry +0x14 and volume = entry +0x10.
- 0x7B57CB no sound: the same with the empty name, and both variances are 0
  (0x7B588C) whatever the entry holds.
- 0x7B589D an entry with text (flag 1): GetString(entry offset) into szText;
  without the flag szText keeps what the caller had.
- 0x7B58B5 TRUE.

FindKey, GetString, CRes::CancelRequest and CDimm::GetResObject are stubbed and
compared as calls; the CResRef helpers run for real.  Ours holds s_tlkFileLock
(DEVIATION, docs/evidence/7B5690.md).
"""
import struct

import lib_model

CASE = {
    'name': 'CTlkFileOverride::Fetch', 'short': 'CTlkFileOverride::Fetch',
    'exe': 0x7B5690, 'ours': ('map', '?Fetch@CTlkFileOverride@@QAEEIAAUSTR_RES@@@Z'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 0x4C, 'members': (),
    'field_mapped': False, 'returns': 'u8',
    'extra': {
        'lock_ours': ('map', '?s_tlkFileLock@@3VCCriticalSection@@A'),
        'chitin_orig': 0x8CF6D8, 'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'find_orig': 0x7B6140,
        'find_ours': ('map', '?FindKey@CTlkFileOverrideHeader@@QAEPAVCTlkFileOverrideHeaderEntry@@I@Z'),
        'text_orig': 0x7B6650,
        'text_ours': ('map', '?GetString@CTlkFileOverrideText@@QAEXIAAVCString@@@Z'),
        'cancel_orig': 0x77E370, 'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'request_orig': 0x77E610, 'request_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'getres_orig': 0x786DF0,
        'getres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        **lib_model.extra('mem_ours'),
    },
}
LOCK_VT = 0x61000200
TEXT, LOADING, RES, NAME, PITCH, VOLUME = 0, 8, 0xC, 0x10, 0x50, 0x54


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    dimm = 0x542
    if side == 'ours':
        import layout
        pdb = ctx['pdb']
        dimm = layout.nested_offset(pdb, 'CChitin', ('cDimm',))
        want = {('cSound', 'bLoading'): LOADING, ('cSound', 'pRes'): RES,
                ('cSound', 'cResRef'): NAME, ('cSound', 'm_nPitchVariance'): PITCH,
                ('cSound', 'm_nVolumeVariance'): VOLUME}
        for path, at in want.items():
            assert layout.nested_offset(pdb, 'STR_RES', path) == at, path
        assert layout.nested_offset(pdb, 'CTlkFileOverride', ('m_header', 'm_bOpen')) == 0x18
        assert layout.nested_offset(pdb, 'CTlkFileOverride', ('m_text', 'm_bOpen')) == 0x4A
    this, arg, out, entry = (blk_alloc(n) for n in (0x4C, 4, 0x80, 0x1C))
    old, new, chitin = (blk_alloc(n) for n in (0x60, 0x60, 0x7F0))
    who = {this + 8: 'header', this + 0x36: 'text', out: 'szText', old: 'old', new: 'new',
           chitin + dimm: 'cDimm'}
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x4C,
                [('strId', arg, 4, 'val'), ('strRes', out, 0x80, 'ref')])
    lib_model.Lib(m, side, addrs)
    m.uc.mem_write(arg, struct.pack('<I', 3000007))
    m.uc.mem_write(this + 0x18, bytes([inp.get('header', 1)]))
    m.uc.mem_write(this + 0x4A, bytes([inp.get('texts', 1)]))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(entry, struct.pack('<II8sIII', 3000007, inp.get('flags', 1),
                                      inp.get('sound', b''), 0x21, 0x43, 0x418))
    m.uc.mem_write(out, b'\xA5' * 0x80)
    m.uc.mem_write(out + LOADING, struct.pack('<II8s', inp.get('loading', 0),
                                              old if inp.get('res', 1) else 0,
                                              inp.get('was', b'OLDSND')))

    def stub(name, key, nargs, act):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[f'{key}_{side}'],
                    'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs, 'action': act})
    named = lambda a: who.get(a, hex(a))
    stub('FindKey', 'find', 1, lambda _m, a: (0 if inp.get('unknown') else entry, [named(a[0]), a[1]]))
    stub('GetString', 'text', 2, lambda _m, a: (0, [named(a[0]), hex(a[1]), named(a[2])]))
    stub('CancelRequest', 'cancel', 0, lambda _m, a: (0, [named(a[0])]))
    stub('Request', 'request', 0, lambda _m, a: (0, [named(a[0])]))
    stub('GetResObject', 'getres', 3, lambda _m, a: (
        0 if inp.get('missing') else new,
        [named(a[0]), bytes(m.uc.mem_read(a[1], 8)), a[2] & 0xFFFF, a[3]]))
    if side == 'ours':
        m.uc.mem_write(addrs['lock_ours'], struct.pack('<I', LOCK_VT))
        for slot, nargs in ((4, 1), (8, 0)):
            m.uc.mem_write(LOCK_VT + slot, struct.pack('<I', LOCK_VT + 0x10 * slot))
            m.add_stub({'name': 'lock', 'kind': 'code', 'addr': LOCK_VT + 0x10 * slot,
                        'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs,
                        'action': lambda _m, a: (1, None)})

    def after():
        load, res, name, pitch, vol = struct.unpack(
            '<II8s', m.uc.mem_read(out + LOADING, 16)) + struct.unpack(
            '<II', m.uc.mem_read(out + PITCH, 8))
        return ['strRes', [load, named(res), name, hex(pitch), hex(vol)]]
    m.at_end.append(after)
    return m


SETS = {
    'header-closed': dict(header=0), 'text-closed': dict(texts=0), 'unknown-id': dict(unknown=1),
    # a note: text only.  Its variances are not zero in the entry.
    'note': dict(), 'note-loading': dict(loading=1), 'note-no-old': dict(res=0, was=b''),
    'note-old-unnamed': dict(was=b'', loading=1), 'empty-entry': dict(flags=0),
    # with a sound
    'sound': dict(flags=2, sound=b'NEWSND'), 'sound-text': dict(flags=3, sound=b'NEWSND1X'),
    'sound-loading': dict(flags=3, sound=b'NEWSND', loading=1),
    'sound-lower-case': dict(flags=3, sound=b'newsnd'),
    'sound-same': dict(flags=3, sound=b'OLDSND', loading=1),
    'sound-missing': dict(flags=3, sound=b'NEWSND', missing=1, loading=1),
    'sound-unnamed': dict(flags=3, sound=b'', loading=1),
    'sound-first': dict(flags=3, sound=b'NEWSND', res=0, was=b''),
    'other-flags': dict(flags=0x7F04, sound=b'NEWSND'),
}
