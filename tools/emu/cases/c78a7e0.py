"""CResFile::ReadResource -- 0x78A7E0 (exe) / ?ReadResource@CResFile@@QAEIIPAXII@Z (ours).

UINT CResFile::ReadResource(RESID resID, LPVOID lpBuf, UINT nCount, UINT nOffset)
thiscall; callee-cleans ret 0x10 (4 stack args).

exe 0x78a7e0 (listing-verified):
  0x78a7e4 test ebp,ebp        (arg1 lpBuf NULL -> fail tail 0x78a8f6 xor eax/ret 0x10)
  0x78a7f0 mov eax,[ecx+0x24]; test; je fail   (m_bOpen)
  0x78a7fb mov esi,[ecx+0x14]; test; je 0x78a8c6  (m_pHeader NULL -> field_20 arm)
  -- BIFF var arm ((resID & 0xFC000)==0), 0x78a814:
  0x78a814 mov edx,[esi+8]     (BIFF_HEADER::nVarRes at +8)
  0x78a815 and eax,0x3fff; cmp eax,edx; jae fail
  0x78a820 shl eax,4; add eax,[ecx+0x18]   (m_pVarEntries, 16-byte BIFF_VARTABLEENTRY)
  0x78a829 mov edx,[eax+8]; cmp ebx(arg2 nCount),edx; jbe/cmovb  (clamp vs nSize)
  0x78a833 mov eax,[eax+4]; add eax,edi(arg3 nOffset)
  0x78a838 push 0; push eax; mov ecx,esi(&this+0x28); call [edx+0x28]  (vtable Seek)
  0x78a849 add ebp,edi; push ebx; push ebp; call [edx+0x34]            (vtable Read)
  -- BIFF fixed arm ((resID & 0xFC000)!=0), 0x78a862:
  0x78a865 shr eax,0xe; and eax,0x3f; cmp eax,[esi+0xc]; ja fail  (nFixedRes at +0xC)
  0x78a873 lea edi,[esi+eax*4] where eax=idx*5 -> pEntry=m_pFixedEntries + idx*0x14
           (ours indexes [nIndex-1]; fields nOffset@+4=[edi-0x10], nNumber@+8=[edi-0xc],
            nSize@+0xC=[edi-8] -- identical arithmetic both sides)
  0x78a87f cmp edx(resID&0x3fff),[edi-0xc](nNumber); jae fail
  0x78a88a imul eax,[edi-8](nSize); add [edi-0x10](nOffset); add arg3
  -- same Seek/Read pair as the var arm; epilogue ret 0x10; pass-through of Read's eax.
  -- field_20 arm 0x78a8c6: [ecx+0x20] NULL -> fail; else Seek(0,0); Read(lpBuf+nOffset, nCount) unclamped.

ours build 0x6efda0 (disasm-verified, identical logic instruction-for-instruction):
  lpBuf NULL 0x6efdab; m_bOpen [edi+0x24] 0x6efdb3; m_pHeader [edi+0x14] 0x6efdbd;
  fixed arm decode shr 0xe/and 0x3f vs [ecx+0xc] 0x6efdd3-0x6efddb; pEntry
  [edi+0x1c]+idx*0x14 0x6efded-0x6efdf4; nNumber bound 0x6efdf0; nSize clamp
  cmova 0x6efe08; Seek arg nSize*num+nOffset_entry+arg3 0x6efe0b-0x6efe16;
  Read buf arg3+lpBuf 0x6efe27-0x6efe2a; var arm [edi+0x18]+idx*0x10 0x6efe4b;
  field_20 arm 0x6efe66; fail tail xor eax,eax ret 0x10 0x6efe94.
  THE EMBEDDED CFile vtable slots differ by class layout: ours calls Seek at
  [eax+0x10] (0x6efe1a/0x6efe61/0x6efe76) and Read at [eax+8] (0x6efe24/0x6efe2e/
  0x6efe8b); the exe calls +0x28/+0x34 (0x78a8b1/0x78a8bc etc). That is an
  ours-CFile class-hierarchy difference (different slot indices for the same two
  virtuals), not a ReadResource defect -- the fixture plants each side's stub
  pointers at the slots THAT side calls, and both sides' tripwire slots are
  noreturn, so a wrong slot on either side faults instead of passing silently.

Fixture: fake CResFile this blob (m_bOpen=TRUE, m_pHeader / m_pVarEntries /
m_pFixedEntries / field_20 planted per set) with an embedded fake CFile at
this+0x28 whose synthetic vtable carries the Seek/Read stubs and a noreturn
tripwire everywhere else (c5855b0 idiom). Entry tables are planted in blks
using ours' ChDataTypes.h layouts (BIFF_HEADER 0x14: nVarRes@+8 nFixedRes@+0xC;
BIFF_VARTABLEENTRY 0x10: nOffset@+4 nSize@+8; BIFF_FIXEDTABLEENTRY 0x14:
nOffset@+4 nNumber@+8 nSize@+0xC) -- CResFile member offsets live-checked
against the PDB below.

not driven: resID with flags!=0 but dir index 0 (m_pFixedEntries[-1] on both
sides -- identical pre-existing UB-shaped index, not ours' divergence).

Precedents: c5855b0 (synthetic vtable + STUB_PAGE stub addrs + noreturn
tripwire slots), c77e790 (same-class member offsets live-checked),
c77e830 (clean-build evidence flow).
"""

import struct
from pathlib import Path

STUB_PAGE = 0x61000000          # machine.STUB_PAGE
SEEKV = STUB_PAGE + 0x400   # synthetic vtable stubs (fixture-internal)
READV = STUB_PAGE + 0x440
TRIPV = STUB_PAGE + 0x480

_EXE_VTSLOTS = {'seek': 0x28, 'read': 0x34}     # call [edx+0x28]/[edx+0x34] 0x78a8b1/0x78a8bc
_OURS_VTSLOTS = {'seek': 0x10, 'read': 0x8}     # call [eax+0x10] 0x6efe1a / [eax+8] 0x6efe24

CASE = {
    'name': 'CResFile::ReadResource',
    'short': 'CResFile::ReadResource',
    'exe': 0x78A7E0,
    'ours': ('map', '?ReadResource@CResFile@@QAEIIPAXII@Z'),
    'convention': 'thiscall',
    'this_class': 'CResFile',
    'this_size': 0x3C,
    'members': ('m_pHeader', 'm_pVarEntries', 'm_pFixedEntries',
                'field_20', 'm_bOpen', 'm_cFile'),
    'field_mapped': False,
    'extra': {},       # all stubs are fixture-synthetic; no per-side addrs
    'returns': 'u32',
}

SETS = {
    # resID / buf / nCount / nOff / hdr('var'|'fix'|'mem') / nVar / nFixed /
    # v_off v_size (var entry) / f_off f_num f_size (fixed entry) / read_ret
    'read-var': dict(resID=0x0001, buf=1, nCount=0x10, nOff=0x40,
                     hdr='var', nVar=4, nFixed=2, v_off=0x1000, v_size=0x20,
                     f_off=0x20000, f_num=4, f_size=0x30, read_ret=0x10),
    'read-var-clamp': dict(resID=0x0001, buf=1, nCount=0x80, nOff=0x40,
                           hdr='var', nVar=4, nFixed=2, v_off=0x1000,
                           v_size=0x20, f_off=0x20000, f_num=4, f_size=0x30,
                           read_ret=0x20),
    'read-var-range-miss': dict(resID=0x0005, buf=1, nCount=0x10, nOff=0x40,
                                hdr='var', nVar=4, nFixed=2, v_off=0x1000,
                                v_size=0x20, f_off=0x20000, f_num=4,
                                f_size=0x30, read_ret=0),
    'read-fixed': dict(resID=0x40001, buf=1, nCount=0x10, nOff=0x80,
                       hdr='fix', nVar=4, nFixed=0x20, v_off=0x1000,
                       v_size=0x20, f_off=0x20000, f_num=4, f_size=0x30,
                       read_ret=0x10),
    'read-fixed-num-miss': dict(resID=0x40002, buf=1, nCount=0x10, nOff=0x80,
                                hdr='fix', nVar=4, nFixed=0x20, v_off=0x1000,
                                v_size=0x20, f_off=0x20000, f_num=1,
                                f_size=0x30, read_ret=0),
    'read-memfile': dict(resID=0x0001, buf=1, nCount=0x10, nOff=0x40,
                         hdr='mem', nVar=0, nFixed=0, v_off=0x1000,
                         v_size=0x20, f_off=0x20000, f_num=4, f_size=0x30,
                         read_ret=0x33),
    'read-null-buf': dict(resID=0x0001, buf=0, nCount=0x10, nOff=0x40,
                          hdr='var', nVar=4, nFixed=2, v_off=0x1000,
                          v_size=0x20, f_off=0x20000, f_num=4, f_size=0x30,
                          read_ret=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(0x3C)      # fake CResFile
    hdr = blk_alloc(0x14)       # BIFF_HEADER
    var = blk_alloc(0x40)       # BIFF_VARTABLEENTRY[4]
    fte = blk_alloc(0x140)      # BIFF_FIXEDTABLEENTRY[..] (dir idx 0x10 -> +0x12C)
    buf = blk_alloc(0x100)      # lpBuf target
    cells = blk_alloc(0x10)     # arg cells
    vt = blk_alloc(0x40)        # embedded CFile's synthetic vtable

    if side == 'ours':
        o = layout_ours(pe)
        assert o['m_pHeader'][0] == 0x14, o
        assert o['m_pVarEntries'][0] == 0x18, o
        assert o['m_pFixedEntries'][0] == 0x1C, o
        assert o['field_20'][0] == 0x20, o
        assert o['m_bOpen'][0] == 0x24, o
        assert o['m_cFile'][0] == 0x28, o
        slots = _OURS_VTSLOTS
    else:
        slots = _EXE_VTSLOTS

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x3C,
                [('resID', cells + 0x00, 4, 'val'),
                 ('lpBuf', cells + 0x04, 4, 'val'),
                 ('nCount', cells + 0x08, 4, 'val'),
                 ('nOffset', cells + 0x0C, 4, 'val')])

    buf_addr = buf if inp['buf'] else 0
    for k, v in enumerate((inp['resID'], buf_addr, inp['nCount'], inp['nOff'])):
        m.uc.mem_write(cells + 4 * k, pack('<I', v & 0xFFFFFFFF))

    m.set_this(0x24, pack('<I', 1))             # m_bOpen = TRUE
    m.set_this(0x28, pack('<I', vt))            # embedded fake CFile's vptr
    if inp['hdr'] == 'var':
        m.set_this(0x14, pack('<I', hdr))
        m.uc.mem_write(hdr + 0x8, pack('<I', inp['nVar']))    # nVarRes
        m.uc.mem_write(hdr + 0xC, pack('<I', inp['nFixed']))  # nFixedRes
        m.set_this(0x18, pack('<I', var))
        m.uc.mem_write(var + 0x4, pack('<I', inp['v_off']))   # entry0 nOffset
        m.uc.mem_write(var + 0x8, pack('<I', inp['v_size']))  # entry0 nSize
    elif inp['hdr'] == 'fix':
        m.set_this(0x14, pack('<I', hdr))
        m.uc.mem_write(hdr + 0x8, pack('<I', inp['nVar']))
        m.uc.mem_write(hdr + 0xC, pack('<I', inp['nFixed']))
        m.set_this(0x1C, pack('<I', fte))
        e = fte + (0x10 - 1) * 0x14             # dir idx 0x10 -> entry base+0x12C
        m.uc.mem_write(e + 0x4, pack('<I', inp['f_off']))     # nOffset
        m.uc.mem_write(e + 0x8, pack('<I', inp['f_num']))     # nNumber
        m.uc.mem_write(e + 0xC, pack('<I', inp['f_size']))    # nSize
    elif inp['hdr'] == 'mem':
        m.set_this(0x14, pack('<I', 0))         # m_pHeader NULL -> field_20 arm
        m.set_this(0x20, pack('<I', 0x2A))      # field_20 non-NULL

    for k in range(16):                         # tripwire every slot first
        m.uc.mem_write(vt + 4 * k, pack('<I', TRIPV))
    m.uc.mem_write(vt + slots['seek'], pack('<I', SEEKV))
    m.uc.mem_write(vt + slots['read'], pack('<I', READV))

    m.add_stub({'name': 'CFile::Seek', 'kind': 'code', 'addr': SEEKV,
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CFile::Read', 'kind': 'code', 'addr': READV,
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'default': {'ret': inp['read_ret']}})
    m.add_stub({'name': 'CFile::vtable-unhooked-slot', 'kind': 'code',
                'addr': TRIPV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'noreturn': True, 'inline_ok': True})
    return m


def layout_ours(pe):
    import layout
    return layout.our_offsets(Path(pe.path).with_suffix('.pdb'), 'CResFile')
