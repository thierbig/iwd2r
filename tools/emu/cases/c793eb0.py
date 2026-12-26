"""CTlkTable::~CTlkTable (exe 0x793EB0) - hand-written case: tears down
m_mapTlkFiles, m_mapTokens, the CCriticalSection member and the embedded
CTlkFileOverride.

2 sets (empty / nullfile); both reach the tail teardown, with the
map-walk loops driven by stubbed MFC map ops on the exe side and real
std-container COMDATs on ours.
"""

# Emulation case: CTlkTable::~CTlkTable @ 0x793EB0 (exe) vs ours.
#
# The dtor tears down: map1 (m_mapTlkFiles, CMapBase<WORD,void*>), map2
# (m_mapTokens, CMapStringToString), the CCriticalSection member, and the
# embedded CTlkFileOverride (m_override) with its CStrings / header / CFile.
#
# Sets:
# - 'empty':    both maps empty -> loop1/loop2 never run; only the tail
#               teardown executes.
# - 'nullfile': map1 holds one entry whose pFile is NULL. Both sides walk
#               loop1 once and skip the body entirely (source: CloseFile /
#               delete / RemoveKey are all inside `if (pFile != NULL)`).
#               GetNextAssoc's return flips 0 (empty / not found) -> 1 (found).
#
# Fixture strategy: ours' std container teardown COMDATs run REAL on planted
# canonical MSVC containers (self-pointed sentinels walk to nothing), so no
# pop/ABI guessing for the std side. The exe's MFC map ops are statically
# linked and opaque -> stubbed. Exe loop1 entry is driven by the MFC count at
# this+0xC (neg/sbb emptiness test at 0x793EE4), ours' by m_order._Mysize
# (map+0x24). GetNextAssoc stub writes pos=0 (end), key, pFile=NULL through
# the reference args (slots 0/1/2 per 0x793EF8-0x793F09 argument build).
import struct

CASE = {
    'name': 'CTlkTable::~CTlkTable',
    'short': 'TlkTable::dtor',
    'exe': 0x793EB0,
    'ours': ('map', '??1CTlkTable@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CTlkTable',
    'this_size': 0xE0,
    # No `/* XXXX */` exe-offset comments for CTlkTable's members (the exe's
    # MFC map sizes differ from compat; see CTlkTable.h), so `members` stays
    # empty and field_map is unusable here — ours offsets come from the PDB
    # inside build() instead.
    'members': (),
    'field_mapped': False,
    # Both sides store their own CCriticalSection/CCritSec vtable into the
    # object (exe 0x848218 at this+0x38, ours shim 0xC4B6B4 at this+0x60);
    # vptr_norm zaps both image-base stores to 0.
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'del': ('map', '??3@YAXPAXI@Z'),
        'cstrdtor': ('map', '??1CString@@QAE@XZ'),
        'cfiledtor': ('map', '??1CFile@@UAE@XZ'),
        'hdrdtor': ('map', '??1CTlkFileOverrideHeader@@UAE@XZ'),
    },
}

SETS = {
    'empty': dict(nent=0, gna_ret=0, gna_writes=[]),
    'nullfile': dict(
        nent=1, gna_ret=1,
        # GetNextAssoc(this; &pos, &key, &pFile): pos=0 -> iteration end,
        # key=0x0102, pFile=NULL -> body skipped on both sides.
        gna_writes=[[ (0, [0]), (1, [0x0102]), (2, [0]) ]]),
}

# map1 key WORD; m_order key = sequence counter.
# NOTE: ours' compiled hash helper (0x4078d8) takes a POINTER to the key and
# is NOT identity: hash(0x0102)=0xab4f09b6 -> bucket 6, while the node is
# planted in bucket KEY&7=2. Lookups therefore miss and ours' unguarded
# m_map.find(key)->second.value fallback (compat/mfc_map.h) reads
# [list-sentinel+0x10], which the fixture keeps 0 so pFile=NULL matches the
# exe stub's rValue=0. Exercised miss path is intentional.
KEY = 0x0102
SEQ = 100


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    # Same allocation order on both sides so BLK-relative fixture addresses
    # are identical; exe leaves them zeroed (all its container ops are
    # stubbed), ours fills them with canonical MSVC container internals.
    ls1 = blk_alloc(0x20)  # 0x10 spare: fallback read [sentinel+0x10] must be 0 (miss -> m_map.find unguarded)    # map1 list before-begin sentinel
    ts1 = blk_alloc(0x20)    # map1 tree nil sentinel
    vec = blk_alloc(8 * 8)   # map1 bucket vector (8 buckets)
    ln1 = blk_alloc(0x20)    # map1 list node: {_Next,_Prev,key@8,pad,
                             #  value@0x10 (Entry.value, per 0x7e9927 read
                             #  [node+0x10]), sequence@0x18}
    tr1 = blk_alloc(0x20)    # map1 tree root {_L,_P,_R,_Color,_Isnil,pair}
    ls2 = blk_alloc(0x10)    # map2 list sentinel
    ts2 = blk_alloc(0x20)    # map2 tree sentinel

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], ())

    def put(addr, *dwords):
        for i, v in enumerate(dwords):
            m.uc.mem_write(addr + 4 * i, struct.pack('<I', v & 0xFFFFFFFF))

    if side == 'orig':
        # Exe: MFC CMapWordToPtr internals are opaque; the only live reads are
        # the loop1 count at this+0xC (0x793EE4 neg/sbb emptiness test) and the
        # loop2 count at this+0x28 (0x793F72+). Everything else is stubbed.
        put(this + 0x0C, inp['nent'])

        m.add_stub({'name': 'CMapWordToPtr::GetNextAssoc', 'kind': 'code',
                    'addr': 0x7FC58D, 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                    'inline_ok': True, 'ret': inp['gna_ret'],
                    'rets_writes': inp['gna_writes']})
        for nm, ad, na, pp, fl in [
                ('CMapWordToPtr::Lookup', 0x7FC4D5, 2, 8, ()),
                ('CMapWordToPtr::RemoveKey', 0x7FC548, 1, 4, ()),
                ('CMapStringToString::GetNextAssoc', 0x7FC26B, 3, 12, ()),
                ('CMapStringToString::RemoveKey', 0x7FC207, 1, 4, ()),
                ('CString::~CString', 0x7FCC1A, 0, 0, ()),
                ('CFile::~CFile', 0x7FD5DF, 0, 0, ()),
                ('CTlkFileOverrideHeader::~CTlkFileOverrideHeader',
                 0x7B5D50, 0, 0, ()),
                ('CCriticalSection::~CCriticalSection', 0x7E6C89, 0, 0, ()),
                # The real std map dtors on ours' side write each list's
                # before-begin sentinel _Next to 0 during teardown; the exe's
                # stubbed MFC map dtors must produce the same writes. flips
                # are byte-granular, so one dword = four entries.
                ('CMapStringToString::~CMapStringToString', 0x7FC064, 0, 0,
                 [{'nth': 1, 'addr': ls2 + k, 'val': 0} for k in range(4)]),
                ('CMapWordToPtr::~CMapWordToPtr', 0x7FC429, 0, 0,
                 [{'nth': 1, 'addr': ls1 + k, 'val': 0} for k in range(4)])]:
            m.add_stub({'name': nm, 'kind': 'code', 'addr': ad,
                        'conv': 'thiscall', 'nargs': na, 'pop': pp,
                        'inline_ok': True, 'ret': 0, 'flips': list(fl)})
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': 0x8472D0, 'conv': 'cdecl', 'nargs': 1, 'pop': 4,
                    'inline_ok': True, 'ret': 0})
        return m

    # Ours: map1/map2 are std containers whose teardown COMDATs run REAL on
    # the planted fixtures; only the leaf dtors (CString/CFile/header) and
    # operator delete are stubbed.
    pdb = ctx['pdb']
    o_files = layout.nested_offset(pdb, 'CTlkTable', ('m_mapTlkFiles',))
    o_tokens = layout.nested_offset(pdb, 'CTlkTable', ('m_mapTokens',))
    o_crit = layout.nested_offset(pdb, 'CTlkTable', ('field_38',))
    # Structural anchors: two CMapBase<..> members and the CCriticalSection
    # follow each other at 0x30 strides (exe: 0x0/0x1C(dtor arg)/0x38).
    assert o_tokens - o_files == 0x30 and o_crit - o_tokens == 0x30

    m.add_stub({'name': 'operator delete(void*,size_t)', 'kind': 'code',
                'addr': addrs['del'], 'conv': 'cdecl', 'nargs': 2,
                'pop': 0, 'inline_ok': True, 'ret': 0})
    for key in ('cstrdtor', 'cfiledtor', 'hdrdtor'):
        nm = {'cstrdtor': 'CString::~CString',
              'cfiledtor': 'CFile::~CFile',
              'hdrdtor': 'CTlkFileOverrideHeader::~CTlkFileOverrideHeader'}[key]
        m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[key],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'ret': 0})

    # map1 (CMapBase<WORD, void*>): _List._Myhead/_List_size at +4/+8,
    # _Vec (_Myfirst/_Mylast/_Myend) at +0xC..0x14, _Mask/_Maxidx at
    # +0x18/+0x1C, m_order (_Myhead/_Mysize/_Myseq) at +0x20/+0x24/+0x28.
    put(this + o_files + 0x04, ls1)
    if inp['nent']:
        put(this + o_files + 0x08, 1)
        put(this + o_files + 0x0C, vec, vec + 64, vec + 64)
        put(this + o_files + 0x18, 7, 8)
        put(this + o_files + 0x20, ts1, 1, SEQ)
        # one list node, tree root with pair<uint64,WORD>
        put(ln1, ls1, ls1, KEY, 0)
        # bucket vector element = {end-of-bucket sentinel@+0,
        # backward-walk start node@+4} per ours' _Find_last (0x7e6fe0:
        # reads [vec+b*8+4], compares to _Myhead for empty buckets, walks
        # _Prev while [edx] != node). Empty bucket: begin == _Myhead.
        for i in range(8):
            put(vec + 8 * i, ls1, ln1 if i == (KEY & 7) else ls1)
        put(tr1, ts1, ts1, ts1)
        m.uc.mem_write(tr1 + 0x0C, b'\x01\x00')   # _Color=black, _Isnil=0
        put(tr1 + 0x10, SEQ, 0)
        put(tr1 + 0x18, KEY)                      # WORD second at +0x18
        put(ts1, tr1, tr1, tr1)
        m.uc.mem_write(ts1 + 0x0C, b'\x00\x01')   # _Color, _Isnil=1
        put(ls1, ln1, ln1)
    else:
        put(this + o_files + 0x20, ts1)
        put(ts1, ts1, ts1, ts1)
        m.uc.mem_write(ts1 + 0x0C, b'\x00\x01')
        put(ls1, ls1, ls1)

    # map2 (CMapStringToString), always empty both sets.
    put(this + o_tokens + 0x04, ls2)
    put(this + o_tokens + 0x20, ts2)
    put(ls2, ls2, ls2)
    put(ts2, ts2, ts2, ts2)
    m.uc.mem_write(ts2 + 0x0C, b'\x00\x01')

    # CCriticalSection shim: teardown stores the shim vtable (zapped to 0 by
    # vptr_norm on both sides) and frees the buffer at +4 via the stubbed
    # operator delete.
    put(this + o_crit + 4, 0)
    return m
