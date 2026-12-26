"""0x500320 CMessageFamiliarRemoveResRef::MarshalMessage -- differential emu case.

exe (disasm 0x500320, docs/evidence/500320.md): NULL guard -> UtilAssert
cold; *dwSize = 10; STATICBUFFERSIZE file-static (0x8ABE0C) < 10 assert
cold with 0x4000 planted; GetResRef (0x78AA20, ecx = this+0xC) then two
dword copies move 8 RESREF bytes into (*pData)[0..7]; m_nAlignment
(this+0x14) lands at (*pData)[8] (0x50038C) and m_nLevel (this+0x15) at
(*pData)[9] (0x500398) -- i.e. the exe advanced cnt by RESREF_SIZE before
the byte stores (the stores' +8/+9 displacement is the folded cnt); final
cnt==dwSize assert folded to dwSize==10.  Ours (src/CMessage.cpp) was
MISSING the `cnt += RESREF_SIZE` after the memcpy: it clobbered
(*pData)[0]/[1] and tripped its own UTIL_ASSERT(cnt==dwSize) (2 vs 10);
fixed to match (cite 0x50038C/0x500398).

Fixture (c4ffda0 Marshal shape -- caller-provided static buffer):
- stack args BYTE** pData / DWORD* dwSize as 'ref': [bufslot]=buffer,
  [sizeslot]=0xBEEF seed so the *dwSize=10 store must land.
- buffer preseeded 0x5A: a wrong store offset leaves filler.
- resref bytes planted at this+0xC (exe literal; ours via layout offset,
  asserted == 0xC), alignment/level at +0x14/+0x15 likewise.
- one stub lane both sides: CResRef::GetResRef (exe 0x78AA20 / ours
  ('map','?GetResRef@CResRef@@QBEPBEXZ'), thiscall 0/0) returning the
  planted member address; buffer content proves the copy.
"""
import struct
from pathlib import Path

EXE_RUN = 0x500320
EXE_GETRES = 0x78AA20         # exe CResRef::GetResRef
EXE_STATICBUF = 0x8ABE0C      # exe STATICBUFFERSIZE file-static
RESREF = (0x41, 0x52, 0x4D, 0x53, 0x30, 0x30, 0x31, 0x00)

CASE = {
    'name': 'CMessageFamiliarRemoveResRef::MarshalMessage',
    'short': 'msg famremresref marshal',
    'exe': EXE_RUN,
    'ours': ('map', '?MarshalMessage@CMessageFamiliarRemoveResRef@@UAEXPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageFamiliarRemoveResRef',
    'this_size': 0x18,        # 0xC CMessage head + CResRef 8 + 2 bytes
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'getres_orig': EXE_GETRES,
        'getres_ours': ('map', '?GetResRef@CResRef@@QBEPBEXZ'),
        'sb_orig': EXE_STATICBUF,
    },
}

SETS = {
    'ok':    dict(resref=RESREF, al=7, lvl=2),
    'edge':  dict(resref=(0xFF, 0x12, 0x34, 0x56, 0x78, 0x9A, 0xBC, 0xDE),
                  al=0xFF, lvl=0xFF),
    'zero':  dict(resref=(0,) * 8, al=0, lvl=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(0x18)      # CMessageFamiliarRemoveResRef
    buf = blk_alloc(0x20)       # caller-provided static marshal buffer
    bufslot = blk_alloc(4)      # BYTE** pData: holds buf
    sizeslot = blk_alloc(4)     # DWORD* dwSize

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', bufslot, 4, 'ref'), ('dwSize', sizeslot, 4, 'ref')])

    m.uc.mem_write(this, b'\x00' * 0x18)
    m.uc.mem_write(buf, b'\x5a' * 0x20)
    m.uc.mem_write(bufslot, struct.pack('<I', buf))
    m.uc.mem_write(sizeslot, struct.pack('<I', 0xBEEF))

    if o:
        off_res, off_al, off_lvl = 0xC, 0x14, 0x15
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        rr = layout.our_offsets(pdb, 'CMessageFamiliarRemoveResRef')
        off_res = rr['m_resRef'][0]
        off_al = rr['m_nAlignment'][0]
        off_lvl = rr['m_nLevel'][0]
        # exe-side offsets asserted against ours layout
        assert off_res == 0xC, ('m_resRef moved', off_res)
        assert off_al == 0x14, ('m_nAlignment moved', off_al)
        assert off_lvl == 0x15, ('m_nLevel moved', off_lvl)

    m.uc.mem_write(this + off_res, bytes(inp['resref']))
    m.uc.mem_write(this + off_al, bytes([inp['al']]))
    m.uc.mem_write(this + off_lvl, bytes([inp['lvl']]))

    # exe reads STATICBUFFERSIZE as a variable; ours folds the #define
    if o:
        m.uc.mem_write(EXE_STATICBUF, struct.pack('<I', 0x4000))

    # both sides: GetResRef returns the planted member address so the
    # 8-byte copy into buf proves the source on each side
    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    w = 'orig' if o else 'ours'
    stub('CResRef::GetResRef', addrs['getres_' + w], 'thiscall', 0, 0,
         default={'ret': this + off_res})
    return m
