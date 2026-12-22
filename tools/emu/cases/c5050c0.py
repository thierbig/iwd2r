"""0x5050C0 CMessageScreenShake::UnmarshalMessage -- differential emu case.

exe (capstone on 0x5050C0): NULL guard; cnt = SPEC_MSG_HEADER_LENGTH
(exe global 0x85E670 = 3); m_duration WORD @+0xC = WORD [pData+3]
(mov cx, word ptr [eax + edi] at 0x5050E9, store at 0x5050F0);
m_magnitudeX CHAR @+0xE = [pData+5] (0x5050F4 -> 0x5050F8);
m_magnitudeY CHAR @+0xF = [pData+6] (0x5050FB -> 0x5050FF);
m_bOverride BOOLEAN @+0x10 = [pData+7] (0x505102 -> 0x50510D).
ALL four stores unconditional, cnt(8)==dwSize assert cold, always
return 1 -- no CGameRemoteObjectArray::Find, no FALSE path (unlike
the standard unmarshal shape; cf. 0x504B60 which also lost its FALSE
path but kept the Find).  The rebuild previously deref'd pData first
(*pData + cnt = wild near-null read); fixed in-tree, this case pins
the pData-relative reads.

Fixture (reduced clone of the 0x5055C0 unmarshal case minus the
Find/baldur/game lanes):
- stack args BYTE* pData / DWORD dwSize pushed by VALUE; dwSize=8
  (3+2+1+1+1; the final assert is cold).
- msgbuf preseeded 0x5A with payload planted at +3/+5/+6/+7.
- this+0xC..0x13 preseeded 0xDEADBEEF halves: every set stores all
  four fields over it, so the final state proves each store's WIDTH
  (a slipped width leaves 0xDE/0xBE/0xAD bytes behind).
- no call stubs at all: SPEC_MSG_HEADER_LENGTH live-read == 3 both
  sides; ours PDB layout asserts.
"""
import struct
from pathlib import Path

EXE_RUN = 0x5050C0
EXE_SPEC = 0x85E670           # exe SPEC_MSG_HEADER_LENGTH file-static

CASE = {
    'name': 'CMessageScreenShake::UnmarshalMessage',
    'short': 'msg screenshake unmarshal',
    'exe': EXE_RUN,
    'ours': ('map', '?UnmarshalMessage@CMessageScreenShake@@UAEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageScreenShake',
    'this_size': 0x14,        # 0xC head + WORD duration + CHAR magX + CHAR magY + BOOLEAN override
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'spec_orig': EXE_SPEC,
        'spec_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
    },
}

_BASE = dict(dur=250, mx=3, my=-2, ov=1, dwsz=8)

SETS = {
    # all four fields stored over the 0xDEADBEEF preseeds
    'ok':          dict(_BASE),
    # width/round-trip proof: WORD 0xFFFF, CHAR -128/+127, BOOLEAN raw 0x55
    # (a folded BOOLEAN store would clear 0x55 -> DIFF)
    'ok-extreme':  dict(_BASE, dur=0xFFFF, mx=-128, my=127, ov=0x55),
    # signedness proof: CHAR 0xFF reads back -1, +1 the other side
    'ok-neg':      dict(_BASE, dur=1, mx=-1, my=1),
    'ok-zero':     dict(_BASE, dur=0, mx=0, my=0, ov=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(0x14)      # CMessageScreenShake
    msgbuf = blk_alloc(0x20)    # marshaled special message
    pdcell = blk_alloc(4)       # pushed by value: holds msgbuf
    szcell = blk_alloc(4)       # pushed by value: holds dwSize

    # UnmarshalMessage(BYTE* pData, DWORD dwSize), both by value
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('pData', pdcell, 4, 'val'), ('dwSize', szcell, 4, 'val')])

    # marshaled payload at cnt=3 / 5 / 6 / 7 over the 0x5A seed
    m.uc.mem_write(msgbuf, b'\x5a' * 0x20)
    m.uc.mem_write(msgbuf + 3, struct.pack('<H', inp['dur'] & 0xFFFF))
    m.uc.mem_write(msgbuf + 5, struct.pack('<B', inp['mx'] & 0xFF))
    m.uc.mem_write(msgbuf + 6, struct.pack('<B', inp['my'] & 0xFF))
    m.uc.mem_write(msgbuf + 7, struct.pack('<B', inp['ov']))
    m.uc.mem_write(pdcell, struct.pack('<I', msgbuf))
    m.uc.mem_write(szcell, struct.pack('<I', inp['dwsz']))

    # every set stores all four fields over these: exact widths observable
    m.uc.mem_write(this + 0xC, struct.pack('<I', 0xDEADBEEF))
    m.uc.mem_write(this + 0x10, struct.pack('<I', 0xDEADBEEF))

    # live assert: SPEC_MSG_HEADER_LENGTH == 3 on BOTH sides
    got = struct.unpack('<I', bytes(m.uc.mem_read(
        addrs['spec_' + ('orig' if o else 'ours')], 4)))[0]
    assert got == 3, (side, 'SPEC_MSG_HEADER_LENGTH', got)
    if not o:
        # ours-side only: the vanilla exe has no .pdb to read
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        msg = layout.our_offsets(pdb, 'CMessage')
        sa = layout.our_offsets(pdb, 'CMessageScreenShake')
        assert msg['m_targetId'][0] == 4, 'm_targetId moved'
        assert sa['m_duration'][0] == 0xC, 'm_duration moved'
        assert sa['m_magnitudeX'][0] == 0xE, 'm_magnitudeX moved'
        assert sa['m_magnitudeY'][0] == 0xF, 'm_magnitudeY moved'
        assert sa['m_bOverride'][0] == 0x10, 'm_bOverride moved'
    return m
