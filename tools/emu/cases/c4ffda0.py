"""0x4FFDA0 CMessageFadeColor::MarshalMessage -- differential emu case.

exe (Ghidra, docs/evidence/4FFDA0.md): NULL guard -> UtilAssert cold;
*dwSize = 4; assert DAT_008abe0c (STATICBUFFERSIZE file-static) < 4 is
cold with the real 0x4000 planted; four byte stores from this+0xC..0xF
(m_bFadeTo, m_redFade, m_greenFade, m_blueFade) into (*pData)[0..3];
final cnt==dwSize assert cold.  Ours (src/CMessage.cpp:23558) same
shape; ours folds the STATICBUFFERSIZE #define constant, exe reads the
variable -- plant 0x4000 on the orig side only (c4f9890 precedent).

Fixture (Marshal shape of c4f9890 minus the GetShare pair -- this
marshal takes a caller-provided static buffer):
- stack args BYTE** pData / DWORD* dwSize as 'ref': [bufslot]=buffer,
  [sizeslot]=0xBEEF seed so the *dwSize=4 store must land.
- buffer preseeded 0x5A: a wrong field offset would leave filler.
- this+0xC..0xF preseeded with the per-set fade bytes.
- no stubs; the only callee is the cold UtilAssert.
"""
import struct
from pathlib import Path

EXE_RUN = 0x4FFDA0
EXE_G_BALDUR = 0x8CF6DC
EXE_STATICBUF = 0x8ABE0C      # exe STATICBUFFERSIZE file-static

CASE = {
    'name': 'CMessageFadeColor::MarshalMessage',
    'short': 'msg fadecolor marshal',
    'exe': EXE_RUN,
    'ours': ('map', '?MarshalMessage@CMessageFadeColor@@UAEXPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageFadeColor',
    'this_size': 0x10,        # 0xC CMessage head + 4 fade bytes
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
    'ok':   dict(fade=(1, 0x66, 0x77, 0x88)),
    'ok-2': dict(fade=(0, 0, 0xFF, 0x7F)),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(0x10)      # CMessageFadeColor
    buf = blk_alloc(0x20)       # caller-provided static marshal buffer
    bufslot = blk_alloc(4)      # BYTE** pData: holds buf
    sizeslot = blk_alloc(4)     # DWORD* dwSize

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', bufslot, 4, 'ref'), ('dwSize', sizeslot, 4, 'ref')])

    b = inp['fade']
    m.uc.mem_write(this, b'\x00' * 0x10)
    m.uc.mem_write(this + 0xC, bytes(b))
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
        fc = layout.our_offsets(pdb, 'CMessageFadeColor')
        for k, off in (('m_bFadeTo', 0xC), ('m_redFade', 0xD),
                       ('m_greenFade', 0xE), ('m_blueFade', 0xF)):
            assert fc[k][0] == off, (k, 'moved')
    return m
