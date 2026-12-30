"""CTlkTable::~CTlkTable (exe 0x793EB0) - hand-written case: tears down
m_mapTlkFiles, m_mapTokens, the CCriticalSection member and the embedded
CTlkFileOverride.

11 sets (empty / nullfile + the second read's 9); all reach the tail
teardown, with the map-walk loops driven by stubbed MFC map ops on the exe
side and real std-container COMDATs on planted containers on ours.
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
#
# Second read (listing 0x793EB0-0x794047 against ours 0x827920 and the
# source): the two loop bodies and the tail, read side by side, are the same
# on both sides -- `if (pFile != NULL) { if (m_bOpened) CloseFile(swapped
# key); if (pFile != NULL) delete pFile; RemoveKey(key); }`, the token loop
# `RemoveKey(sToken)`, and the tail destroys m_text, m_header, the two
# CStrings in that order. 9 sets with a model of the map content drive what
# the first sets could not:
# - 'closed-file': pFile not NULL, m_bOpened 0 -> no CloseFile, delete.
# - 'open-miss':   key 0x0102, CloseFile looks up the SWAPPED key 0x0201
#                  (exe 0x793F23-0x793F2B `mov al,ch; mov dh,cl; mov dl,al`,
#                  ours `push key; push key>>8` into CloseFile 0x828730
#                  `(a3 << 8) | a2` with a2/a3 BYTEs), miss -> no Close.
# - 'open-same':   key 0x0202 swaps to itself: Close, m_bOpened cleared,
#                  delete.
# - 'swap-pair':   0x0102 -> A, 0x0201 -> B, both open. Round 1 closes B and
#                  clears B.m_bOpened; round 2 (B) therefore skips CloseFile:
#                  the second round is proven to re-read the flag.
# - 'pair-closed': A open, B closed: round 1 finds B under the swapped key
#                  and B is closed (no Close), round 2 (B) skips CloseFile:
#                  nothing is closed, both deleted -- the open A is deleted
#                  unclosed on both sides.
# - 'late-close':  A closed, B (key 0x0202, swaps to itself) open: the
#                  CloseFile path in the SECOND round closes B.
# - 'tokens':      one token: RemoveKey receives the KEY text (not the value).
# - 'both':        one file and one token, both loops in one run.
# - 'two-token':  two tokens: the token loop's back edge (second round hands
#                  out the second key after the first RemoveKey).
# Tried and dropped -- 'null-second' (round 2 hands out pFile NULL): the calls
# match, but the skipped entry stays in map1 and the dead maps count it in
# different fields: ours' real teardown leaves the std sizes at map+8 and
# map+0x24 at 1 (erase wrote 2-1, nothing clears them afterwards), while the
# exe's MFC count sits at map+0xC and its map dtor is a stub here. BLOCKED-
# LAYOUT: the dead container is not comparable byte for byte. The skipped
# body itself is driven by 'nullfile'.
# How ours is driven: lookups walk the planted list for the key, the two
# hash helpers return the key's bucket (BUCKET) and the token's rank,
# so ours' real GetNextAssoc / erase / unlink / teardown code runs on the
# planted containers; the exe's MFC ops are scripted from the same content
# (GetNextAssoc hands the entries out in order, Lookup answers by key,
# RemoveKey forgets its key).
# The compared stream: 'CTlkFile::Close' by object, the deleting dtor by
# object and its flag 1 (exe slot +4 = scalar deleting dtor 0x793D90, ours
# slot 0 = vector deleting dtor: compat CFile has 12 vtable entries against
# MFC's 20+, so Close sits at +0x20 instead of +0x4C -- a vtable LAYOUT
# difference of the compat class, BLOCKED-LAYOUT, not a behavioural one; a
# per-side fake vtable holds each side's real targets under one stub name),
# 'CMapStringToString::RemoveKey' by text, and the heap byte m_bOpened.
# Not compared: the planted nodes (scratch blocks: ours' real erase / unlink
# / teardown writes them, the exe's stubbed MFC ops write nothing -- hence
# EQUAL(state), not EQUAL) and the exe's map counts (planted unrecorded). The
# size fields in `this` end at 0 on both sides in every set because every
# set empties its maps before the teardown. No set lets the inlined
# CloseFile's Lookup answer TRUE with a NULL value: the exe re-reads the
# out-pointer and tests [it+0x10] unguarded (0x793F3C-0x793F40), ours'
# out-of-line CloseFile 0x828730 the same (0x82877A-0x82877D).
# Not tested: the bodies of Close, the deleting dtors, the CString / CFile /
# header / critical-section destructors, the MFC map internals.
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
        # second read: ours' CTlkFile vtable (Close +0x20, deleting dtor +0)
        'vtfile': ('map', '??_7CTlkFile@@6B@'),
        # ours' hash helpers and map finds (stubbed by content on the second
        # read's sets; see build())
        'hashrep': ('map', '??$_Hash_representation@G@std@@YAIABG@Z'),
        'findlast': (
            'map',
            '??$_Find_last@G@?$_Hash@V?$_Umap_traits@GUEntry@?$CMapBase@GPAX@@V?$_Uhash_compare@GUCMapKeyHash@@U?$equal_to@G@std@@@std@@V?$allocator@U?$pair@$$CBGUEntry@?$CMapBase@GPAX@@@std@@@4@$0A@@std@@@std@@IBE?AU?$_Hash_find_last_result@PAU?$_List_node@U?$pair@$$CBGUEntry@?$CMapBase@GPAX@@@std@@PAX@std@@@1@ABGI@Z'),
        'hasharr': ('map', '??$_Hash_array_representation@D@std@@YAIQBDI@Z'),
        'findlasts': (
            'map',
            '??$_Find_last@VCString@@@?$_Hash@V?$_Umap_traits@VCString@@UEntry@?$CMapBase@VCString@@V1@@@V?$_Uhash_compare@VCString@@UCMapKeyHash@@U?$equal_to@VCString@@@std@@@std@@V?$allocator@U?$pair@$$CBVCString@@UEntry@?$CMapBase@VCString@@V1@@@@std@@@5@$0A@@std@@@std@@IBE?AU?$_Hash_find_last_result@PAU?$_List_node@U?$pair@$$CBVCString@@UEntry@?$CMapBase@VCString@@V1@@@@std@@PAX@std@@@1@ABVCString@@I@Z'),
        'cstrassign': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cstrrel': ('map', '?Release@CString@@AAEXXZ'),
    },
}

SETS = {
    'empty': dict(nent=0, gna_ret=0, gna_writes=[]),
    'nullfile': dict(
        nent=1, gna_ret=1,
        # GetNextAssoc(this; &pos, &key, &pFile): pos=0 -> iteration end,
        # key=0x0102, pFile=NULL -> body skipped on both sides.
        gna_writes=[[ (0, [0]), (1, [0x0102]), (2, [0]) ]]),
    # ---- second read: 'files' = m_bOpened of each CTlkFile in the heap,
    # 'entries' = map1 content in iteration order as (key, file index or
    # None for a NULL value), 'tokens' = map2 content as (key, value).
    'closed-file': dict(files=[0], entries=[(0x0102, 0)]),
    'open-miss': dict(files=[1], entries=[(0x0102, 0)]),
    'open-same': dict(files=[1], entries=[(0x0202, 0)]),
    'swap-pair': dict(files=[1, 1], entries=[(0x0102, 0), (0x0201, 1)]),
    'pair-closed': dict(files=[1, 0], entries=[(0x0102, 0), (0x0201, 1)]),
    'late-close': dict(files=[0, 1], entries=[(0x0102, 0), (0x0202, 1)]),
    'tokens': dict(files=[], entries=[], tokens=[('TOKEN1', 'VALUE1')]),
    'two-token': dict(files=[], entries=[],
                    tokens=[('TOKEN1', 'VALUE1'), ('TOKEN2', 'VALUE2')]),
    'both': dict(files=[0], entries=[(0x0102, 0)], tokens=[('TOKEN1', 'VALUE1')]),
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
# bucket of each map1 key in the second read's sets (the hash helper is
# stubbed there to return it; one node per bucket)
BUCKET = {0x0102: 2, 0x0201: 1, 0x0202: 5}

EXE_LOOKUP = 0x7FC4D5
EXE_VTFILE = 0x85DD78       # exe CTlkFile vtable
EXE_CLOSE_SLOT = 0x4C       # CFile::Close
EXE_DTOR_SLOT = 0x04        # scalar deleting dtor (0x793D90)
OURS_CLOSE_SLOT = 0x20      # compat CFile::Close
OURS_DTOR_SLOT = 0x00       # vector deleting dtor


def _cstr(m, addr, limit=200):
    """NUL-terminated bytes at addr (latin-1), like machine.py's arg_cstr."""
    out = bytearray()
    while len(out) < limit:
        c = m.uc.mem_read(addr + len(out), 1)[0]
        if not c:
            break
        out.append(c)
    return out.decode('latin-1')


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, HEAP_LO, HEAP_SZ, Machine, blk_alloc
    from unicorn.x86_const import UC_X86_REG_ESP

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
    # second read: a second entry per map, map2's buckets, the per-side fake
    # CTlkFile vtable and the token texts (zero-filled: unused by the first
    # two sets).
    ln1b = blk_alloc(0x20)
    tr1b = blk_alloc(0x20)
    vec2 = blk_alloc(8 * 8)
    ln2 = blk_alloc(0x20)
    tr2 = blk_alloc(0x20)
    ln2b = blk_alloc(0x20)
    tr2b = blk_alloc(0x20)
    fakevt = blk_alloc(0x60)
    sblk = blk_alloc(0x100)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], ())

    def put(addr, *dwords):
        for i, v in enumerate(dwords):
            m.uc.mem_write(addr + 4 * i, struct.pack('<I', v & 0xFFFFFFFF))

    def u32(addr):
        return struct.unpack('<I', m.uc.mem_read(addr, 4))[0]

    def u16(addr):
        return struct.unpack('<H', m.uc.mem_read(addr, 2))[0]

    ents = inp.get('entries')
    live = ents is not None          # the second read's sets
    toks = inp.get('tokens', [])

    # Token texts in one scratch block, same addresses on both sides.
    texts = {}
    nxt = sblk
    for pair in toks:
        for t in pair:
            if t not in texts:
                texts[t] = nxt
                m.uc.mem_write(nxt, t.encode('ascii') + b'\0')
                nxt += len(t) + 1

    # CTlkFile objects in the HEAP region: their m_bOpened byte (+0x10, same
    # offset both sides) is compared state, so the heap snapshot is re-taken
    # after seeding. [+0] = the fake vtable of this side (scratch block).
    pf = []
    for opened in inp.get('files', []):
        pf.append(m.preseed_heap(
            0x24,
            struct.pack('<II', fakevt, 0) + b'\0' * 8 + bytes([opened]) + b'\0' * 0xB,
            0))
    if pf:
        m.heap_init = bytes(m.uc.mem_read(HEAP_LO, HEAP_SZ))

    if side == 'orig':
        gna1 = {'name': 'CMapWordToPtr::GetNextAssoc', 'kind': 'code',
                'addr': 0x7FC58D, 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'inline_ok': True}
        gna2 = {'name': 'CMapStringToString::GetNextAssoc', 'kind': 'code',
                'addr': 0x7FC26B, 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'inline_ok': True, 'ret': 0}
        acts = {}
        if live:
            # The MFC maps are the model: GetNextAssoc hands the entries out
            # in order, Lookup answers by the key it is asked for, RemoveKey
            # forgets its key.
            put(this + 0x0C, len(ents))
            put(this + 0x28, len(toks))
            gna1.update({
                'rets': [1] * len(ents),
                'rets_writes': [[(0, [i + 1 if i + 1 < len(ents) else 0]),
                                 (1, [(k, 2)]),
                                 (2, [pf[fi] if fi is not None else 0])]
                                for i, (k, fi) in enumerate(ents)]})
            gna2.update({
                'rets': [1] * len(toks),
                'rets_writes': [[(0, [i + 1 if i + 1 < len(toks) else 0]),
                                 (1, [texts[k]]), (2, [texts[v]])]
                                for i, (k, v) in enumerate(toks)]})
            bykey = {k: pf[fi] for k, fi in ents if fi is not None}

            def lookup_act(mach, raw):
                # Lookup(key, void** out): TRUE + *out only on a hit.
                p = bykey.get(raw[1] & 0xFFFF, 0)
                if p:
                    mach.uc.mem_write(raw[2], struct.pack('<I', p))
                    mach._rec_write(raw[2], 4, p)
                return (1 if p else 0, None)

            def remove_act(mach, raw):
                bykey.pop(raw[1] & 0xFFFF, None)
                return (0, None)

            def text_act(mach, raw):
                return (0, ['cstr:' + _cstr(mach, raw[1])])

            acts = {'CMapWordToPtr::Lookup': lookup_act,
                    'CMapWordToPtr::RemoveKey': remove_act,
                    'CMapStringToString::RemoveKey': text_act}
            # fake vtable: this side's real Close and scalar deleting dtor
            put(fakevt + EXE_CLOSE_SLOT, u32(EXE_VTFILE + EXE_CLOSE_SLOT))
            put(fakevt + EXE_DTOR_SLOT, u32(EXE_VTFILE + EXE_DTOR_SLOT))
            m.add_stub({'name': 'CTlkFile::Close', 'kind': 'code',
                        'addr': u32(EXE_VTFILE + EXE_CLOSE_SLOT),
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'ret': 0})
            m.add_stub({'name': 'CTlkFile::deleting dtor', 'kind': 'code',
                        'addr': u32(EXE_VTFILE + EXE_DTOR_SLOT),
                        'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                        'ret': 'ecx'})
        else:
            # Exe: MFC CMapWordToPtr internals are opaque; the only live reads
            # are the loop1 count at this+0xC (0x793EE4 neg/sbb emptiness
            # test) and the loop2 count at this+0x28 (0x793F72+).
            put(this + 0x0C, inp['nent'])
            gna1.update(ret=inp['gna_ret'], rets_writes=inp['gna_writes'])
        m.add_stub(gna1)
        m.add_stub(gna2)
        for nm, ad, na, pp, fl in [
                ('CMapWordToPtr::Lookup', 0x7FC4D5, 2, 8, ()),
                ('CMapWordToPtr::RemoveKey', 0x7FC548, 1, 4, ()),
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
            spec = {'name': nm, 'kind': 'code', 'addr': ad,
                    'conv': 'thiscall', 'nargs': na, 'pop': pp,
                    'inline_ok': True, 'ret': 0, 'flips': list(fl)}
            if nm in acts:
                spec['action'] = acts[nm]
            m.add_stub(spec)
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

    if not live:
        # map1 (CMapBase<WORD, void*>): _List._Myhead/_List_size at +4/+8,
        # _Vec (_Myfirst/_Mylast/_Myend) at +0xC..+0x14, _Mask/_Maxidx at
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

    # ---- second read, ours ------------------------------------------------
    # The containers are planted with the model's content (canonical MSVC
    # layout: list newest-first, m_order tree by sequence, one node per
    # bucket) and the real iteration / erase COMDATs walk and unlink them.
    # Only the two lookups are answered from the live list instead of the
    # hash table: the hash helper returns the key's bucket (BUCKET, where
    # the node is planted) and the find walks the list for the key.
    def walk(mach, base, same):
        head = u32(base + 4)
        node = u32(head)
        while node != head and not same(node):
            node = u32(node)
        return node if node != head else 0

    def find_word(mach, raw):
        # raw = [map, &result pair, &key WORD, hash]
        key = u16(raw[2])
        node = walk(mach, raw[0], lambda n: u16(n + 8) == key)
        mach.uc.mem_write(raw[1], struct.pack('<II', 0, node))
        return (raw[1], None)

    def find_text(mach, raw):
        # raw = [map, &result pair, &key CString, hash]
        text = _cstr(mach, u32(raw[2]))
        node = walk(mach, raw[0],
                    lambda n: _cstr(mach, u32(n + 8)) == text)
        mach.uc.mem_write(raw[1], struct.pack('<II', 0, node))
        return (raw[1], None)

    tkeys = [k for k, _v in toks]

    # ours hashes the key text three times per round (GetNextAssoc's find,
    # RemoveKey's find, the bucket erase). Only RemoveKey's call is compared,
    # with the exe's RemoveKey: its return address is found in the code, not
    # pinned (the three calls of the hash helper in this destructor).
    base = addrs[side]
    code = bytes(m.uc.mem_read(base, 0x600))
    sites = []
    for i in range(len(code) - 5):
        if code[i] != 0xE8:
            continue
        tgt = base + i + 5 + struct.unpack('<i', code[i + 1:i + 5])[0]
        if tgt == addrs['hasharr']:
            sites.append(base + i + 5)
            continue
        # the map names the function; the incremental-link thunk jumps to it
        try:
            jmp = m.uc.mem_read(tgt, 5)
        except Exception:
            continue        # a 0xE8 byte inside another instruction's data
        if jmp[:1] == b'\xe9' and tgt + 5 + struct.unpack('<i', jmp[1:])[0] == addrs['hasharr']:
            sites.append(base + i + 5)
    assert len(sites) == 3, 'hash call sites in ~CTlkTable: %r' % (sites,)
    remove_site = sites[1]

    def hash_text(mach, raw):
        # raw = [bytes, length]; the bucket index is the token's rank.
        text = bytes(mach.uc.mem_read(raw[0], raw[1])).decode('latin-1')
        rec = None
        esp = mach.uc.reg_read(UC_X86_REG_ESP)
        if u32(esp) == remove_site:
            rec = ['cstr:' + text]
        return (tkeys.index(text) if text in tkeys else 0x7C, rec)

    def assign_act(mach, raw):
        # CString::operator=(const CString&): the texts are fixture literals,
        # so copy the pointer (the real copy allocates).
        v = u32(raw[1])
        mach.uc.mem_write(raw[0], struct.pack('<I', v))
        mach._rec_write(raw[0], 4, v)
        return (raw[0], None)

    m.add_stub({'name': 'std::_Hash_representation<WORD>', 'kind': 'code',
                'addr': addrs['hashrep'], 'conv': 'cdecl', 'nargs': 1,
                'pop': 0, 'inline_ok': True,
                'action': lambda mach, raw: (BUCKET[u16(raw[0])], None)})
    m.add_stub({'name': '_Hash::_Find_last<WORD>', 'kind': 'code',
                'addr': addrs['findlast'], 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'inline_ok': True, 'action': find_word})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['cstrassign'], 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'inline_ok': True, 'action': assign_act})
    if toks:
        # named like the exe call it stands for: compared by text
        m.add_stub({'name': 'CMapStringToString::RemoveKey', 'kind': 'code',
                    'addr': addrs['hasharr'], 'conv': 'cdecl', 'nargs': 2,
                    'pop': 0, 'action': hash_text})
        m.add_stub({'name': '_Hash::_Find_last<CString>', 'kind': 'code',
                    'addr': addrs['findlasts'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'inline_ok': True,
                    'action': find_text})
        # ~CString on a fixture literal: the real Release reads a header
        # the literal has not.
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['cstrrel'], 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'inline_ok': True, 'ret': 0})
    # fake vtable: this side's real Close and vector deleting dtor
    put(fakevt + OURS_CLOSE_SLOT, u32(addrs['vtfile'] + OURS_CLOSE_SLOT))
    put(fakevt + OURS_DTOR_SLOT, u32(addrs['vtfile'] + OURS_DTOR_SLOT))
    m.add_stub({'name': 'CTlkFile::Close', 'kind': 'code',
                'addr': u32(addrs['vtfile'] + OURS_CLOSE_SLOT),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'ret': 0})
    m.add_stub({'name': 'CTlkFile::deleting dtor', 'kind': 'code',
                'addr': u32(addrs['vtfile'] + OURS_DTOR_SLOT),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'ret': 'ecx'})

    def plant(base, ls, ts, ve, lns, trs, items):
        """items: [(key cell, value cell, bucket)] in insertion order (<= 2).
        CMapBase layout: _List._Myhead/_List_size +4/+8, _Vec +0xC..+0x14,
        _Mask/_Maxidx +0x18/+0x1C, m_order (_Myhead/_Mysize/_Myseq)
        +0x20/+0x24/+0x28. List node {_Next,_Prev,key@8,value@0x10,seq@0x18}
        newest first; tree node {_L,_P,_R,_Color,_Isnil,seq@0x10,key@0x18};
        bucket = {last node,+0 / first node,+4}, {head,head} when empty."""
        n = len(items)
        assert n <= 2
        put(base + 0x04, ls)
        if not n:
            put(base + 0x20, ts)
            put(ts, ts, ts, ts)
            m.uc.mem_write(ts + 0x0C, b'\x00\x01')
            put(ls, ls, ls)
            return
        put(base + 0x08, n)
        put(base + 0x0C, ve, ve + 64, ve + 64)
        put(base + 0x18, 7, 8)
        put(base + 0x20, ts, n, SEQ + n)
        put(ls, lns[n - 1], lns[0])       # head: _Next = newest, _Prev = oldest
        for i in range(8):
            put(ve + 8 * i, ls, ls)
        for i, (kc, vc, b) in enumerate(items):
            # a node links forward to the next-older node (the oldest closes
            # on the head: the _Hash destructor walks _Next until 0 after
            # clearing head->_Prev->_Next, 0x8274fb-0x827521) and back to the
            # next-newer one
            put(lns[i], lns[i - 1] if i else ls,
                lns[i + 1] if i + 1 < n else ls)
            put(lns[i] + 8, kc, 0)
            put(lns[i] + 0x10, vc, 0)
            put(lns[i] + 0x18, SEQ + i, 0)
            put(ve + 8 * b, lns[i], lns[i])
            put(trs[i] + 0x10, SEQ + i, 0)
            put(trs[i] + 0x18, kc)
        if n == 1:
            put(trs[0], ts, ts, ts)
            put(ts, trs[0], trs[0], trs[0])
        else:
            put(trs[0], ts, ts, trs[1])
            put(trs[1], ts, trs[0], ts)
            m.uc.mem_write(trs[1] + 0x0C, b'\x00\x00')   # red leaf
            put(ts, trs[0], trs[0], trs[1])
        m.uc.mem_write(trs[0] + 0x0C, b'\x01\x00')       # black root
        m.uc.mem_write(ts + 0x0C, b'\x00\x01')

    buckets = [BUCKET[k] for k, _fi in ents]
    assert len(set(buckets)) == len(buckets), 'one node per bucket'
    plant(this + o_files, ls1, ts1, vec, [ln1, ln1b], [tr1, tr1b],
          [(k, pf[fi] if fi is not None else 0, BUCKET[k]) for k, fi in ents])
    plant(this + o_tokens, ls2, ts2, vec2, [ln2, ln2b], [tr2, tr2b],
          [(texts[k], texts[v], i) for i, (k, v) in enumerate(toks)])

    # CCriticalSection shim: teardown stores the shim vtable (zapped to 0 by
    # vptr_norm on both sides) and frees the buffer at +4 via the stubbed
    # operator delete.
    put(this + o_crit + 4, 0)
    return m
