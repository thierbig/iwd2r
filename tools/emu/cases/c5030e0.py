"""0x5030E0 CMessagePartyGold::UnmarshalMessage -- differential emu case.

exe (Ghidra, docs/evidence/5030E0.md): NULL guard -> UtilAssert cold;
m_gold @this+0xC = DWORD [pData+3], m_bAdjustment @this+0x10 = BYTE
[pData+7], m_bFeedback @this+0x11 = BYTE [pData+8]; cnt(9) == dwSize
assert cold; return TRUE.  No branches, no globals, no callees -- the
single path stores the 6-byte payload after the 3-byte SPEC header.
Ours (src/CMessage.cpp:15684) same shape.

Fixture (stub-free marshal/unmarshal shape of c4ffda0/c503040 + the val
arg form of c502a00; no stubs at all):
- stack args BYTE* pData / DWORD dwSize pushed by VALUE: two one-dword
  'val' blocks, [pdcell]=msgbuf, [szcell]=9 (dwSize must equal the
  marshaled length 3+4+1+1; the final assert is cold).
- msgbuf preseeded 0x5A with payload planted at +3/+7/+8 -- a stray
  header-length misread would land on 0x5A filler bytes.
- this+0xC/+0x10/+0x11 preseeded garbage: every store is visible.
- SPEC_MSG_HEADER_LENGTH live-read (exe 0x85E670 / ours map symbol)
  must equal 3 on both sides; field offsets live-asserted against the
  ours PDB.
"""
import struct
from pathlib import Path

EXE_RUN = 0x5030E0
EXE_SPEC = 0x85E670           # exe SPEC_MSG_HEADER_LENGTH file-static

CASE = {
    'name': 'CMessagePartyGold::UnmarshalMessage',
    'short': 'msg partygold unmarshal',
    'exe': EXE_RUN,
    'ours': ('map', '?UnmarshalMessage@CMessagePartyGold@@UAEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessagePartyGold',
    'this_size': 0x14,        # 0xC head + LONG m_gold + 2 BYTEs (4-align)
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'spec_orig': EXE_SPEC,
        'spec_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
    },
}

SETS = {
    'ok':   dict(rid=0x51507341, gold=0x1234, adj=1, fb=0),
    # every value different: staleness/width proof (negative gold dword)
    'ok-2': dict(rid=0x401, gold=-500, adj=0, fb=0xFF),
    'ok-3': dict(rid=0x7EA51B2C, gold=-1, adj=0xFF, fb=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(CASE['this_size'])
    msgbuf = blk_alloc(0x20)    # marshaled special message
    pdcell = blk_alloc(4)       # pushed by value: holds msgbuf
    szcell = blk_alloc(4)       # pushed by value: holds dwSize

    # UnmarshalMessage(BYTE* pData, DWORD dwSize), both by value
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('pData', pdcell, 4, 'val'), ('dwSize', szcell, 4, 'val')])

    # marshaled payload at cnt=3 / 7 / 8 over the 0x5A preseed
    m.uc.mem_write(msgbuf, b'\x5a' * 0x20)
    m.uc.mem_write(msgbuf + 3, struct.pack('<i', inp['gold']))
    m.uc.mem_write(msgbuf + 7, struct.pack('<B', inp['adj']))
    m.uc.mem_write(msgbuf + 8, struct.pack('<B', inp['fb']))
    m.uc.mem_write(pdcell, struct.pack('<I', msgbuf))
    m.uc.mem_write(szcell, struct.pack('<I', 9))

    # every store must land: preseed garbage a skipped store would leave
    m.uc.mem_write(this, b'\x00' * 0xC)
    m.uc.mem_write(this + 0xC, struct.pack('<I', 0xDEAD0001))
    m.uc.mem_write(this + 0x10, b'\xAD\xAD\xAD\xAD')

    # live asserts: SPEC_MSG_HEADER_LENGTH == 3 on BOTH sides
    got = struct.unpack('<I', bytes(m.uc.mem_read(
        addrs['spec_' + ('orig' if o else 'ours')], 4)))[0]
    assert got == 3, (side, 'SPEC_MSG_HEADER_LENGTH', got)
    if not o:
        # ours-side only: the vanilla exe has no .pdb to read
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        pg = layout.our_offsets(pdb, 'CMessagePartyGold')
        for k, off in (('m_gold', 0xC), ('m_bAdjustment', 0x10),
                       ('m_bFeedback', 0x11)):
            assert pg[k][0] == off, (k, 'moved vs exe this+0xC/0x10/0x11')
    return m
