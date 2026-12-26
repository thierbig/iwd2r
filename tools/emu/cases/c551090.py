"""Differential case for CNamedCreatureVariableHash::FindKey(CString, LONG)
(exe 0x551090), the two-arg overload of 0x550F70 (case c550f70.py).

Body shape (exe listing, /tmp/task121/551090.txt):
  CString sTemp;                    # inline default ctor: image static
                                    # 0x8c1758 into sTemp (no call)
  for each char of sVarName:
      if appends >= 32: break       # 0x5510d1-d4, appends only
      if sVarName[index] != ' ':
          sTemp += toupper(sVarName[index])   # 0x7e8bf2 / += 0x7fcfd1
  if sTemp != "":                   # strcmp 0x7e7a54 vs 0x8c5cf8 ""
      nValue -> edi                 # 0x551138 mov edi,[esp+0x2c] (slot is
                                    # reused as the GetName out temp right
                                    # after, 0x55113c -- invisible here)
      hash = Hash(sTemp);           # 0x54fad0 real
      walk buckets[hash] chain:
          if stricmp(sTemp, entry->GetName()) == 0      # 0x7e8182
             && entry->m_intValue == edi:               # 0x55116d
              return &entry->m_variable;
          entry = entry->m_pNext;                       # 0x551172
  return NULL;                      # mov eax,ebp; ret 8

Ours (src/CVariableHash.cpp) previously (a) lacked the 32-append cap
(exe 0x5510d1-d4 `cmp edi,0x20; jge 0x551100` exits the WHOLE loop to
the empty-check; the counter counts appends only, so spaces never reset
it) and (b) compared case-sensitively through
?CStringCompare@@YAHPBD0@Z (std::strcmp) where the exe calls
CompareStrings 0x7E8182 whose fast path 0x7EF450-0x7EF496 folds A-Z to
+0x20 on BOTH operands -- ours now caps at 32 appends and compares with
_stricmp (same fix as the one-arg overload, a15aa9588).  The exe gates
the hit on the name FIRST, then on m_intValue at entry+0x28 (cmp
[esi+0x28],edi at 0x55116d); ours' `_stricmp(...) == 0 && m_intValue ==
nValue` short-circuits in the same order, so the valuemiss set (name
matches, value differs) walks on to NULL on both sides.

Data flow: as c550f70.py -- the arg CString is a BY-VALUE 4-byte param
(mode 'val': the pushed dword IS m_pchData); the strip buffer is a
case-owned locked blob the += stub repoints through ECX; Hash
(0x54fad0 / ours map symbol) and GetName (0x4eda30 / ours) run REAL.
The second stack slot is a plain LONG pushed by value.  Entries are
sizeof(CVariable)+4 bytes (name +0, m_intValue +0x28 -- CVariable
static_assert pinned, src/CVariableHash.h:19-26 -- m_pNext +0x54, ours'
offset read live from the build PDB); each node's m_intValue and the
pushed nValue are seeded per set.  All compares stubbed under 'compare'
as in c550f70.py; the value compare is plain machine code on both
sides (no stub) -- it is observed through the walk/return stream.
"""
import struct
from pathlib import Path

PRIME = [0x02, 0x03, 0x05, 0x07, 0x0B, 0x0D, 0x11, 0x13, 0x17, 0x1D,
         0x1F, 0x25, 0x29, 0x2B, 0x2F, 0x35, 0x3B, 0x3D, 0x43, 0x47,
         0x49, 0x4F, 0x53, 0x59, 0x5B, 0x5D, 0x61, 0x65, 0x67, 0x6B,
         0x71, 0x7F, 0x83, 0x89]

N_ENTRIES = 8
# CNamedCreatureVariableHashEntry: CVariable (0x54, static_assert pinned)
# followed by m_pNext at +0x54 -- ours' offset comes from the build PDB.
EXE_NEXT_OFF = 0x54
NAME_CAP = 32              # CVariable::m_name width at entry+0
IV_OFF = 0x28              # CVariable::m_intValue (static_assert pinned)


def vhash(s, n=N_ENTRIES):
    """Port of CVariableHashBase::Hash (src/CVariableHash.cpp:104)."""
    v1 = 0
    v3 = 1
    for i in range(min(len(s), 32)):
        v4 = (PRIME[i] * (ord(s[i]) & 0x2F)) & 0xFFFFFFFF
        v1 = (v1 + v4) & 0xFFFFFFFF
        v3 = (v3 * (v4 & (n - 1))) & 0xFFFFFFFF
    return (n - 1) & ((v1 + v3) & 0xFFFFFFFF)


def stemp_of(key):
    """Port of the strip loop: drop spaces, upper, cap 32 appends."""
    out = []
    for ch in key:
        if len(out) >= 32:
            break
        if ch != ' ':
            out.append(ch.upper())
    return ''.join(out)


EXE = {
    # exe CString helpers (frozen, listing-verified this session)
    'construct': 0x7FC98F,   # Construct/share copy-ctor (ret 4)
    'cspbd': 0x7FCC88,       # CString(LPCTSTR) (ret 4)
    'csdt': 0x7FCC1A,        # ~CString (ret 0)
    'cspc': 0x7FCFD1,        # operator+=(char) (ret 4)
    'scmp': 0x7E7A54,        # in-image CRT strcmp (cdecl, pop 0)
    'wcmp': 0x7E8182,        # CompareStrings (cdecl, pop 0)
    'mtoup': 0x7E8BF2,       # CRT toupper (cdecl, pop 0)
}

OURS = {
    'construct': ('map', '??0CString@@QAE@ABV0@@Z'),
    'cspbd': ('map', '??0CString@@QAE@PBD@Z'),
    'csdt': ('map', '??1CString@@QAE@XZ'),
    'cspc': ('map', '??YCString@@QAEAAV0@D@Z'),
    'cmp': ('map', '?CStringCompare@@YAHPBD0@Z'),
    'wcmp': ('import', '_stricmp'),
    'mtoup': ('import', 'toupper'),
}

CASE = {
    'name': 'CNamedCreatureVariableHash::FindKey(CString, LONG)',
    'short': 'CNamedCreatureVariableHash::FindKey(CString, LONG)',
    'exe': 0x551090,
    # decorated two-arg form (project LONG typedefs to int -> H)
    'ours': ('map',
             '?FindKey@CNamedCreatureVariableHash@@UAEPAVCVariable@@'
             'VCString@@H@Z'),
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

    stemp = stemp_of(inp['key'])
    h0 = vhash(stemp)
    nodes = inp['nodes']

    this = blk_alloc(CASE['this_size'])
    buckets = blk_alloc(N_ENTRIES * 4)
    sd = blk_alloc(4)
    nd = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sname', sd, 4, 'val'), ('nvalue', nd, 4, 'val')])

    # Per-image layout seams: exe frozen (listing: this+4 table entries,
    # this+8 bucket-pointer array -- matches the header exactly); ours
    # live from the build PDB (CVariableHashBase owns m_nTableEntries /
    # m_hashEntries, the entry class owns m_pNext).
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
        try:
            nxt_off = layout.our_offsets(
                pdb, 'CNamedCreatureVariableHashEntry')['m_pNext'][0]
        except KeyError:
            nxt_off = EXE_NEXT_OFF
    else:
        cnt_off, ent_off, nxt_off = 4, 8, EXE_NEXT_OFF

    def blob(text):
        b = text.encode('latin-1')
        hdr = struct.pack('<iii', -1, len(b), len(b))
        base = m.preseed_heap(len(hdr) + len(b) + 1, hdr + b + b'\0', 0x00)
        return base + len(hdr)

    # case-owned strip buffer: 12-byte CString header + 64 data bytes
    strip = m.preseed_heap(12 + 64, struct.pack('<iii', -1, 0, 64) + bytes(64),
                           0x00)
    strip_ptr = strip + 12

    keyb = blob(inp['key'])
    m.uc.mem_write(this + cnt_off, struct.pack('<I', N_ENTRIES))
    m.uc.mem_write(this + ent_off, struct.pack('<I', buckets))
    m.uc.mem_write(buckets, bytes(N_ENTRIES * 4))
    node_sz = nxt_off + 4
    prev = 0
    for nm, iv in nodes:
        node = blk_alloc(node_sz)
        m.uc.mem_write(node, bytes(node_sz))
        b = nm.encode('latin-1')
        # the NUL of a full-width 32-char name lands on m_type[0]; the
        # type byte is never read on this path, identical both sides
        m.uc.mem_write(node, b[:NAME_CAP] + b'\0')
        m.uc.mem_write(node + IV_OFF, struct.pack('<i', iv))
        if prev:
            m.uc.mem_write(prev + nxt_off, struct.pack('<I', node))
        else:
            m.uc.mem_write(buckets + h0 * 4, struct.pack('<I', node))
        prev = node
    m.set_arg('sname', 0, struct.pack('<I', keyb))
    m.set_arg('nvalue', 0, struct.pack('<i', inp['iv']))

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
    # strip loop: sTemp += toupper(sVarName[index]); repoint lands the
    # object's m_pchData on the strip blob before the append target deref
    watch('CString::operator+=(char)', 'cspc', 1, 4,
          action='append_char', repoint=strip_ptr, ret='ecx',
          arg_masks=[None, 0xFF])
    # toupper is a plain cdecl CRT call both sides (exe direct to the
    # in-image CRT 0x7e8bf2, ours through the ucrt IAT -- kind 'iat'
    # writes the stub magic into the slot so ours' `mov edi,[slot];
    # call edi` reaches the hook)
    # no inline_ok on ours: inline_ok=True records are dropped from the
    # compared call stream PER SIDE, so marking only ours' toupper would
    # shift the stream by every toupper (orig's stays) -- ours' call must
    # record and pair 1:1 with the exe's
    if side == 'orig':
        stub('toupper', 'mtoup', 'cdecl', 1, 0, action='toupper')
    else:
        m.add_stub({'name': 'toupper', 'kind': 'iat', 'addr': a['mtoup'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'action': 'toupper'})
    # GetName's CString(LPCTSTR) -- exe pushes the CVariable this VALUE
    # as LPCTSTR, ours passes &m_name == same entry address
    watch('CString::CString(LPCTSTR)', 'cspbd', 1, 4,
          action='assign_ecx', deref=False, ret='ecx')
    # all compares under one name: exe empty-check strcmp 0x7e7a54 +
    # walk CompareStrings 0x7e8182 (A-Z fold both operands); ours
    # empty-check CStringCompare + walk _stricmp IAT.  Same canonical
    # -1/0/1 retvals, arg0 = sTemp, arg1 = compared name, both sides.
    if side == 'orig':
        stub('compare', 'scmp', 'cdecl', 2, 0,
             action='strcmp', arg_cstr=[True, True])
        stub('compare', 'wcmp', 'cdecl', 2, 0,
             action='stricmp', arg_cstr=[True, True])
    else:
        stub('compare', 'cmp', 'cdecl', 2, 0,
             action='strcmp', arg_cstr=[True, True])
        stub('compare', 'wcmp', 'cdecl', 2, 0,
             action='stricmp', arg_cstr=[True, True], kind='iat')

    # --- invisible CString plumbing ------------------------------------
    # exe and ours both call the share copy-ctor for the Hash marshal
    # temp; exe's default ctor for sTemp is INLINE code (no call) and
    # ours' runs REAL (map symbol, no stub) -- neither records a call
    sub('CString::CString(const CString&)', 'construct', 1, 4,
        action='assign_ecx', ret='ecx')
    sub('CString::~CString', 'csdt', 0, 0, default={'ret': 0})

    return m


def _set(key, iv, nodes):
    return {'key': key, 'iv': iv, 'nodes': nodes}

_H_IMOEN = vhash('IMOEN')
_H_GORION = vhash('GORION')
_H_ELDOTH = vhash('ELDOTH')

SETS = {
    # padded key; node name + m_intValue both match -> hit on the first
    # compare (5 strip appends: I,M,O,E,N)
    'direct-hit': _set('  Imoen  ', 5, [('IMOEN', 5)]),
    # name matches but m_intValue differs: 0x55116d's cmp [esi+0x28],edi
    # fails on BOTH sides, the chain advances and FindKey returns NULL
    'valuemiss': _set('  Imoen  ', 5, [('IMOEN', 12)]),
    # decoy ahead of the target in the chain: one name miss (value never
    # read on the decoy), then hit on the second node
    'advance-hit': _set('  Gorion  ', 5, [('ZZZTOP', 5), ('GORION', 5)]),
    # bucket empty: walk never starts, NULL right after the empty-check
    'null-bucket': _set('  Imoen  ', 5, []),
    # four decoys chained: four walk compares, chain ends, NULL
    'full-miss': _set('  Gorion  ', 5,
                      [('WOLSKA', 5), ('XANDAR', 5), ('QELMOT', 5),
                       ('BRUTHA', 5)]),
    # lowercase key char: toupper is visible in the += raw args; hit
    'lowercase-key': _set('  gORION  ', 7, [('GORION', 7)]),
    # no padding at all: nothing stripped, one advance to the target
    'no-space-key': _set('eldoth', 5, [('AAAAAA', 5), ('ELDOTH', 5)]),
    # 40 a's: the exe's 32-append cap (0x5510d1-d4) stops the strip at
    # 32 appends on BOTH sides (pre-fix ours appended all 40 and hashed
    # past the node)
    'long-key': _set('a' * 40, 9, [('A' * 32, 9)]),
    # lowercase NODE name: the exe folds A-Z on both operands
    # (0x7EF450-0x7EF496) so CompareStrings hits; pre-fix ours' strcmp
    # missed it -- post-fix _stricmp hits too
    'lower-node': _set('  Gorion  ', 5, [('gorion', 5)]),
    # all-space key: zero appends, empty-check ("" vs "") NULLs before
    # Hash -- exercises the per-side empty statics (no repoint fired)
    'empty-key': _set('   ', 5, []),
}

assert _H_IMOEN is not None and _H_GORION is not None and _H_ELDOTH is not None
