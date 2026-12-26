"""CASE 0x41CD10 CAIAction::SetString2(CString sText) -> void
(ours ?SetString2@CAIAction@@QAEXVCString@@@Z, src/CAIAction.cpp; assigns
m_string2 (this+0xC6) from the by-value CString param, then destructs the
param copy; thiscall ret 4).

Both compilers pass the 4-byte compat CString BY VALUE as raw stack bytes:
the callee's own arg slot IS the temp (exe `lea eax,[esp+0x10]` + `call
0x7FCD07` op= with `add ecx,0xC6` + `lea ecx,[esp+0x10]` `call 0x7FCC1A`
~CString before `ret 4`, listing 0x41CD60-0x41CD9E; ours `lea eax,[ebp+8]` +
ILT 0x40AC63 -> ??4CString / ILT 0x420266 -> ??1CString before ret 4).  The
harness plants that arg slot ('text' cell, mode 'val' pushes the object's
m_pData dword) with a pointer to a CStringData header + chars in the STACK
region (planted per set; stack-region writes drop, so the plant itself never
reaches the write-seq).

CString primitives are stubbed on both sides with the SAME stub names so the
call stream compares while the string internals stay out of the case by
construction (c41df20 doctrine -- the real pool machinery never runs on
either side):
- op= (exe 0x7FCD07 / ours ??4CString via ('map',...)) action 'assign_ecx':
  derefs the pushed temp address once and stores the m_pData dword through
  ECX (= this+0xC6), returning ECX.  Both real bodies (exe refcount dance,
  ours Assign) reduce to this store.
- ~CString (exe 0x7FCC1A / ours ??1CString via ('map',...)) plain ret: the
  temp dies at return, nothing observable (nRefs machinery never runs).

Strings lane reads the assigned CONTENT through the stored m_pData; the
ours m_string1 offset is patched live from the PDB (live-offsets rule; the
exe offsets 0xC6 (SetString2) / 0xC2 (SetString1) are listing facts and are asserted against the PDB).

Expected verdict: EQUAL(state) -- returns 'void' (EAX after the epilogue is
the dead op= return), representation writes drop, call stream is two
matching calls per side.
"""
import struct

CASE = {
    'name': 'CAIAction::SetString2',
    'short': 'SetString2: assign the by-value CString into m_string2',
    'exe': 0x41CD10,
    'ours': ('map', '?SetString2@CAIAction@@QAEXVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD6,           # exe sizeof, pinned by src/CAIAction.h static_asserts
    'members': (),               # this is never walked beyond m_string2 by either side
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
    'strings': [{'orig': 0xC6, 'ours': 0xC6, 'ours_shape': 'tstring'}],
    'extra': {
        'assign_orig': 0x7FCD07,   # exe CString::operator=(const CString&)
        'assign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'dtor_orig': 0x7FCC1A,     # exe ~CString
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xD6)
    tblk = blk_alloc(4)          # the by-value CString param object (m_pData cell)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xD6,
                [('text', tblk, 4, 'val')])
    text = inp['text'].encode('latin-1')
    m.set_arg('text', 0, struct.pack('<I', SRC + 12))
    hdr = struct.pack('<iii', 0, len(text), len(text))   # nRefs=0, len, len
    m.uc.mem_write(SRC, hdr + text + b'\0' * 8)

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        geo = layout.our_offsets(pdb, CASE['this_class'])
        # string lane ours offset lives too (c52ca10 / c4f8fa0 precedent);
        # assert it against the exe offsets the listing pins
        assert geo['m_string2'][0] == 0xC6, geo['m_string2']
        CASE['strings'][0]['ours'] = geo['m_string2'][0]

    def stub(name, addr, nargs, pop, action=None, inline=False):
        d = {'name': name, 'addr': addr, 'conv': 'thiscall',
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0},
             'inline_ok': inline}
        if action is not None:
            d['action'] = action
        m.add_stub(d)

    which = 'orig' if side == 'orig' else 'ours'
    stub('CString::op=', addrs['assign_' + which], 1, 4,
         action='assign_ecx')
    stub('CString::dtor', addrs['dtor_' + which], 0, 0)
    return m


SRC = 0x10020000                # param CStringData fixture (stack region)


SETS = {
    'plain': dict(text='Blah dee lah'),
    'empty': dict(text=''),
    'long': dict(text='GOBLIN2 attacks the party from the shadows at last'),
}
