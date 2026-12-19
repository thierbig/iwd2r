"""Emulation case for exe CGameArea::GetEntryPoint 0x470D20.

Walks m_entryPoints (CTypedPtrList<CPtrList, CAreaFileCharacterEntryPoint*>,
list object at this+0x1D0) for the entry whose name matches sName, and on
match stores the entry's start x/y (zero-extended words) into ptEnter and
the facing into facing.  Listing (tmp/t122/470D20.txt) vs ours' build
(disassembly of 0x52B320):

- head: exe `mov esi,[ecx+0x1d4]` 0x470d22; ours same offset 0x52b325
  (m_entryPoints 0x1D0, CPtrList m_pNodeHead at +4).
- empty list: `test esi,esi; je` 0x470d28/0x470d2b -> 0x470d4e: pop
  edi/esi/ebx, `xor al,al` 0x470d50, `ret 0xc` -- out params untouched.
  ours 0x52b32e -> 0x52b34e, identical.
- walk: data = [node+8] exe 0x470d33 / ours 0x52b333; next = [node+0]
  exe 0x470d38 / ours 0x52b336.  No GetHeadPosition/GetNext calls on
  either side -- both walks are fully inlined.
- compare leaf: exe pushes 0x20 / [ebx] / edi and calls checkBufferForLStr
  0x7EA8C0 at 0x470d3e, caller-cleans `add esp,0xc` 0x470d43; ours pushes
  the same three and calls the ucrt _strnicmp import thunk
  `call dword ptr [0x1036ebc]` 0x52b33d, `add esp,0xc` 0x52b343.  Zero
  means match (`test eax,eax; je` 0x470d46 / 0x52b348).
- success: exe `xor ecx,ecx` 0x470d5a + `mov cx,[edi+0x20]` ->
  `mov [eax],ecx` 0x470d62, `xor edx,edx` 0x470d60 + `mov dx,[edi+0x22]`
  -> `mov [eax+4],edx` 0x470d6c (both zero-extend the words into dwords),
  facing `mov ax,[edi+0x24]` -> 16-bit `mov [ecx],ax` 0x470d75, `mov al,1`
  0x470d78.  ours uses movzx to the same effect 0x52b35a-0x52b370.
- no match after the walk: falls into the same xor al,al tail.

Conventions:
1.  Fields: exe literals m_entryPoints 0x1D0 (head +4),
    CAreaFileCharacterEntryPoint m_entryName 0x0 / m_startX 0x20 /
    m_startY 0x22 / m_facing 0x24; ours' live PDB offsets asserted equal
    (src/CGameArea.h 01D0, src/FileFormat.h 0000/0020/0022/0024).
2.  Compare leaf stubbed on BOTH sides with matching scripted 'rets' --
    exe's inlined-CRT checkBufferForLStr 0x7EA8C0 (direct call) is
    code-patched; ours' ucrt _strnicmp import slot is patched kind 'iat'
    (c41dfe0 strchr precedent).  Both are cdecl 3 args pop 0: exe
    caller-cleans at 0x470d43, ours at 0x52b343.  The stub's recorded
    args pin that both sides pass (entry name ptr, CString data ptr,
    32); the rets scripts drive the walk (0 = match, 1 = advance).
    Name folding itself is a CRT property on both sides -- exe 7EA8C0
    case-folds [0x41,0x5A] by +0x20 before comparing (decompile
    ghidra-exports/decompile/7EA8C0.c); ours delegates to ucrt
    _strnicmp -- so the scripted leaf does not mask a divergence in
    GetEntryPoint, whose only comparison interaction is the return
    value.
3.  CString seam: both sides inline operator PCSTR to a plain [arg0]
    load (exe `mov eax,[ebx]` 0x470d36; ours `push dword ptr [ebx]`
    0x52b33a) -- the fixture CString is a raw 4-byte blob holding the
    buffer pointer; no CString method is called.
4.  Fixture layout is deterministic per side (same blk_alloc order), so
    recorded blk tokens compare equal.

Sets vary which iteration matches (rets scripts), an empty list, a
no-match walk, and a swapped entry payload to prove the stores read the
matched entry's fields rather than constants.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (tmp/t122/470D20.txt)
EXE_EP_LIST = 0x1D0
EXE_ENAME = 0x0
EXE_SX = 0x20
EXE_SY = 0x22
EXE_FACE = 0x24
EXE_CBL = 0x7EA8C0

CASE = {
    'name': 'CGameArea::GetEntryPoint',
    'short': 'GetEntryPoint scans m_entryPoints by name',
    'exe': 0x470D20,
    'ours': 'CGameArea::GetEntryPoint',
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB00,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'cbl_orig': EXE_CBL,                    # exe compare leaf (direct)
        'cbl_ours': ('import', '_strnicmp'),    # ours' ucrt IAT slot
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    namebuf = blk_alloc(0x20)
    cstr = blk_alloc(4)          # CString object: [cstr] = buffer ptr
    ent_a = blk_alloc(0x28)
    ent_b = blk_alloc(0x28)
    node_a = blk_alloc(0xC)      # {next, prev, data}
    node_b = blk_alloc(0xC)
    pte = blk_alloc(8)           # ptEnter out blob
    fac = blk_alloc(2)           # facing out blob

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sName', cstr, 4, 'ref'),
                 ('ptEnter', pte, 8, 'ref'),
                 ('facing', fac, 2, 'ref')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ep = layout.our_offsets(pdb, 'CGameArea')['m_entryPoints'][0]
        eo = layout.our_offsets(pdb, 'CAreaFileCharacterEntryPoint')
        en = eo['m_entryName'][0]
        sx = eo['m_startX'][0]
        sy = eo['m_startY'][0]
        fc = eo['m_facing'][0]
        assert ep == EXE_EP_LIST, ep
        assert (en, sx, sy, fc) == (EXE_ENAME, EXE_SX, EXE_SY, EXE_FACE), \
            (en, sx, sy, fc)
    else:
        ep = EXE_EP_LIST
        en, sx, sy, fc = EXE_ENAME, EXE_SX, EXE_SY, EXE_FACE

    head = node_a if inp['linked'] else 0
    m.uc.mem_write(this + ep + 4, pack('<I', head))
    m.uc.mem_write(node_a, pack('<III', node_b, 0, ent_a))
    m.uc.mem_write(node_b, pack('<III', 0, 0, ent_b))
    for ent, name, x, y, f in ((ent_a, inp['nameA'], inp['ax'], inp['ay'],
                                inp['af']),
                               (ent_b, inp['nameB'], inp['bx'], inp['by'],
                                inp['bf'])):
        m.uc.mem_write(ent + en, name.encode('latin-1').ljust(0x20, b'\0'))
        m.uc.mem_write(ent + sx, pack('<HH', x, y))
        m.uc.mem_write(ent + fc, pack('<I', f))
    m.uc.mem_write(namebuf, inp['needle'].encode('latin-1').ljust(0x20,
                                                                  b'\0'))
    m.uc.mem_write(cstr, pack('<I', namebuf))
    m.uc.mem_write(pte, pack('<II', 0xBADC0DE0, 0xBADC0DE1))
    m.uc.mem_write(fac, pack('<H', 0xBADC))

    # Compare leaf: exe direct call (code patch), ours' import slot (iat
    # patch).  cdecl 3 pushed args, pop 0 -- caller cleans on both sides.
    m.add_stub({'name': 'checkBufferForLStr/_strnicmp',
                'kind': 'code' if side == 'orig' else 'iat',
                'addr': addrs['cbl_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0,
                'arg_masks': [None, None, None],
                'rets': inp['rets'],
                'inline_ok': True})
    return m


W = dict(linked=True, needle='PT10',
         nameA='pt10', ax=100, ay=200, af=6,
         nameB='PT20', bx=300, by=400, bf=12,
         rets=[0])

SETS = {
    # match on the first entry: stores 100/200/6, TRUE
    'first-match': dict(W),
    # first compare advances (ret 1), second matches: 300/400/12, TRUE
    'second-match': dict(W, needle='PT20', rets=[1, 0]),
    # every compare advances, walk runs off the tail: FALSE, out params
    # keep their poison
    'no-match': dict(W, needle='zz', rets=[1, 1]),
    # empty list: FALSE before any compare, out params untouched
    'empty-list': dict(W, linked=False, rets=[]),
    # same match script, different entry payload: stores follow the
    # entry's fields, not constants
    'alt-entry': dict(W, ax=301, ay=402, af=13),
}
