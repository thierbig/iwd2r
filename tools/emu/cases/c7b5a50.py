"""0x7B5A50 CTlkFileOverride::Open(const CString&, const CString&).

Open the two override data files.  exe (0x7B5A50-0x7B5AC9, ret 8,
void): virtual CFile::Open through [m_header vtable +0x20] (call
0x7B5A8C, args m_header.m_path.m_pchData, 0x3002 modeCreate|modeRead|
shareDenyWrite literal, NULL) -- the BOOL answer lands in byte
[esi+0x18] (m_header.m_bOpen, 0x7B5A91); 0 --> fail tail 0x7B5AE0
(byte [esi+0x4A] = bl = FALSE) and return.  Nonzero --> Unmarshal
0x7B5DE0 on m_header (call 0x7B5A98), then the same vcall through
[m_text vtable +0x20] (call 0x7B5AB2) into byte [esi+0x4A]
(m_text.m_bOpen); ret 8.  The SEH frame's unwind body at 0x7B5ACB
(0x7FD179 + resume 0x7B5AE3) is exception-path only -- not driven
here (the stubbed Open returns, it does not throw).
Ours (src/CTlkFileOverride.cpp Open): same two vcalls and the same
fail-tail write, reached the same way (header-Open call 0x7E5DA8 is
ours' compat slot +4, text-Open call 0x7E5DCE; Unmarshal is reached
through an incremental-link thunk 0x40D2F6 that jmps 0x7E5FE0 -- the
map-address stub still fires).  Ours additionally inlines a
CSingleLock guard over the static CCriticalSection s_tlkFileLock
(@0x00EA85DC, ?s_tlkFileLock@@3VCCriticalSection@@A): virtual Lock
call [eax+4] at 0x7E5D88 (push -1) and Unlock call [eax+8] at
0x7E5DEC, guard flag byte [ebp-0x10] -- the exe has no lock at all.
The emu never runs static ctors, so the static's vtable pointer is
zeroed; the fixture plants a fake 3-slot vtable over it and stubs
Lock/Unlock ours-only inline_ok (never enters the compared stream;
the compared stream is Open, [Unmarshal], Open and the two m_bOpen
byte writes).

Fixture: this = 0x4C CTlkFileOverride; fake vtables planted over
m_header (+8) and m_text (+0x36) holding ONE shared STUB_PAGE vstub
address at each side's OWN CFile::Open slot (exe MFC +0x20 = slot 8,
ours compat +0x4 = slot 1 -- documented vtable-order seam), per-
RECEIVER BOOL rets (ret_by_ecx on this+0x8 / this+0x36) drive the
m_bOpen bytes; Unmarshal stubbed both sides (receiver compared:
m_header); fake CCriticalSection vtable planted over the zeroed
s_tlkFileLock static (ours side only).  The two CString& args are
planted filename blobs (arg tokens compared).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CTlkFileOverride::Open',
    'short': 'TlkFileOverride::Open',
    'exe': 0x7B5A50,
    'ours': ('map', '?Open@CTlkFileOverride@@QAEXABVCString@@0@Z'),
    'convention': 'thiscall',
    'this_class': 'CTlkFileOverride',
    'this_size': 0x4C,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'um': 0x7B5DE0,        # CTlkFileOverrideHeader::Unmarshal (exe)
        'um_ours': ('map', '?Unmarshal@CTlkFileOverrideHeader@@QAEEXZ'),
        'lock_ours': ('map', '?s_tlkFileLock@@3VCCriticalSection@@A'),
    },
}

OPENV = 0x61000100   # shared CFile::Open vstub (STUB_PAGE family)
LOCKVT = 0x61000200  # fake CCriticalSection vtable (ours, planted)
LOCKL = 0x61000210   # ... slot 1 = Lock
LOCKU = 0x61000220   # ... slot 2 = Unlock


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    vb_h = blk_alloc(0x28)     # fake vtable for m_header (slot +0x20 used)
    vb_t = blk_alloc(0x28)     # fake vtable for m_text
    blob_h = blk_alloc(32)     # header filename CString blob
    blob_t = blk_alloc(32)     # text filename CString blob
    cell_h = blk_alloc(4)      # CString& arg 0 -> blob_h
    cell_t = blk_alloc(4)      # CString& arg 1 -> blob_t

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('hdr', cell_h, 4, 'ref'), ('txt', cell_t, 4, 'ref')])

    # one shared vstub address planted in both sides' fake vtables, at the
    # slot each side's OWN ABI calls for CFile::Open: the exe's MFC CFile
    # has Open at slot 8 (+0x20 -- pinned by the exe's call [edx+0x20] at
    # 0x7B5A8C), ours' compat CFile (mfc_file.h) has it at slot 1 (+0x4 --
    # pinned by ours' call [ecx+4] at 0x7E5D99 where ecx = [m_header]).
    # The per-side slot is a fixture seam (documented compat vtable-order
    # difference), the compared stream is the Open stub call itself.
    openslot = 0x20 if side == 'orig' else 0x4
    m.add_stub({'name': 'CFile::Open', 'kind': 'code', 'addr': OPENV,
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0, 0],
                # per-RECEIVER rets: ecx is m_header (this+0x8) or m_text
                # (this+0x36), so the text-fail arm is truly driven
                'ret_by_ecx': {this + 0x8: {'ret': inp['hdropen']},
                               this + 0x36: {'ret': inp['txtopen']}}})
    m.add_stub({'name': 'Unmarshal', 'kind': 'code', 'addr': a('um'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0]})
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        assert layout.nested_offset(pdb, 'CTlkFileOverride',
                                    ('m_header',)) == 0x8
        assert layout.nested_offset(pdb, 'CTlkFileOverride',
                                    ('m_text',)) == 0x36
        assert layout.nested_offset(pdb, 'CTlkFileOverride',
                                    ('m_header', 'm_bOpen')) == 0x18
        assert layout.nested_offset(pdb, 'CTlkFileOverride',
                                    ('m_text', 'm_bOpen')) == 0x4A
        # ours-only CSingleLock guard over the static CCriticalSection
        # s_tlkFileLock: the emu never runs static ctors, so the static
        # holds a NULL vtable pointer and ours' virtual Lock ([eax+4],
        # 0x7E5D88) would jump through zeros -- plant a fake 3-slot
        # vtable over the static and stub both virtuals ours-only
        # inline_ok (Lock rets TRUE so the Unlock arm is driven too).
        m.add_stub({'name': 'CCriticalSection::Lock', 'kind': 'code',
                    'addr': LOCKL, 'conv': 'thiscall', 'nargs': 1,
                    'pop': 4, 'arg_masks': [0, 0], 'ret': 1,
                    'inline_ok': True})
        m.add_stub({'name': 'CCriticalSection::Unlock', 'kind': 'code',
                    'addr': LOCKU, 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'ret': 1,
                    'inline_ok': True})
        m.uc.mem_write(addrs['lock_ours'], struct.pack('<I', LOCKVT))
        for off, tgt in ((0x4, LOCKL), (0x8, LOCKU)):
            m.uc.mem_write(LOCKVT + off, struct.pack('<I', tgt))

    for vb in (vb_h, vb_t):
        m.uc.mem_write(vb + openslot, struct.pack('<I', OPENV))
    m.uc.mem_write(this + 0x8, struct.pack('<I', vb_h))
    m.uc.mem_write(this + 0x36, struct.pack('<I', vb_t))
    for cell, blob, name in ((cell_h, blob_h, inp['hdrname']),
                             (cell_t, blob_t, inp['txtname'])):
        m.uc.mem_write(blob, struct.pack('<iii', 1, len(name), 16) +
                       name.encode() + b'\0')
        m.uc.mem_write(cell, struct.pack('<I', blob))
    return m


SETS = {
    # both files open: Open(hdr), Unmarshal, Open(txt); m_bOpen 1/1
    'open-both': dict(hdropen=1, txtopen=1, hdrname='TLKOVER.H',
                      txtname='TLKOVER.T'),
    # header open fails: no Unmarshal, m_header.m_bOpen = 0 and the
    # fail tail writes m_text.m_bOpen = FALSE
    'open-header-fail': dict(hdropen=0, txtopen=0, hdrname='TLKOVER.H',
                             txtname='TLKOVER.T'),
    # header ok, text open fails: Open, Unmarshal, Open; 1/0
    'open-text-fail': dict(hdropen=1, txtopen=0, hdrname='TLKOV2.H',
                           txtname='TLKOV2.T'),
}
