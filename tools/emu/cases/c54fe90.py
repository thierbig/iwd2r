"""Differential case for CVariableHash::FindKey (exe 0x54FE90).

Body shape (exe listing, /tmp/task121/54FE90.txt):
  sCopy(sVarName); sTemp();
  for each char of sVarName: if (sCopy[index] != ' ') sTemp += sCopy[index];
  sCopy = sTemp; sCopy = sCopy.SpanExcluding(" "); sCopy.MakeUpper();
  end = Hash(sCopy); probe walk: m_hashEntries[curr].GetName() == sCopy
  -> return &m_hashEntries[curr]; == "" -> NULL; curr++ / wrap / end->done.

Ours' compiled FindKey (VA 0x8167E0 in the build map) makes the same
semantic calls plus visible compiler plumbing; the watched (recorded)
stream is the SEMANTIC sequence only -- operator+=(char) per stripped
char, SpanExcluding, MakeUpper, ctor(LPCTSTR) inside each GetName, and
the probe compares (exe in-image CRT strcmp 0x7E7A54 vs ours'
CStringCompare) -- while all CString plumbing (copy ctor, default ctor,
operator=, dtors) is inline_ok=True hidden stubs whose actions still
execute, so VC6 vs MSVC2022 elision differences stay out of the stream.

Data flow: the arg CString is a BY-VALUE 4-byte param (VC6 passes the object
bytes in place: the pushed dword IS m_pchData) — mode 'val' so [esp+4] = keyb;
the strip buffer is a case-owned locked blob because the exe's inline
default ctor writes image static 0x8c1758 into sTemp.m_pchData, and a
stubbed += writing there would leak image-region writes into the write
sequence -- spec['at'] pins += to the strip blob instead.  SpanExcluding
is scripted to return the authored already-SpanExcluded blob (the strip
result is authored per set); MakeUpper no-ops (the span blob is authored
pre-uppercased); Hash and GetName run REAL on both sides (real PRIME
tables / real ctor(PBD) callees are stubbed identically).  Bucket
placement is computed by a Python port of our Hash (PRIME table
src/CVariableHash.cpp:9, 32-bit wrapping), but every set stays
deterministic regardless of port drift: decoys never equal the span
blob, so hits happen only at the planted blob position and walks only
stop at planted empties.
"""
import struct
from pathlib import Path

PRIME = [0x02, 0x03, 0x05, 0x07, 0x0B, 0x0D, 0x11, 0x13, 0x17, 0x1D,
         0x1F, 0x25, 0x29, 0x2B, 0x2F, 0x35, 0x3B, 0x3D, 0x43, 0x47,
         0x49, 0x4F, 0x53, 0x59, 0x5B, 0x5D, 0x61, 0x65, 0x67, 0x6B,
         0x71, 0x7F, 0x83, 0x89]

N_ENTRIES = 8
ENTRY_STRIDE = 0x54        # sizeof CVariable (static_asserts pinned)
NAME_CAP = 32              # CVariable::m_name width at entry+0


def vhash(s, n=N_ENTRIES):
    """Port of CVariableHashBase::Hash (src/CVariableHash.cpp:104)."""
    v1 = 0
    v3 = 1
    for i in range(min(len(s), 32)):
        v4 = (PRIME[i] * (ord(s[i]) & 0x2F)) & 0xFFFFFFFF
        v1 = (v1 + v4) & 0xFFFFFFFF
        v3 = (v3 * (v4 & (n - 1))) & 0xFFFFFFFF
    return (n - 1) & ((v1 + v3) & 0xFFFFFFFF)


EXE = {
    # exe CString helpers (frozen, listing-verified this session)
    'construct': 0x7FC98F,   # Construct/share copy-ctor (ret 4)
    'csop': 0x7FCD07,        # operator=(const CString&) (ret 4)
    'cspbd': 0x7FCC88,       # CString(LPCTSTR) (ret 4)
    'csdt': 0x7FCC1A,        # ~CString (ret 0)
    'cspc': 0x7FCFD1,        # operator+=(char) (ret 4)
    'csse': 0x7FAB15,        # SpanExcluding (sret+LPCTSTR, ret 8)
    'csmu': 0x7FD0F0,        # MakeUpper (ret 0)
    'scmp': 0x7E7A54,        # in-image CRT strcmp (cdecl, pop 0)
}

OURS = {
    'construct': ('map', '??0CString@@QAE@ABV0@@Z'),
    'csop': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
    'csdef': ('map', '??0CString@@QAE@XZ'),
    'cspbd': ('map', '??0CString@@QAE@PBD@Z'),
    'csdt': ('map', '??1CString@@QAE@XZ'),
    'cspc': ('map', '??YCString@@QAEAAV0@D@Z'),
    'csse': ('map', '?SpanExcluding@CString@@QBE?AV1@PBD@Z'),
    'csmu': ('map', '?MakeUpper@CString@@QAEXXZ'),
    'cmp': ('map', '?CStringCompare@@YAHPBD0@Z'),
}

CASE = {
    'name': 'CVariableHash::FindKey',
    'short': 'CVariableHash::FindKey',
    'exe': 0x54FE90,
    # decorated one-arg form disambiguates from the two-arg overload
    'ours': ('map', '?FindKey@CVariableHash@@UAEPAVCVariable@@VCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 12,          # vptr + m_nTableEntries + m_hashEntries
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

    this = blk_alloc(CASE['this_size'])
    entries = blk_alloc(N_ENTRIES * ENTRY_STRIDE)
    sd = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sname', sd, 4, 'val')])

    # Per-image layout seams: exe frozen (listing: this+4 table entries,
    # this+8 entry array -- matches the header exactly, no seam); ours
    # live from the build PDB (CVariableHashBase owns m_nTableEntries).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = {}
        for cls in ('CVariableHash', 'CVariableHashBase'):
            try:
                offs.update(layout.our_offsets(pdb, cls))
            except KeyError:
                pass
        cnt_off = offs['m_nTableEntries'][0]
        ent_off = offs['m_hashEntries'][0]
    else:
        cnt_off, ent_off = 4, 8

    def blob(text):
        b = text.encode('latin-1')
        hdr = struct.pack('<iii', -1, len(b), len(b))
        base = m.preseed_heap(len(hdr) + len(b) + 1, hdr + b + b'\0', 0x00)
        return base + len(hdr)          # m_pchData (nRefs=-1 locked)

    # key blob: the arg CString's m_pchData (authored = raw key text)
    keyb = blob(inp['key'])
    # span blob: authored result of sCopy.SpanExcluding(" ") + MakeUpper
    spanb = blob(inp['span'])

    # strip buffer: sTemp's own data (exe's inline default ctor writes
    # image static 0x8c1758 into sTemp.m_pchData, so += is pinned here
    # via spec['at'] to keep image writes out of the write sequence)
    strip = m.preseed_heap(12 + 64, struct.pack('<iii', -1, 0, 64) +
                           bytes(64), 0x00)
    strip_ptr = strip + 12

    # hash table entries: m_name[32] at entry+0, NUL-terminated
    for i, nm in enumerate(inp['names']):
        if not nm:
            continue                     # leave zeros == empty slot
        b = nm.encode('latin-1')[:NAME_CAP - 1]
        m.uc.mem_write(entries + i * ENTRY_STRIDE, b + b'\0')

    m.uc.mem_write(this + cnt_off, struct.pack('<I', N_ENTRIES))
    m.uc.mem_write(this + ent_off, struct.pack('<I', entries))
    m.set_arg('sname', 0, struct.pack('<I', keyb))

    hide = {'inline_ok': True}

    def stub(name, key, conv, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': conv, 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    def watch(name, key, nargs, pop, **kw):
        stub(name, key, 'thiscall', nargs, pop, **kw)

    def sub(name, key, nargs, pop, **kw):
        stub(name, key, 'thiscall', nargs, pop, inline_ok=True, **kw)

    # --- watched, semantic stream -------------------------------------
    # strip loop: sTemp += sCopy[index]; the appended char is the raw
    # stack arg on both sides (lowercase keys show up in these records)
    # ours' loop pushes the char via `push ecx` with a stale pointer in the
    # upper bytes (0x816840) where the exe pushes a zero-extended EDX
    # (0x54feeb): same 1-byte arg under the ABI, so compare it at the byte.
    watch('CString::operator+=(char)', 'cspc', 1, 4,
          action='append_char', at=strip_ptr, ret='ecx', arg_masks=[None, 0xFF])
    # sCopy = sCopy.SpanExcluding(" "); sret is stack_args[0]; the " "
    # literal arg is cstr-compared both sides (exe 0x8ABB68 / ours)
    watch('CString::SpanExcluding', 'csse', 2, 8,
          ret='arg0', arg_cstr=[None, None, True],
          rets_writes=[[(0, [spanb])]])
    # sCopy.MakeUpper() -- void; the span blob is authored pre-uppercased
    watch('CString::MakeUpper', 'csmu', 0, 0, default={'ret': 0})
    # GetName's CString(LPCTSTR) -- exe pushes the CVariable this VALUE
    # as LPCTSTR, ours passes &m_name == same entry address
    watch('CString::CString(LPCTSTR)', 'cspbd', 1, 4,
          action='assign_ecx', deref=False, ret='ecx')
    # probe compares: exe strcmp(temp.m_pchData, sCopy data) vs ours
    # CStringCompare -- same canonical -1/0/1 retval, same name
    if side == 'orig':
        stub('strcmp', 'scmp', 'cdecl', 2, 0,
             action='strcmp', arg_cstr=[True, True])
    else:
        stub('strcmp', 'cmp', 'cdecl', 2, 0,
             action='strcmp', arg_cstr=[True, True])

    # --- invisible CString plumbing ------------------------------------
    # exe and ours both call the share copy-ctor for sCopy(sVarName) and
    # the Hash marshal temp; exe's default ctor for sTemp is INLINE code
    # (no call), so the default-ctor stub is ours-only
    sub('CString::CString(const CString&)', 'construct', 1, 4,
        action='assign_ecx', ret='ecx')
    sub('CString::operator=', 'csop', 1, 4, action='assign_ecx', ret='ecx')
    sub('CString::~CString', 'csdt', 0, 0, default={'ret': 0})
    if side == 'ours':
        sub('CString::CString()', 'csdef', 0, 0, default={'ret': 0})

    return m


def _set(key, span, placements, decoys=()):
    names = [None] * N_ENTRIES
    for i, nm in placements.items():
        names[i % N_ENTRIES] = nm
    for i, nm in zip(range(N_ENTRIES), decoys):
        if names[i] is None:
            names[i] = nm
    return {'key': key, 'span': span, 'names': names}


_H_IMOEN = vhash('IMOEN')
_H_GORION = vhash('GORION')
_H_ELDOTH = vhash('ELDOTH')

SETS = {
    # key with padding spaces; blob sits at its hash bucket -> hit on the
    # first probe, var = &entries[h]
    'direct-hit': _set('  Imoen  ', 'IMOEN',
                       {_H_IMOEN: 'IMOEN',
                        (_H_IMOEN + 1) % 8: 'ZYTRA',
                        (_H_IMOEN + 2) % 8: 'XYCOD'}),
    # two decoys ahead of the blob: probe misses twice, then hits
    'advance-hit': _set('  Gorion  ', 'GORION',
                        {_H_GORION: 'ZZZTOP',
                         (_H_GORION + 1) % 8: 'YYYMAN',
                         (_H_GORION + 2) % 8: 'GORION'}),
    # decoy then empty slot: walk misses once (both probe compares run),
    # stops on == "" and returns NULL
    'empty-stop': _set('  Imoen  ', 'IMOEN',
                       {_H_IMOEN: 'QQQQQQ',
                        (_H_IMOEN + 1) % 8: ''}),
    # every slot a distinct non-matching name: full wrap walk, curr==end
    # closes it, NULL
    'full-miss': _set('  Gorion  ', 'GORION',
                      {},
                      decoys=['WOLSKA', 'XANDAR', 'QELMOT', 'BRUTHA',
                              'VROCKY', 'JANDAR', 'KRIPTOS', 'MYRMID']),
    # lowercase key: strip appends g,O,R,I,O,N (visible in the += raw
    # args), MakeUpper lands the blob; hit at the bucket
    'lowercase-key': _set('  gORION  ', 'GORION',
                          {_H_GORION: 'GORION',
                           (_H_GORION + 1) % 8: 'ABCDEF'}),
    # no padding at all: nothing stripped, one advance to a lower slot
    'no-space-key': _set('eldoth', 'ELDOTH',
                         {_H_ELDOTH: 'AAAAAA',
                          (_H_ELDOTH + 1) % 8: 'ELDOTH'}),
}
