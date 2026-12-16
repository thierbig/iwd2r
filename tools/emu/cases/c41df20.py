"""0x41DF20 CAIScriptFile::ReadToChar(sret, sLine, c) -> CString.

Pure CString prefix scan: construct an empty local, walk sLine's buffer
inline ([eax+esi], length re-read from [eax-8] each iteration), stop at
the first char equal to c, append every scanned char via
CString::operator+=(char) -- exe reuses the consumed stop-char arg slot
[esp+0x2C] as the += char temp (0x41dfae mov [esp+0x2C],al before
push/call 0x7FCFD1).  Break path 0x41DFC5 and length-exit converge on
one tail: copy-ctor 0x7FC98F into the sret (stack arg 1), dtor 0x7FCC1A
on the local, mov eax,esi (sret), ret 0xC.  this (ECX) is unused.
Static-empty literal for the local ctor = image 0x8C5CF8.

ABI: ret 0xC = 3 stack dwords (sret, const CString& sLine, char c).

Kept divergence (write shape only): ours NRVOs -- 0x488B20 constructs
sString DIRECTLY in the sret slot (ctor via ILT 0x40C973 ->
compat 0x8FBC00 ??0CString@@QAE@PBD@Z) and appends straight into it
(ILT 0x404336 -> 0x8FC050 ??YCString@@QAEAAV0@D@Z); no copy-ctor, no
dtor, no local.  The exe's local/copy-ctor/dtor tail is exe-only
mechanics (both one-sided inline_ok), and ours' NRVO means every
recorded receiver lands on the parked sret while the exe's land on its
stack local -- both normalize to STACK*.

Fixtures: sLine's CStringData (nRefs=0, len, len, chars) planted at
SRC=0x10020000 and the sret parked at SRET=0x10030000 -- both stack
region, so all result-buffer traffic (exe local + copy-ctor, ours
direct construction) is read-only or stack-dropped.  The sLine CString
object is a kept blk whose pch dword points at SRC+0xC; neither side
writes it.  The RESULT is pinned by the recorded op+= call stream:
receiver STACK* both sides, char byte-compared in append order
(arg_masks 0xFF -- ours pushes ECX with the sret pointer in its upper
bits, exe pushes the reused arg slot; only the low byte is meaningful).

Stubs (default ret 0 on all): ctor recorded on BOTH sides, the empty
literal arg compared via its bytes (arg_cstr -- exe 0x8C5CF8 / ours
image literal, both 'cstr:'); op+=(char) recorded on BOTH sides;
exe-only copy-ctor 0x7FC98F + dtor 0x7FCC1A inline_ok.  Real pool
machinery (AllocBuffer/ConcatCopy/CPlex) never runs on either side.

Expected verdict: EQUAL(state) per set -- no kept writes (arg blocks
untouched), return STACK* (the parked sret) on both sides.  Driven:
break at first occurrence, break at last char, no-stop length exit,
stop at index 0 (empty result), empty line (loop skipped).  Not driven:
exe op+= in-place-grow/ConcatCopy internals (helpers stubbed), sLine
nRefs<0 locked path (source never mutated by either side).
"""

import struct

EXE_CTOR = 0x7FCC88             # CString::CString(const char*)
EXE_PLUS = 0x7FCFD1             # CString::operator+=(char)
EXE_COPY = 0x7FC98F             # CString::CString(const CString&)
EXE_DTOR = 0x7FCC1A             # CString::~CString

CASE = {
    'name': 'CAIScriptFile::ReadToChar',
    'short': 'ReadToChar: append the sLine prefix before the stop char',
    'exe': 0x41DF20,
    'ours': ('map', '?ReadToChar@CAIScriptFile@@QAE?AVCString@@ABV2@D@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIScriptFile',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',            # sret on both sides -> STACK*
    'extra': {
        'ctor_orig': EXE_CTOR,
        'ctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'plus_orig': EXE_PLUS,
        'plus_ours': ('map', '??YCString@@QAEAAV0@D@Z'),
        'copy_orig': EXE_COPY,   # exe-only NRVO tail (inline_ok)
        'dtor_orig': EXE_DTOR,   # exe-only NRVO tail (inline_ok)
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    line = inp['line'].encode('latin-1')
    stop = inp['stop']
    sblk = blk_alloc(4)          # sLine CString object: pch -> SRC + 0xC
    rblk = blk_alloc(4)          # sret slot value = parked SRET address
    cblk = blk_alloc(4)          # stop char
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('sret', rblk, 4, 'val'), ('sline', sblk, 4, 'ref'),
                 ('stop', cblk, 4, 'val')])
    m.set_arg('sret', 0, struct.pack('<I', SRET))
    m.set_arg('sline', 0, struct.pack('<I', SRC + 12))
    m.set_arg('stop', 0, struct.pack('<I', ord(stop)))
    hdr = struct.pack('<iii', 0, len(line), len(line))
    m.uc.mem_write(SRC, hdr + line + b'\0' * 8)

    def stub(name, addr, nargs, pop, masks=None, cstr=None, inline=False):
        d = {'name': name, 'addr': addr, 'conv': 'thiscall',
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0},
             'inline_ok': inline}
        if masks is not None:
            d['arg_masks'] = masks
        if cstr is not None:
            d['arg_cstr'] = cstr
        m.add_stub(d)

    stub('CString::ctor', addrs['ctor_' + ('orig' if side == 'orig'
                                          else 'ours')],
         1, 4, cstr=[None, 1])
    stub('CString::op+=char', addrs['plus_' + ('orig' if side == 'orig'
                                               else 'ours')],
         1, 4, masks=[None, 0xFF])
    if side == 'orig':
        # exe-only NRVO tail: copy-ctor into the sret, dtor on the local
        stub('CString::copy-ctor', EXE_COPY, 1, 4, inline=True)
        stub('CString::dtor', EXE_DTOR, 0, 0, inline=True)
    return m


SRC = 0x10020000                # sLine CStringData fixture (stack region)
SRET = 0x10030000               # parked returned-CString slot (stack region)


SETS = {
    # stop char mid-string: append D A V A I, break at '#'
    'stop-mid': dict(line='DAVAI#REST', stop='#'),
    # stop char appears twice: break at the FIRST occurrence
    'stop-first-of-many': dict(line='A#B#C', stop='#'),
    # stop char absent: append all of sLine, exit on length
    'no-stop': dict(line='REST', stop='#'),
    # stop char at index 0: zero appends, empty result
    'stop-at-index0': dict(line='#REST', stop='#'),
    # empty line: loop skipped entirely (length <= 0 branch)
    'empty-line': dict(line='', stop='#'),
    # stop char is the LAST char: append REST then break
    'stop-last': dict(line='REST#', stop='#'),
}
