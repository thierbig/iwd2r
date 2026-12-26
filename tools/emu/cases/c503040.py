"""0x503040 CMessagePartyGold::MarshalMessage -- differential emu case.

exe (Ghidra, docs/evidence/503040.md): NULL guard -> UtilAssert cold;
*dwSize = 6; assert DAT_008abe0c (STATICBUFFERSIZE file-static) < 6 is
cold with the real 0x4000 planted; dword store from this+0xC (m_gold)
into (*pData)[0..3], byte from this+0x10 (m_bAdjustment) into (*pData)[4],
byte from this+0x11 (m_bFeedback) into (*pData)[5]; final cnt==dwSize
assert cold.  Ours (src/CMessage.cpp:15653) same shape; ours folds the
STATICBUFFERSIZE #define constant, exe reads the variable -- plant 0x4000
on the orig side only (c4f9890 precedent).

Fixture (clone of c4ffda0 CMessageFadeColor::MarshalMessage -- stub-free
marshal over a caller-provided static buffer; only the class, this_size,
and the 6-byte payload layout differ):
- stack args BYTE** pData / DWORD* dwSize as 'ref': [bufslot]=buffer,
  [sizeslot]=0xBEEF seed so the *dwSize=6 store must land.
- buffer preseeded 0x5A: a wrong field offset would leave filler.
- this+0xC (gold dword) / +0x10 / +0x11 (adj/fb bytes) preseeded per set.
- no stubs; the only callee is the cold UtilAssert.
"""
import struct
from pathlib import Path

EXE_RUN = 0x503040
EXE_G_BALDUR = 0x8CF6DC
EXE_STATICBUF = 0x8ABE0C      # exe STATICBUFFERSIZE file-static

CASE = {
    'name': 'CMessagePartyGold::MarshalMessage',
    'short': 'msg partygold marshal',
    'exe': EXE_RUN,
    'ours': ('map', '?MarshalMessage@CMessagePartyGold@@UAEXPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessagePartyGold',
    'this_size': 0x14,        # 0xC head + LONG m_gold + 2 BYTEs (4-align)
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'baldur_orig': EXE_G_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'sb_orig': EXE_STATICBUF,
    },
}

SETS = {
    # gold dword + adj/fb bytes over 0x5A filler
    'ok':   dict(gold=0x12345678, adj=1, fb=0),
    # negative gold (LONG width proof), other byte values
    'ok-2': dict(gold=-500, adj=0, fb=1),
    'ok-3': dict(gold=1, adj=0xFF, fb=0xFF),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(CASE['this_size'])
    buf = blk_alloc(0x20)       # caller-provided static marshal buffer
    bufslot = blk_alloc(4)      # BYTE** pData: holds buf
    sizeslot = blk_alloc(4)     # DWORD* dwSize

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', bufslot, 4, 'ref'), ('dwSize', sizeslot, 4, 'ref')])

    m.uc.mem_write(this, b'\x00' * CASE['this_size'])
    m.uc.mem_write(this + 0xC, struct.pack('<i', inp['gold']))
    m.uc.mem_write(this + 0x10, struct.pack('<B', inp['adj']))
    m.uc.mem_write(this + 0x11, struct.pack('<B', inp['fb']))
    m.uc.mem_write(buf, b'\x5a' * 0x20)
    m.uc.mem_write(bufslot, struct.pack('<I', buf))
    m.uc.mem_write(sizeslot, struct.pack('<I', 0xBEEF))

    # exe reads STATICBUFFERSIZE as a variable; ours folds the #define
    if o:
        m.uc.mem_write(EXE_STATICBUF, struct.pack('<I', 0x4000))

    if not o:
        # ours-side only: the vanilla exe has no .pdb to read
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        pg = layout.our_offsets(pdb, 'CMessagePartyGold')
        for k, off in (('m_gold', 0xC), ('m_bAdjustment', 0x10),
                       ('m_bFeedback', 0x11)):
            assert pg[k][0] == off, (k, 'moved vs exe this+0xC/0x10/0x11')
    return m
