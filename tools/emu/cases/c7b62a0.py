"""CTlkFileOverrideText::AddString (exe 0x7B62A0) - thiscall(const CString&), ret 4.

Stores a player's text (journal note, biography, map note) in default.tot as a
chain of 0x20C-byte blocks: {-, previous offset, 512 characters, next offset}.
The first dword of the file is the head of the free chain, -1 when empty.

- 0x7B62FE-0x7B6310 blocks = length / 512 + 1, kept in a 16-bit local.
- 0x7B6313-0x7B6320 the free head is read from the file into m_nNextFreeOffset;
  an empty file leaves the member as it was.
- 0x7B6343 no free block: append at the end of the file.
- 0x7B637A a free block: read it, its next pointer is the following free block;
  when it has none the next block goes to the end (0x7B63AD), one block further
  if the read hit the end of the file (0x7B63C5).
- 0x7B6433 the last block's next pointer is -1, and 0x7B6497 stores that same
  value as the new free head: what was left of the free chain is dropped.
- returns the offset of the first block.

The library model keeps the real file, so every read, seek and write is
compared by offset and content, and the finished file as a whole.  Not driven:
the catch handlers (they return 0; compat's CFile does not throw).
"""
import struct

import lib_model

BLOCK = 0x20C
CASE = {
    'name': 'CTlkFileOverrideText::AddString', 'short': 'CTlkFileOverrideText::AddString',
    'exe': 0x7B62A0, 'ours': ('map', '?AddString@CTlkFileOverrideText@@QAEIABVCString@@@Z'),
    'convention': 'thiscall', 'this_class': 'CTlkFileOverrideText', 'this_size': 0x16,
    'members': ('m_nNextFreeOffset', 'm_bOpen'),
    'field_mapped': False, 'returns': 'u32',
    'extra': {'vt_ours': ('map', '??_7CTlkFileOverrideText@@6B@'),
              **lib_model.extra('cstring', 'cfile', 'mem_ours')},
}


def block(text=b'', prev=-1, nxt=-1, head=0):
    return struct.pack('<ii', head, prev) + text.ljust(512, b'\0') + struct.pack('<i', nxt)


NOTE = b'The mill at the river is haunted; ask Hedron about the key.'
LONG = bytes(33 + i % 90 for i in range(1300))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, cell = blk_alloc(0x18), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x16, [('sString', cell, 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs, files={'default.tot': inp['file']})
    lib.open_files[this] = ['default.tot', 0]
    m.uc.mem_write(this, struct.pack('<I', lib_model.EXE_CFILE_VTBL if side == 'orig'
                                     else addrs['vt_ours']))
    m.uc.mem_write(this + 0x10, struct.pack('<iB', inp.get('member', 0), 1))
    m.uc.mem_write(cell, struct.pack('<I', lib.new_chars(inp['text'])))
    m.at_end.append(lambda: ['default.tot', [lib.files['default.tot']]])
    return m


SETS = {
    # a new game: the file is empty
    'empty-file': dict(file=b'', text=NOTE),
    'empty-file-long': dict(file=b'', text=LONG),
    # an empty file after another game left its free head in the object
    'empty-file-stale-end': dict(file=b'', text=NOTE, member=-1),
    'empty-file-stale-block': dict(file=b'', text=LONG, member=BLOCK),
    # nothing free: append behind the existing texts
    'append': dict(file=block(b'first', head=-1), text=NOTE),
    'append-long': dict(file=block(b'first', head=-1), text=LONG),
    # block edges
    'no-text': dict(file=block(b'first', head=-1), text=b''),
    'len-511': dict(file=block(b'first', head=-1), text=LONG[:511]),
    'len-512': dict(file=block(b'first', head=-1), text=LONG[:512]),
    'len-513': dict(file=block(b'first', head=-1), text=LONG[:513]),
    'high-chars': dict(file=block(b'first', head=-1), text=bytes(range(128, 256)) * 5),
    # one block is free: reuse it, then append
    'reuse-one': dict(file=block(b'a', head=BLOCK) + block(b'old') + block(b'c'), text=NOTE),
    'reuse-one-long': dict(file=block(b'a', head=BLOCK) + block(b'old') + block(b'c'), text=LONG),
    # the very first block is the free one (head 0)
    'reuse-first': dict(file=block(b'', head=0) + block(b'b'), text=LONG),
    # a chain of free blocks: shorter, equal and longer texts
    'chain-short': dict(file=block(b'a', head=BLOCK) + block(b'', nxt=3 * BLOCK) + block(b'c')
                        + block(b'', prev=BLOCK), text=NOTE),
    'chain-equal': dict(file=block(b'a', head=BLOCK) + block(b'', nxt=3 * BLOCK) + block(b'c')
                        + block(b'', prev=BLOCK), text=LONG[:700]),
    'chain-longer': dict(file=block(b'a', head=BLOCK) + block(b'', nxt=3 * BLOCK) + block(b'c')
                         + block(b'', prev=BLOCK), text=LONG),
    # the free head points past a file that was cut short
    'head-past-end': dict(file=block(b'a', head=2 * BLOCK) + block(b'b'), text=LONG),
}
