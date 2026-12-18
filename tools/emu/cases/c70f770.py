"""CGameChunk::~CGameChunk (0x70F770) vs ours'.

Member dtor on a zeroed chunk: EH prologue (TIB writes dropped), CSound dtor
on m_sound, animation-delete guard (skipped — m_animation NULL), CGameObject vtable
store (zapped), then the base dtor's inlined body — exe 0x4C7F60 is
CGameObject::RemoveFromArea (NOT the dtor symbol; the chunk dtor inlines
~CGameObject) — and the CString dtor on the +0x20 CAIObjectType::m_sName.
Fixture: the CSound dtor is a PAIRED STUB (its real body walks the
sound-mixer singleton [0x9060EC] — out of scope for a one-set dtor test);
exe 0x4C7F60 runs real and exits immediately on zeroed fields
([esi+0x12]==0 guard); the exe +0x20 CString is planted with the static
empty-string chars pointer 0x8C176C ([0x8C175C]+0xC, the sentinel the
CString dtor 0x7FCC1A checks against), and ours' +0x20 CString is planted
with the mfc_string EmptyData singleton terminator — both so each real
CString dtor takes its shared-empty no-free path instead of freeing a
zeroed buffer pointer.
"""
CASE = {
    'name': 'CGameChunk::~CGameChunk',
    'short': 'member dtor on zeroed chunk: CSound dtor stubbed, base no-op',
    'exe': 0x70F770,
    'ours': ('map', '??1CGameChunk@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameChunk',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'sd_orig': 0x7A8E20,
        'sd_ours': ('map', '??1CSound@@UAE@XZ'),
        'ed_ours': ('map', '?EmptyData@?A0x2ad95fdc@@YAPADXZ'),
    },
    'returns': 'void',
}

# exe: dword at 0x8C175C (CStringData header of the static empty string);
# m_pData == sentinel+0xC makes the VC6 CString dtor skip the refcount/free.
EXE_SENTINEL_ADDR = 0x8C175C


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x120)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x120, [])
    import struct
    if side == 'orig':
        # read the sentinel straight out of the mapped exe image
        sentinel = int.from_bytes(m.uc.mem_read(EXE_SENTINEL_ADDR, 4), 'little')
        m.uc.mem_write(this + 0x20, struct.pack('<I', sentinel + 0xC))
    else:
        # ours' EmptyData is `mov eax, <singleton>; ret` — the empty
        # CString's m_pchData is that immediate, read from the mapped image
        # (fact from ours' compiled disassembly, not a pinned literal).
        ed = addrs['ed_ours']
        assert m.uc.mem_read(ed, 1) == b'\xb8'
        empty = int.from_bytes(m.uc.mem_read(ed + 1, 4), 'little')
        m.uc.mem_write(this + 0x20, struct.pack('<I', empty))
    m.add_stub({
        'name': 'CSound::~CSound', 'kind': 'code',
        'addr': addrs['sd_' + side], 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
        'default': {'ret': 0},
    })
    return m


SETS = {'default': {}}
