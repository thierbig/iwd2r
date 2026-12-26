"""0x5003C0 CMessageFamiliarRemoveResRef::UnmarshalMessage -- differential emu case.

exe (disasm 0x5003C0, docs/evidence/5003C0.md): NULL guard -> UtilAssert
cold; cnt = SPEC_MSG_HEADER_LENGTH (exe file-static 0x85E670, live-read ==
3); CResRef::operator= (0x78AD40, receiver this+0xC, source pData+cnt) --
the REAL operator= runs on both sides unstubbed: it zero-fills, copies up
to 8 bytes uppercasing a-z (0x78AD5A-0x78AD66) stopping at NUL (0x78AD56),
and writes the result to the caller's sret temp (arg A); alignment =
pData[cnt+8] -> this+0x14 (0x5003FF..0x500407), level = pData[cnt+9] ->
this+0x15 (0x50040A..0x50040D); cnt(3+10)==dwSize assert cold; return TRUE
(0x500435).  Ours (src/CMessage.cpp:25372) same shape via its own
operator=(BYTE*) ('map','??4CResRef@@QAE?AV0@PAE@Z').

Fixture (clone of c5000c0 minus Find/baldur; value args BYTE* / DWORD):
- stack args are BYTE* pData / DWORD dwSize pushed by VALUE: two
  one-dword 'val' blocks, [pdcell]=msgbuf, [szcell]=13 (hdr 3 + 8 + 1 + 1;
  the final assert is cold at 13).
- msgbuf preseeded 0x5A with payload planted at +3 (resref 8) / +0xB
  (alignment) / +0xC (level) -- a header-length misread lands on filler.
- this+0xC..0x15 preseeded 0xDEAD garbage: a skipped assign or a missed
  uppercase is visible per byte.
- SPEC_MSG_HEADER_LENGTH live-read (exe 0x85E670 / ours map symbol) must
  equal 3 on both sides; message field offsets asserted against ours PDB.
"""
import struct
from pathlib import Path

EXE_RUN = 0x5003C0
EXE_SPEC = 0x85E670           # exe SPEC_MSG_HEADER_LENGTH file-static

CASE = {
    'name': 'CMessageFamiliarRemoveResRef::UnmarshalMessage',
    'short': 'msg famremresref unmarshal',
    'exe': EXE_RUN,
    'ours': ('map', '?UnmarshalMessage@CMessageFamiliarRemoveResRef@@UAEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageFamiliarRemoveResRef',
    'this_size': 0x18,        # 0xC CMessage head + CResRef 8 + 2 bytes
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'spec_orig': EXE_SPEC,
        'spec_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        # ours /MD CRT kit: MakeUpper (called from ours operator=) and the
        # /GS epilogue reach vcruntime imports the machine must bind
        'msetiat_ours': ('import', 'memset'),
        'mcpyiat_ours': ('import', 'memcpy'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
}

SETS = {
    'ok':    dict(resref=b'ARMS001\x00', al=7, lvl=2),
    'lower': dict(resref=b'armsgold', al=0xFF, lvl=0xFF),
    'short': dict(resref=b'ab\x00\x00\x00\x00\x00\x00', al=0x80, lvl=0x01),
    'zero':  dict(resref=b'\x00' * 8, al=0, lvl=0),
}


def stub(name, addr, conv, nargs, pop, **kw):
    d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
         'nargs': nargs, 'pop': pop}
    d.update(kw)
    return d


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(0x18)      # CMessageFamiliarRemoveResRef
    msgbuf = blk_alloc(0x20)    # incoming message buffer
    pdcell = blk_alloc(4)       # BYTE* pData by value
    szcell = blk_alloc(4)       # DWORD dwSize by value

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', pdcell, 4, 'val'), ('dwSize', szcell, 4, 'val')])

    m.uc.mem_write(this, b'\xde\xad\xde\xad' * 6)
    m.uc.mem_write(msgbuf, b'\x5a' * 0x20)
    m.uc.mem_write(msgbuf + 3, inp['resref'])
    m.uc.mem_write(msgbuf + 0xB, bytes([inp['al']]))
    m.uc.mem_write(msgbuf + 0xC, bytes([inp['lvl']]))
    m.uc.mem_write(pdcell, struct.pack('<I', msgbuf))
    m.uc.mem_write(szcell, struct.pack('<I', 13))

    # live assert: SPEC_MSG_HEADER_LENGTH == 3 on BOTH sides
    got = struct.unpack('<I', bytes(m.uc.mem_read(
        addrs['spec_' + ('orig' if o else 'ours')], 4)))[0]
    assert got == 3, (side, 'SPEC_MSG_HEADER_LENGTH', got)

    if not o:
        # ours-side only: the vanilla exe has no .pdb to read
        m.add_stub(stub('msetiat', addrs['msetiat_ours'], 'cdecl', 3, 0,
                        kind='iat', action='fill', inline_ok=True,
                        default={'ret': 0}))
        m.add_stub(stub('mcpyiat', addrs['mcpyiat_ours'], 'cdecl', 3, 0,
                        kind='iat', action='copy', inline_ok=True,
                        default={'ret': 0}))
        m.add_stub(stub('@__security_check_cookie@4',
                        addrs['secchk_ours'], 'cdecl', 0, 0, inline_ok=True,
                        keep_eax=True))
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        rr = layout.our_offsets(pdb, 'CMessageFamiliarRemoveResRef')
        assert rr['m_resRef'][0] == 0xC, ('m_resRef moved', rr['m_resRef'][0])
        assert rr['m_nAlignment'][0] == 0x14, 'm_nAlignment moved'
        assert rr['m_nLevel'][0] == 0x15, 'm_nLevel moved'
    return m
