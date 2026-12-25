"""0x7B5C30 CTlkFileOverride::CloseFiles

Closes the TLK override's two open CFiles: one m_bOpen test and one virtual
CFile::Close per member -- exe vcall [vt+0x4c] (0x7b5c65 header, 0x7b5c76
text), ours compat-CFile vcall [vt+0x20] (0x7f22ce / 0x7f22e1); same two
receivers, this+8 and this+0x36, both layouts pinned by the header
static_asserts.  Each close is followed by the m_bOpen=FALSE store
(exe 0x7b5c68 / 0x7b5c79, ours 0x7f22d1 / 0x7f22e4 -- same bytes).

DEVIATION, kept on purpose (src/CTlkFileOverride.cpp:10, evidence Notes):
the port takes the file-lifecycle lock the exe lacks.  Ours builds a
CSingleLock on s_tlkFileLock and calls CSyncObject::Lock slot +4 (0x7f22b7,
INFINITE) / Unlock slot +8 (0x7f22fd) through a planted CCriticalSection
vtable; the exe has no lock at all.  The two lock vcalls are ours-only and
ride as inline_ok stubs, so the compared call stream is exactly the Close
sequence; the m_bOpen=FALSE stores carry which member each side closed.
"""
CASE = {
    'name': 'CTlkFileOverride::CloseFiles',
    'short': 'CTlkFileOverride::CloseFiles',
    'exe': 0x7B5C30,
    'ours': ('map', '?CloseFiles@CTlkFileOverride@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CTlkFileOverride',
    'this_size': 0x4C,
    'members': ('m_header', 'm_text'),
    'field_mapped': False,
    'extra': {'lock_ours': ('map', '?s_tlkFileLock@@3VCCriticalSection@@A')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    import layout
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    from member_case import make

    CLOSEV = STUB_PAGE + 0x100    # shared virtual Close, both images
    LOCKV = STUB_PAGE + 0x120     # CSyncObject::Lock   (ours only)
    UNLOCKV = STUB_PAGE + 0x140   # CSyncObject::Unlock (ours only)

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    if side == 'orig':
        # exe listing: m_header.m_bOpen [esi+0x18] = header+0x10
        # (0x7b5c55), m_text.m_bOpen [esi+0x4a] = text+0x14 (0x7b5c6b)
        hdr_bopen = off['m_header'] + 0x10
        txt_bopen = off['m_text'] + 0x14
    else:
        hdr_bopen = layout.nested_offset(ctx['pdb'], 'CTlkFileOverride',
                                         ('m_header', 'm_bOpen'))
        txt_bopen = layout.nested_offset(ctx['pdb'], 'CTlkFileOverride',
                                         ('m_text', 'm_bOpen'))
    m, _ = make(CASE, side, pe, addrs, ctx, seeds={
        hdr_bopen: bytes([inp['hdr'] & 0xFF]),
        txt_bopen: bytes([inp['txt'] & 0xFF]),
    })

    # One fake vtable per side serves both members: the exe's CFile has
    # Close in slot +0x4c, ours' compat CFile in slot +0x20; both point at
    # the SHARED Close vstub so the recorded stream is name + receiver.
    vt = blk_alloc(0x60)
    m.uc.mem_write(vt + (0x4C if side == 'orig' else 0x20),
                   struct.pack('<I', CLOSEV))
    m.uc.mem_write(m.this_addr + off['m_header'], struct.pack('<I', vt))
    m.uc.mem_write(m.this_addr + off['m_text'], struct.pack('<I', vt))

    if side == 'ours':
        critvt = blk_alloc(0x20)
        m.uc.mem_write(critvt + 4, struct.pack('<I', LOCKV))
        m.uc.mem_write(critvt + 8, struct.pack('<I', UNLOCKV))
        m.uc.mem_write(addrs['lock_ours'], struct.pack('<I', critvt))

    m.add_stub({'name': 'CFile::Close', 'kind': 'code', 'addr': CLOSEV,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CCriticalSection::Lock', 'kind': 'code',
                'addr': LOCKV, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 1}, 'inline_ok': True})
    m.add_stub({'name': 'CCriticalSection::Unlock', 'kind': 'code',
                'addr': UNLOCKV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 1}, 'inline_ok': True})
    return m


SETS = {
    'both-open': {'hdr': 1, 'txt': 1},
    'header-only': {'hdr': 1, 'txt': 0},
    'text-only': {'hdr': 0, 'txt': 1},
    'none-open': {'hdr': 0, 'txt': 0},
    'nonzero-flags': {'hdr': 0xFF, 'txt': 0x55},
}
