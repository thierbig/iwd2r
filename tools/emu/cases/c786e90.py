"""0x786E90 CDimm::LocalGetFileStatus(const CString& sFileName,
CFileStatus& rStatus) -- MFC CFile probe for one file.

exe 0x786E90 (thiscall, ret 8: sFileName ptr @E+4, rStatus ptr @E+8;
~0x70 bytes, SEH frame handler 0x843dd8); ours
src/CDimm.cpp:1665 (LocalGetFileStatus, 0x4b88e0 in the build, same ABI:
ebp+8 sFileName, ebp+0xC rStatus; MSVC passes the by-value CString temp
as a hidden object pointer on the exe side, ours takes it by const& --
one dword arg both ways).  The body is one guard plus a CFile probe:
the GetLength() > 0 UTIL_ASSERT (exe reads nDataLength at
[m_pchData-8] 0x786eb0-0x786eb7 / ours `mov (%edi),%eax;
cmp %esi,-0x8(%eax)` 0x4b890c-0x4b8911; exe __LINE__ 0xeec = 3820 vs
ours 1671 -- legitimate source-position divergence), CFile::CFile()
on a 0x10-byte stack object (exe 0x786ed1 `lea ecx,[esp+8]` ->
0x7fd58a / ours 0x4b8913 -> thunk 0x416644 -> 0x9027a0), the Open call
with (m_pchData, 0x8000 typeBinary|modeRead, NULL) (exe VCALL
`call [edx+0x20]` 0x786eef through vtable 0x85fadc slot +0x20 =
0x7fd69c / ours DIRECT thunk 0x41783c -> 0x902d80 -- different
dispatch, same callee; ours' compat header declares no CFile derived
class so MSVC devirtualizes), GetStatus(&rStatus) on success only
(exe 0x786ef6 loads the untouched rStatus param and 0x786eff calls
0x7fdd05 / ours 0x4b8932-0x4b8938 -> thunk 0x4127ce -> 0x902ac0), the
~CFile teardown (exe 0x786f12 -> 0x7fd5df / ours 0x4b8942 -> thunk
0x41f000 -> 0x9027e0), and `return rc` (ret 8).

Stubbed, forming the compared stream: CFile::Open on both sides (exe
0x7fd69c / ours ?Open@CFile@@UAEHPBDIPAX@Z 0x902d80 -- per-set ret
picks success or failure; the real bodies call CreateFileA/GetFileAttr
APIs, outside the emulable surface, and the row only proves THIS
caller's arg shaping: path = the forwarded m_pchData, flags 0x8000,
pException NULL) and CFile::GetStatus on both sides (exe 0x7fdd05 /
ours ?GetStatus@CFile@@QBEHAAUCFileStatus@@@Z -- per-set ret; the exe
body memsets 0x118 and hits APIs).  CUtil::UtilAssert is stubbed
NORETURN on both sides (c4022e0 precedent: the exe falls through its
asserts while ours int3s after, so the post-assert path is an
emulation convention, not claimed behavior; arg_cstr pins the
expression CONTENT, which matches exactly: exe 0x8b9cfc / ours
0xc4e24c 'sFileName.GetLength() > 0', while the line number (exe
0xeec = 3820 vs ours 1671) and __FILE__ pointer are masked --
legitimate source-position divergence).

Runs NATIVE, no stub (both sides): the CFile ctor (exe 0x7fd58a is
four stores -- vtable 0x85fadc, m_hFile = -1, m_lastOp = 0, m_path =
the image empty-string static 0x8c1758; ours 0x9027a0 mirrors it) and
the dtor (exe 0x7fd5df checks m_hFile != -1 then closes -- the stubbed
Open never sets m_hFile so the close arm is dead; its
__security_check_cookie compares the frozen image cookie against
itself and passes).  Every store both make lands in the dropped stack
or image lanes (machine.py drops those write lanes; the image
empty-string static 0x8c1758 is the 589-596 precedent), so the
constructor/destructor substrate contributes nothing to the compared
stream while still setting up the real vtable the exe's vcall
dispatches through.

Honest data: sFileName rides a 'val' cell -> planted CString object
(one dword, m_pchData) -> planted VC6 CStringData blob in the block
lane (nRefs/nDataLength/nAllocLength/data, blob+12 = m_pchData), so
the GetLength read and the forwarded Open path arg compare absolutely.
rStatus rides a 'ref' cell: the machine pushes the cell address, and
both callers forward it untouched into GetStatus.

Sets: 'ok' (Open 1, GetStatus 1 -> ret 1), 'open-fail' (Open 0 ->
GetStatus skipped, ret 0), 'getstatus-fail' (Open 1, GetStatus 0 ->
ret 0), 'assert-empty' (nDataLength 0 -> the assert terminates both
sides at the identical recorded termination).

Precedents: c4022e0 (UtilAssert noreturn-both-sides), c782470 (CDimm
this fixture, planted CString object via 'val' cell), machine.py:589
(image-lane empty-string static dropped from the write sequence),
c7823C0 (same-class sibling committed the row before).
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified; the exe image never
# changes).  Ours resolves live through the build map by symbol.
EXE = {
    'open': 0x7FD69C,  # CFile::Open(char const*, UINT, CFileException*)
    'gs': 0x7FDD05,    # CFile::GetStatus(CFileStatus&)
    'ua': 0x780C00,    # CUtil::UtilAssert(int, char const*, char const*, int)
}

OURS = {
    'open': ('map', '?Open@CFile@@UAEHPBDIPAX@Z'),
    'gs': ('map', '?GetStatus@CFile@@QBEHAAUCFileStatus@@@Z'),
    'ua': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
}

CASE = {
    'name': 'CDimm::LocalGetFileStatus',
    'short': 'CDimm::LocalGetFileStatus',
    'exe': 0x786E90,
    'ours': 'CDimm::LocalGetFileStatus',
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x2A8,
    'members': (),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    fname = blk_alloc(4)          # sFileName 'val' cell: CString object ptr
    fobj = blk_alloc(4)           # planted CString object {m_pchData}
    rstatus = blk_alloc(4)        # rStatus 'ref' cell: pushed as the address

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('sFileName', fname, 4, 'val'),
                 ('rStatus', rstatus, 4, 'ref')])

    # VC6 CStringData: [nRefs, nDataLength, nAllocLength, data...] with
    # m_pchData = blob+12; GetLength reads nDataLength at m_pchData-8.
    data = b'' if inp['empty'] else inp['res'].encode('latin-1') + b'\0'
    blob = m.preseed_heap(12 + len(data),
                          struct.pack('<iii', 1, inp['empty'] and 0 or len(inp['res']),
                                      len(data)) + data, 0)
    m.uc.mem_write(fobj, struct.pack('<I', blob + 12))
    m.uc.mem_write(fname, struct.pack('<I', fobj))

    def stub(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    # --- watched, scripted callees (the compared stream) ---------------
    # Open(this, m_pchData, 0x8000, NULL): per-set ret picks the arm.
    stub('CFile::Open', 'open', 3, 12, rets=[inp['open_ret']])
    # GetStatus(this, &rStatus): reached only when Open succeeded.
    stub('CFile::GetStatus', 'gs', 1, 4, rets=[inp['gs_ret']])

    # --- CUtil::UtilAssert: noreturn on both sides (c4022e0) -----------
    # cdecl 4 args: line masked to 0 (exe 0xeec = 3820 vs ours 1671),
    # __FILE__ ptr masked to 0, expression ptr via arg_cstr (content
    # matches exactly), 4th arg 0 compares.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code', 'addr': a['ua'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 16, 'noreturn': True,
                'arg_masks': [0, 0, None, None],
                'arg_cstr': [None, None, True, None]})

    return m


SETS = {
    # Open ok, GetStatus ok -> ret 1.
    'ok': dict(res='AR4103.are', open_ret=1, gs_ret=1, empty=False),
    # Open fails -> GetStatus skipped, ret 0.
    'open-fail': dict(res='AR4103.are', open_ret=0, gs_ret=0, empty=False),
    # Open ok, GetStatus fails -> ret 0.
    'getstatus-fail': dict(res='AR4103.are', open_ret=1, gs_ret=0,
                           empty=False),
    # Zero-length name -> the GetLength assert terminates both sides.
    'assert-empty': dict(res='', open_ret=0, gs_ret=0, empty=True),
}
