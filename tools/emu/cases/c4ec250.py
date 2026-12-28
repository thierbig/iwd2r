"""0x4EC250 CtrlAltDelete_MoveToArea(CString sAreaName) -- 232 bytes, ret 4.

exe 0x4EC250 (docs/evidence/4EC250.md): SEH frame, builds a CResRef from the
by-value CString param (real CResRef ctor 0x78A970 -> 0x78ACC0, no IAT, runs
on both sides), calls CDimmKeyTable::FindKey 0x78B410 (thiscall, 3 stack
args, callee pops 12) on chitin+0x78E (cDimm 0x542 + m_cKeyTable 0x24C).
Miss arm (NULL): "Error File " + sAreaName + " does not exist\\n" via the two
body-less MFC import thunks 0x7FCED7/0x7FCE63 (3 stack slots each, callee
pops 12) and CString::operator= 0x7FC98F into a below-frame slot, then
forwards to 0x4EC1C0 (cdecl, ret 4).  Hit arm: operator= copies the param
into a stack temp, real GetScreenWorld 0x438550 (mov eax,[ecx+0x1c88]; ret),
CScreenWorld::MoveToArea 0x690410 (thiscall, by-value CString, pops 4).

ours (src/CtrlAltDelete.cpp:36): same shape; the compat op+ chain is
inlined (no ??H symbol in the map) and really runs over a scripted malloc
import whose returns land in the BLK region ('other' lane -- final_state
replays this/arg/heap only, c4091b0's malloc-rets pattern); ours' dtor is
stubbed inline_ok so the LOCKED (nRefs=-1) planted param buffer is never
freed; ours' copy ctor and entry teardown run real on the same malloc
script.

The row's claims, all COMPARED stubs: (1) branch selection -- FindKey's per
set ret drives the arm on both sides, and its unmasked res-type/warning
args (1010, TRUE) plus the resref's 8 bytes (two dwords) are compared: both
sides' REAL CResRef ctors run, so the lowercase set proves ours uppercases
a-z into the stack buffer the stub derefs (never text: no NUL behind an
8-char name); (2) the hit arm's receiver --
the screen pointer is planted at each side's own chitin offset (exe 0x1C88
vs ours m_pEngineWorld from the PDB) and MoveToArea's `this` compares
equal; (3) the miss arm forwards to the row-1 handler 0x4EC1C0 (call
presence, per-side pops: exe ret 4 for its by-value CString, ours cdecl
caller-cleaned).

Round 2 (task 259): the message text and the name handed on are COMPARED
(claim 4).  The exe's MFC42 import thunks still have no emulable bodies, so
the case models them: the two operator+ thunks get case-local Python
actions whose concatenation is MFC semantics, not emulated code -- but
their operands are the exe's REAL pushes (the literal addresses 0x8ABD2C
"Error File " / 0x8ABD18 " does not exist\\n" are read from the image, the
CString operand from the planted buffer), and operator= is the 'init_cstr'
primitive (slot := source m_pchData).  So what is proven on the exe side is
the plumbing: which thunk gets which operand in which order, and which temp
is forwarded.  The DisplayText and MoveToArea stubs compare the chars of their by-value
CString argument (a by-value CString is pushed as its m_pchData pointer, so
arg_cstr reads the text itself; 'cstr:' tokens): "Error File <name> does not
exist\\n" against ours' really built chain, and the hit arm's MoveToArea text against the name as typed (never
the uppercased/truncated CResRef).  ours' malloc blocks are in the BLK
('other') lane, so only the text is compared, never the layout.
Returns 'void' -- callee ret and EAX ignored.
"""

import struct

CASE = {
    'name': 'CtrlAltDelete_MoveToArea',
    'short': 'MoveToArea',
    'exe': 0x4EC250,
    'ours': '?CtrlAltDelete_MoveToArea@@YAXVCString@@@Z',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'fk_orig': 0x78B410,
        'fk_ours': ('map',
                    '?FindKey@CDimmKeyTable@@QAEPAUCDimmKeyTableEntry@@'
                    'ABVCResRef@@HH@Z'),
        'mv_orig': 0x690410,
        'mv_ours': ('map', '?MoveToArea@CScreenWorld@@QAEXVCString@@@Z'),
        'dt2_orig': 0x4EC1C0,
        'dt2_ours': ('map', '?CtrlAltDelete_DisplayText@@YAXVCString@@@Z'),
        'cstrdtor_orig': 0x7FCC1A,
        'cstrdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'mcpyiat_ours': ('import', 'memcpy'),
        'msetiat_ours': ('import', 'memset'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    chitin = blk_alloc(0x2000)   # spans exe 0x1C88 and ours' m_pEngineWorld
    screen = blk_alloc(0x200)
    if side == 'orig':
        screen_load = 0x1C88
        keytab_load = 0x78E       # cDimm 0x542 + m_cKeyTable 0x24C
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        screen_load = ch['m_pEngineWorld'][0]
        keytab_load = layout.nested_offset(
            pdb, 'CBaldurChitin', ('cDimm', 'm_cKeyTable'))
    # cdecl takes no this, but Machine zeroes a this block unconditionally
    # (c43d590 precedent): give it a small dummy blob.
    this = blk_alloc(4)
    # LOCKED CStringData header (nRefs=-1) + chars; CString is one pointer
    # wide, by value = the pchData pointer.  The pushed dword is the arg
    # cell's CONTENT ('val' reads it, start() line ~279), so the cell lives
    # in its own block and set_arg loads the pch into it -- the text buffer
    # stays intact for the REAL CResRef ctor both sides run (arg_cstr
    # compares its NUL-padded 8-byte output).
    text = inp['text']
    cell = blk_alloc(4)
    sbuf = blk_alloc(12 + len(text) + 1)
    pch = sbuf + 12
    m = Machine(side, pe, addrs[side], 'cdecl', this, 4,
                [('sAreaName', cell, 4, 'val')])
    m.uc.mem_write(sbuf, struct.pack('<iii', -1, len(text), max(len(text), 4)))
    m.uc.mem_write(pch, text + b'\x00')
    m.set_arg('sAreaName', 0, struct.pack('<I', pch))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + screen_load, struct.pack('<I', screen))
    fk_ret = 0
    if inp.get('hit'):
        # fake CDimmKeyTableEntry* -- the handler only tests non-NULL; the
        # entry is never dereferenced (FindKey itself is stubbed).
        fk_ret = blk_alloc(0x40)
    # scripted malloc targets for ours' inlined op+ chain: 'other' lane
    # (final_state replays this/arg/heap only), 0x100 stride is far above
    # the CStringData header + text footprint.
    malloc_rets = [blk_alloc(0x100) for _ in range(12)]
    # Round 2: fresh case-owned buffers for the exe side's MODELLED operator+
    # products (CStringData header + chars; BLK = the 'other' lane).
    catbufs = [blk_alloc(0x100) for _ in range(2)]

    def deref(mach, cell):
        return struct.unpack('<I', mach.uc.mem_read(cell, 4))[0]

    def ctext(mach, addr):
        # the bytes behind _cstr_at's token (latin-1 round-trips every byte)
        return mach._cstr_at(addr)[len('cstr:'):].encode('latin-1')

    def concat(mach, ret_cell, data):
        # operator+ result: a new CStringData, LOCKED header so nothing would
        # ever free it; *sret := its chars, sret handed back (exe: push eax)
        buf = catbufs.pop(0)
        mach.uc.mem_write(buf, struct.pack('<iii', -1, len(data), 0x100 - 13))
        mach.uc.mem_write(buf + 12, data + b'\x00')
        mach.uc.mem_write(ret_cell, struct.pack('<I', buf + 12))
        return ret_cell

    def op_lit_cstr(mach, raw):
        # operator+(ret, LPCTSTR, const CString&): literal FIRST
        return concat(mach, raw[0],
                      ctext(mach, raw[1]) + ctext(mach, deref(mach, raw[2]))), None

    def op_cstr_lit(mach, raw):
        # operator+(ret, const CString&, LPCTSTR): literal SECOND
        return concat(mach, raw[0],
                      ctext(mach, deref(mach, raw[1])) + ctext(mach, raw[2])), None

    for stub in (
        # the row's claims: branch selection + resref normalization.  The
        # pushed &cResRef is a stack address on both sides -- arg_dwords
        # records the 8-byte buffer the REAL CResRef ctor built (two hex
        # dwords: uppercase for the lowercase set).  NOT arg_cstr: a CResRef
        # is exactly 8 chars with no NUL, so a text read of an 8-char name
        # (task 259's long sets) ran on into the stack bytes behind it --
        # exe: the SEH record, ours: one more dword first.  `this` is the planted
        # key-table address (raw per side, masked); 1010/TRUE compare full
        # width.
        {'name': 'CDimmKeyTable::FindKey', 'kind': 'code',
         'addr': addrs['fk_' + side], 'conv': 'thiscall',
         'nargs': 3, 'pop': 12,
         'arg_masks': [0, None, None, None],
         'arg_dwords': {1: [0, 4]},
         'default': {'ret': fk_ret}},
        # hit arm: which receiver MoveToArea lands on (planted screen at
        # each side's own offset) and WHICH name it is handed: the by-value
        # CString arg's chars, compared (exe: op='d copy of the param as
        # typed; ours: a real copy ctor product).  this = the planted screen,
        # raw (same BLK offset both sides).
        {'name': 'CScreenWorld::MoveToArea', 'kind': 'code',
         'addr': addrs['mv_' + side], 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_cstr': [None, True]},
        # miss arm: forwards to the row-1 handler with the whole message.
        # Call presence proves the arm; per-side pops (exe ret 4 pops its
        # by-value CString, ours cdecl caller-cleaned); the arg's chars are
        # the claim (exe: modelled op+ chain + op=; ours: real chain).
        {'name': 'CtrlAltDelete_DisplayText', 'kind': 'code',
         'addr': addrs['dt2_' + side], 'conv': 'cdecl',
         'nargs': 1, 'pop': 4 if side == 'orig' else 0,
         'arg_cstr': [True]},
        # CString teardown stays a no-op on both sides (ours' dtor MUST be
        # stubbed -- a real Release would free the LOCKED planted buffer;
        # the exe's modelled products are never released either).
        {'name': 'CString::~CString', 'kind': 'code',
         'addr': addrs['cstrdtor_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}, 'inline_ok': True},
        # exe-only (ours inlines its compat chain): the three MFC42 import
        # thunks.  inline_ok = the one-sided call is tolerated; the models
        # act, the records show the operands each thunk was handed.
        {'name': 'CString::operator=(const CString&)', 'kind': 'code',
         'addr': 0x7FC98F, 'side': 'orig', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
         'action': 'init_cstr', 'via': 'ecx_deref_arg0', 'inline_ok': True},
        {'name': 'operator+(LPCTSTR, const CString&)', 'kind': 'code',
         'addr': 0x7FCED7, 'side': 'orig', 'conv': 'stdcall', 'nargs': 3, 'pop': 12,
         'arg_cstr': [None, True, None], 'action': op_lit_cstr, 'inline_ok': True},
        {'name': 'operator+(const CString&, LPCTSTR)', 'kind': 'code',
         'addr': 0x7FCE63, 'side': 'orig', 'conv': 'stdcall', 'nargs': 3, 'pop': 12,
         'arg_cstr': [None, None, True], 'action': op_cstr_lit, 'inline_ok': True},
    ):
        m.add_stub(stub)
    if side != 'orig':
        # ours' inlined op+ chain, real op= and the CResRef operator=
        # (memset + memcpy) go through the CRT imports (c4091b0 kit):
        # malloc returns scripted BLK blocks (BLK is the 'other' lane
        # final_state never replays; their TEXT is what the DisplayText /
        # MoveToArea actions compare); free is suppressed so
        # the LOCKED planted param buffer survives inlined Releases; the
        # /GS cookie check keeps EAX.
        m.add_stub({'name': 'malloc', 'kind': 'iat',
                    'addr': addrs['malloc_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'rets': malloc_rets})
        m.add_stub({'name': 'free', 'kind': 'iat',
                    'addr': addrs['free_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['mcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'inline_ok': True,
                    'action': 'copy', 'default': {'ret': 0}})
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['msetiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'inline_ok': True,
                    'action': 'fill', 'default': {'ret': 0}})
        m.add_stub({'name': '@__security_check_cookie@4', 'kind': 'code',
                    'addr': addrs['secchk_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'keep_eax': True})
    return m


SETS = {
    's1-miss': dict(text=b'AR0100', hit=False),
    's2-lower-miss': dict(text=b'ar2000', hit=False),
    's3-hit': dict(text=b'AR3000', hit=True),
    # round 2: the message keeps the WHOLE name while the CResRef truncates
    # to 8; the empty name; the hit arm hands on the name as typed (lowercase
    # kept, never the uppercased resref) and longer than a resref.
    's4-long-miss': dict(text=b'AR12345678901234', hit=False),
    's5-empty-miss': dict(text=b'', hit=False),
    's6-lower-hit': dict(text=b'ar3000', hit=True),
    's7-hit-long': dict(text=b'AR40001234', hit=True),
}
