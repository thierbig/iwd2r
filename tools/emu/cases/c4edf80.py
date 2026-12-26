"""0x4EDF80 CtrlAltDelete_JeffKDefends() -- parameter-free cdecl wrapper.

exe 0x4EDF80 (docs/evidence/4EDF80.md, 31 bytes): push ecx / push esi /
mov esi,ecx / push ecx (temp CString slot) / mov ecx,esp /
mov [esp+8],esp (stages &temp over the saved-ecx slot -- stack write,
dropped from the write sequence) / push 0x8ABE04 ("JeffK2") /
call 0x7FCC88 (CString::CString(LPCTSTR), callee ret 4 -- no add esp at
0x4EDF7C) / mov ecx,esi / call 0x4EC390 (CreateCreature(this, CString),
callee ret 4) / pop esi / pop ecx / ret.  The exe never destroys the temp.
ours (src/CtrlAltDelete.cpp:855) is a cdecl free function:
CtrlAltDelete_CreateCreature(CString("JeffK2")) -- C++17 constructs the
prvalue directly into the parameter slot, and the cdecl caller destroys
the parameter after the call, so a ~CString stub may fire on ours only.

The whole verification lives in the stub-recorded bytes (free function:
no members, no this): the ctor stub appends the bytes at its arg0 (the
pushed literal -- exe image 0x8ABDFC vs ours' own .rdata copy, per-side
addresses masked by arg_masks) into the shared nblob, so identical
recorded bytes prove identical literal CONTENT; its 'repoint' stores the
nblob chars pointer through ECX into the temp object's m_pchData
(unrecorded -- the object lives on the stack on both sides); the
CreateCreature stub then appends the bytes at its arg0 (the by-value
CString object = that m_pchData pointer) into the shared wblob, proving
the constructed object actually reached the callee on both sides.
Per-side pops: exe CreateCreature is thiscall ret 4, ours is cdecl YAX
(caller cleans) -- without the split ESP desyncs after the call.

No branch arms and no input channel (the call is unconditional), so one
set; no stub ret drives control flow (both callers ignore the returns --
c4ec350 precedent), stub liveness is visible in the recorded nblob/wblob
bytes.
"""

import struct

CASE = {
    'name': 'CtrlAltDelete_JeffKDefends',
    'short': 'JeffKDefends',
    'exe': 0x4EDF80,
    'ours': '?CtrlAltDelete_JeffKDefends@@YAXXZ',
    'convention': 'cdecl',
    'this_class': None,   # free function, no this
    'this_size': 0,       # cdecl: no this is pushed (c4ed730 shape)
    'members': (), 'field_mapped': False,
    'returns': 'void',
    'extra': {
        'ctor_orig': 0x7FCC88,   # CString::CString(LPCTSTR) @0x4EDF90
        'ctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'cc_orig': 0x7FC98F,     # CString::CString(const CString&) insurance
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'spawn_orig': 0x4EC390,  # CreateCreature(this, CString) @0x4EDF97
        'spawn_ours': ('map', '?CtrlAltDelete_CreateCreature@@YAXVCString@@@Z'),
        'dtor_orig': 0x7FCC1A,   # ~CString: exe never calls it, ours may
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    # deterministic per-side allocation order -> identical blob addresses
    BLK_PTR[0] = BLK_LO
    nblob = blk_alloc(0x40)   # temp CString blob: header + "JeffK2"
    wblob = blk_alloc(0x40)   # CreateCreature witness blob
    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0, ())
    # CStringData headers (nRefs -1 locked, spare nAllocLength) + chars
    m.uc.mem_write(nblob, struct.pack('<iii', -1, 0, 0x40 - 12))
    m.uc.mem_write(wblob, struct.pack('<iii', -1, 0, 0x40 - 12))
    # temp construction: literal bytes land in nblob, and the blob pointer
    # is stored through ECX so the object's m_pchData reads the fixture
    m.add_stub({'name': 'CString::CString(LPCTSTR)', 'kind': 'func',
                'addr': addrs['ctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'append_str',
                'at': nblob + 12, 'repoint': nblob + 12,
                'arg_masks': [0, 0]})
    # insurance for a pre-C++17-style construct-then-copy shape on ours
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'func',
                'addr': addrs['cc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx', 'deref': True,
                'arg_masks': [0, 0], 'inline_ok': True})
    # the callee receives the by-value CString: appending the bytes at its
    # arg0 (the object's m_pchData) into wblob witnesses the whole chain.
    # exe side is declared 'stdcall' (not 'thiscall') so the call record
    # carries no receiver and matches ours' cdecl record -- c4ed730's
    # DisplayText shape; pop 4 vs 0 keeps ESP in sync (exe ret 4, ours
    # caller-cleans)
    m.add_stub({'name': 'CtrlAltDelete::CreateCreature', 'kind': 'func',
                'addr': addrs['spawn_' + side],
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'action': 'append_str', 'at': wblob + 12,
                'arg_masks': [0, 0]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'func',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


SETS = {
    'spawn': dict(),
}
