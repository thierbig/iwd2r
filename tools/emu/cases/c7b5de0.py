"""CTlkFileOverrideHeader::Unmarshal (exe 0x7B5DE0) - thiscall(), returns BOOLEAN.

Loads default.toh, the index of the player's texts: a 0x14-byte header
("TLK ", ..., entry count at +0xC) and 0x1C-byte entries, hashed by id into a
table of pointers.

- 0x7B5E1F an empty file (a new game) gives 150 empty slots.
- 0x7B5EA4 / 0x7B5ED4 a short header or a wrong signature asserts.
- 0x7B5EEE-0x7B5F17 slots = count * 150 / 100, signed, at least 150.
- 0x7B5F1C the old entries and the old table are freed first.
- 0x7B5FAE an entry that starts behind the end of the file asserts, and so does
  one that is cut short (0x7B5FF2).
- 0x7B6017 AddKey files each entry; it runs for real here on both sides.
- 0x7B5E91 returns TRUE.

The finished table is compared slot by slot with the bytes of each entry.  Not
driven: the catch handlers (compat's CFile does not throw).
"""
import struct

import lib_model

CASE = {
    'name': 'CTlkFileOverrideHeader::Unmarshal', 'short': 'CTlkFileOverrideHeader::Unmarshal',
    'exe': 0x7B5DE0, 'ours': ('map', '?Unmarshal@CTlkFileOverrideHeader@@QAEEXZ'),
    'convention': 'thiscall', 'this_class': 'CTlkFileOverrideHeader', 'this_size': 0x2E,
    'members': ('m_bOpen', 'm_ppEntries', 'm_nEntryCount', 'm_header'),
    'field_mapped': False, 'returns': 'u8',
    'extra': {'vt_ours': ('map', '??_7CTlkFileOverrideHeader@@6B@'),
              'assert_orig': 0x780C00, 'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              'new1_ours': ('map', '??2@YAPAXI@Z'),
              **lib_model.extra('cfile', 'mem_ours', 'mem')},
}


def entry(sid, flags=1, res=b'', vol=0, pitch=0, at=0):
    return struct.pack('<II8sIII', sid, flags, res, vol, pitch, at)


def toh(*entries, count=None, sig=b'TLK '):
    n = len(entries) if count is None else count
    return struct.pack('<4siiIi', sig, 11, 22, n & 0xFFFFFFFF, 33) + b''.join(entries)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x30)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2E, [])
    lib = lib_model.Lib(m, side, addrs, files={'default.toh': inp['file']})
    lib.open_files[this] = ['default.toh', 0]
    if side == 'ours':                       # one entry comes from plain new
        m.add_stub({'name': 'm_new', 'kind': 'code', 'addr': addrs['new1_ours'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': lib.m_new})
    msg = 'cut' in inp
    m.add_stub({'name': 'UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                # line and file differ by design; the text is the exe's
                'arg_masks': [0, 0, 0, None], 'arg_cstr': [False, False, True, msg]})
    m.uc.mem_write(this, struct.pack('<I', lib_model.EXE_CFILE_VTBL if side == 'orig'
                                     else addrs['vt_ours']))
    # what the constructor or an earlier game left
    slots = inp.get('old', 60)
    if slots:
        table = m._bump(4 * slots)
        m.uc.mem_write(table, b'\0' * (4 * slots))
        lib.blocks[table] = 'old table'
        for i in inp.get('used', ()):
            e = m._bump(0x1C)
            lib.blocks[e] = f'old entry {i}'
            m.uc.mem_write(table + 4 * i, struct.pack('<I', e))
        m.uc.mem_write(this + 0x12, struct.pack('<I', table))
    m.uc.mem_write(this + 0x10, b'\1')
    m.uc.mem_write(this + 0x16, struct.pack('<I', slots))

    def after():
        table, count = struct.unpack('<II', m.uc.mem_read(this + 0x12, 8))
        out = [count, bytes(m.uc.mem_read(this + 0x1A, 0x14)).hex()]
        for i, p in enumerate(struct.unpack(f'<{count}I', m.uc.mem_read(table, 4 * count))):
            if p:
                out.append(f'{i}: {bytes(m.uc.mem_read(p, 0x1C)).hex()}')
        return ['table', out]
    m.at_end.append(after)
    return m


NOTE = 3000000
SETS = {
    'new-game': dict(file=b''),
    'new-game-old-entries': dict(file=b'', used=(0, 7, 59)),
    'no-table-yet': dict(file=b'', old=0),
    'no-table-yet-loaded': dict(file=toh(entry(NOTE)), old=0),
    'no-entries': dict(file=toh()),
    'three': dict(file=toh(entry(NOTE, at=0), entry(NOTE + 1, 3, b'SND01', 5, 6, 0x20C),
                           entry(0xF240, at=0x418)), used=(3, 4)),
    # ids that hash to the same slot, wrap at the end, and one id twice
    'collide-wrap': dict(file=toh(entry(149, at=1), entry(299, at=2), entry(449, at=3),
                                  entry(299, at=4))),
    'deleted-entry': dict(file=toh(entry(5), entry(155, 0x8001, at=9))),
    # table size: count * 3 / 2 above 100 entries
    'size-100': dict(file=toh(*(entry(NOTE + 7 * i, at=i) for i in range(100)))),
    'size-101': dict(file=toh(*(entry(NOTE + 7 * i, at=i) for i in range(101)))),
    'size-135': dict(file=toh(*(entry(NOTE + i, at=i) for i in range(135)))),
    # damaged counts and files
    'count-negative': dict(file=toh(entry(NOTE), count=-1)),
    'short-header': dict(file=b'TLK \1'),
    'wrong-signature': dict(file=toh(entry(NOTE), sig=b'TLKX')),
    'cut-between': dict(file=toh(entry(NOTE), count=3), cut=1),
    'cut-inside': dict(file=toh(entry(NOTE), entry(NOTE + 1))[:-5], cut=1),
}
