"""0x4FFE40 CMessageFadeColor::UnmarshalMessage -- differential emu case.

exe (Ghidra, docs/evidence/4FFE40.md): NULL guard -> UtilAssert cold;
reads pData[3..6] into this+0xC..0xF (m_bFadeTo, m_redFade,
m_greenFade, m_blueFade); cnt(7) == dwSize assert cold; return TRUE.
Ours (src/CMessage.cpp:23586) same shape, cnt starts at
CNetwork::SPEC_MSG_HEADER_LENGTH.  No callees but the cold assert, so
no stubs (row-3 sibling 0x4FFDA0 is the marshal counterpart).

Fixture:
- stack args BYTE* pData / DWORD dwSize by VALUE: [pdcell]=msgbuf,
  [szcell]=7 (the marshaled length 3+4; the final assert is cold).
- msgbuf preseeded 0x5A with the payload at +3..+6 -- a stray
  header-length misread would land on filler bytes.
- this+0xC..0xF preseeded garbage: a skipped store is visible.
"""
import struct
from pathlib import Path

EXE_RUN = 0x4FFE40

CASE = {
    'name': 'CMessageFadeColor::UnmarshalMessage',
    'short': 'msg fadecolor unmarshal',
    'exe': EXE_RUN,
    'ours': ('map', '?UnmarshalMessage@CMessageFadeColor@@UAEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageFadeColor',
    'this_size': 0x10,        # 0xC CMessage head + 4 fade bytes
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}

SETS = {
    'ok':   dict(payload=(1, 0x66, 0x77, 0x88)),
    'ok-2': dict(payload=(0, 0, 0xFF, 0x7F)),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)      # CMessageFadeColor
    msgbuf = blk_alloc(0x20)    # marshaled special message
    pdcell = blk_alloc(4)       # pushed by value: holds msgbuf
    szcell = blk_alloc(4)       # pushed by value: holds dwSize

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', pdcell, 4, 'val'), ('dwSize', szcell, 4, 'val')])

    m.uc.mem_write(msgbuf, b'\x5a' * 0x20)
    m.uc.mem_write(msgbuf + 3, bytes(inp['payload']))
    m.uc.mem_write(pdcell, struct.pack('<I', msgbuf))
    m.uc.mem_write(szcell, struct.pack('<I', 7))

    # a skipped store leaves this garbage behind
    m.uc.mem_write(this + 0xC, struct.pack('<I', 0xDEADBEEF))

    if side != 'orig':
        # ours-side only: the vanilla exe has no .pdb to read
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        fc = layout.our_offsets(pdb, 'CMessageFadeColor')
        for k, off in (('m_bFadeTo', 0xC), ('m_redFade', 0xD),
                       ('m_greenFade', 0xE), ('m_blueFade', 0xF)):
            assert fc[k][0] == off, (k, 'moved')
    return m
