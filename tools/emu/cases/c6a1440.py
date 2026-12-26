"""CMemINIRes::GetLine (0x6A1440) vs ours.

CString thiscall with hidden sret ([esp+4]=sret, ecx=this, ret 4,
eax=sret on return). Exe decode 0x6a1440..0x6a152b: SEH frame
0x6a1440..0x6a144e; esi=[esp+0x20]=sret (0x6a1424..142c prologue);
mEOF test [edi+0x24] 0x6a145c/0x6a145f -> early arm 0x6a146b:
CString((char const*)0x8c5cf8 /* pooled "" */) into ECX=sret
(0x7fcc88), eax=esi, ret 4 at 0x6a148d -- mFilePosition/mEOF
untouched. Main path: start=end=[edi+0x20] mFilePosition, len=[edi+0x14]
mDataLength, mpData=[edi+0x10]; scan loop 0x6a1498..0x6a14ae stops at
'\\r'/'\\n' or len; CString((char*)(mpData+start), end-start) via
CString_ConstructWithLength 0x7fa7f5 into a frame temp (0x6a14b9..bf);
skip run: if end<len loop 0x6a14d9..0x6a14ea consuming '\\r'/'\\n' else
mEOF=TRUE 0x6a14d4; after the loop end>=len => mEOF=TRUE 0x6a14f0
(the loop's own exit condition IS that test); mFilePosition=end
0x6a14f3; copy-ctor temp->sret 0x7fc98f (0x6a14fa..01), dtor temp
0x7fcc1a (0x6a1513), eax=sret, ret 4 0x6a152b.

Ours (CMemINI.cpp GetLine, built out-of-line with __unwindfunclet/
__ehhandler symbols in CMemINI.obj) has the SAME shape including the
temp + copy-ctor + dtor sequence (no NRVO elision), verified by
disassembly of ??GetLine in the build map; the early arm likewise
constructs the pooled "" directly into the sret slot.

Stubs: both sides' four CString bodies are stubbed to primitives --
(char*,int) ctor plants an EMPTY sentinel word into the frame temp
(store_this through ECX; the temp lives in each side's own dropped
stack region), its two stack args COMPARE (mpData+start and the line
length -- that pair is the semantic core: same buffer offset + same
length), the copy-ctor is assign_ecx deref=True ([sret] = [temp] =
the same sentinel both sides), the dtor is a no-op, and the (char
const*) early-out ctor plants the sentinel straight into ECX=sret
(this slot compares -- the sret block is a fixture block -- while the
pooled-"" literal is masked: exe 0x8c5cf8 vs ours' own-image Empty
singleton). mFilePosition (+0x20) and mEOF (+0x24) writes land in the
registered this block and are compared by final state.
"""

from struct import pack

CASE = {
    'name': 'CMemINIRes::GetLine',
    'short': 'c6a1440',
    'exe': 0x6A1440,
    'ours': ('map', '?GetLine@CMemINIRes@@QAE?AVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CMemINIRes',
    'this_size': 0x28,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'u32',
    'extra': {
        'cstr_pbd_orig': 0x7FCC88,
        'cstr_pbd_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'cstr_pbdh_orig': 0x7FA7F5,
        'cstr_pbdh_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'cstr_copy_orig': 0x7FC98F,
        'cstr_copy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'cstr_dtor_orig': 0x7FCC1A,
        'cstr_dtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

_OFFS = {}

_EXE_OFFS = {
    # exe listing literals; ours-side values come from layout.our_offsets.
    'data': 0x10,   # 0x6a1492 mov ebp,[edi+0x10] (CMemINIRes::mpData)
    'len': 0x14,    # 0x6a1495 mov edx,[edi+0x14] (mDataLength)
    'pos': 0x20,    # 0x6a1490 mov esi,[edi+0x20] (mFilePosition)
    'eof': 0x24,    # 0x6a145c cmp dword [edi+0x24] (mEOF)
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        o = layout.our_offsets(pdb, 'CMemINIRes')
        off = {
            'data': o['mpData'][0],
            'len': o['mDataLength'][0],
            'pos': o['mFilePosition'][0],
            'eof': o['mEOF'][0],
        }
        assert off['data'] == 0x10 and off['len'] == 0x14, 'exe mpData/mDataLength'
        assert off['pos'] == 0x20 and off['eof'] == 0x24, 'exe pos/mEOF'
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = _build_offsets(side, pe)
    this = blk_alloc(CASE['this_size'])
    buf = blk_alloc(max(len(inp['data']), 1))
    sret = blk_alloc(4)
    empty = blk_alloc(4)  # shared sentinel word for the returned CString
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sret', sret, 4, 'ref')])
    m.uc.mem_write(buf, bytes(inp['data']))
    m.set_this(off['data'], pack('<I', buf))
    m.set_this(off['len'], pack('<I', len(inp['data'])))
    m.set_this(off['pos'], pack('<I', inp['start']))
    m.set_this(off['eof'], pack('<I', inp['eof']))

    # CString(char*, int) / CString_ConstructWithLength: plant the
    # sentinel into the frame temp (ECX = temp, dropped stack region);
    # the source pointer and length COMPARE -- that pair is the line.
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['cstr_pbdh_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'action': 'store_this', 'stores': [(0, 4, empty)],
                'ret': 'ecx'})
    # copy-ctor temp -> sret: [sret] = [temp] = sentinel both sides.
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': addrs['cstr_copy_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'inline_ok': True, 'action': 'assign_ecx', 'deref': True,
                'ret': 'ecx'})
    # ~CString: no-op (temp holds the sentinel; nothing to free).
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstr_dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    # CString(char const*) early-out ctor: ECX = the sret block (this
    # slot compares), pooled-"" literal masked (own-image per side).
    m.add_stub({'name': 'CString::CString(char const*)', 'kind': 'code',
                'addr': addrs['cstr_pbd_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'action': 'store_this', 'stores': [(0, 4, empty)],
                'ret': 'ecx'})
    return m


def _s(data, start=0, eof=0):
    return {'data': data, 'start': start, 'eof': eof}


SETS = {
    'A-line-then-crlf': _s(b'name=value\r\nnext=2'),
    'B-eof-exactly-at-len': _s(b'abc'),
    'C-crlf-run-to-eof': _s(b'abc\r\n'),
    'D-empty-data': _s(b''),
    'E-preset-eof-early-out': _s(b'name=value\r\nnext=2', start=4, eof=1),
    'F-newline-only': _s(b'\n'),
    'G-mid-file-start': _s(b'aa\r\nbb\r\n', start=3),
    'H-last-line-no-eol': _s(b'abc\r\nxy', start=5),
}
