"""Differential case for CNamedCreatureVariableHash::RemoveKey(CString,
BOOL, LONG) (exe 0x5511C0) -- the removal twin of the FindKey pair
(c550f70.py / c551090.py).

Body shape (exe listing, /tmp/task121/5511C0.txt):
  CString sTemp;                    # inline default ctor: image static
                                    # 0x8c1758 into sTemp (no call)
  for each char of sVarName:
      if appends >= 32: break       # 0x551209-0x55120c, appends only
      if sVarName[index] != ' ':
          sTemp += toupper(sVarName[index])   # 0x7e8bf2 / += 0x7fcfd1
  if sTemp != "":                   # strcmp 0x7e7a54 vs 0x8c5cf8 ""
      hash = Hash(sTemp copy);      # marshal copy-ctor 0x7fc98f then
                                    # 0x54fad0, both real
      walk buckets[hash] chain (prev = head, 0x551276 mov edi,esi):
          nValue -> ebp             # 0x55127e mov ebp,[esp+0x38] loaded
                                    # ONCE before the walk; the slot is
                                    # immediately reused as the GetName
                                    # out temp (0x551282) -- invisible
          if stricmp(sTemp, entry->GetName()) == 0    # 0x551296 -> 0x7e8182
             && (!a2 || entry->m_intValue == ebp):   # 0x5512a2-0x5512b2:
                                    # a2==0 jumps straight to the hit,
                                    # else cmp ebp,[esi+0x28] gates it
              if prev == entry:     # 0x5512d2 head hit
                  operator delete(entry)     # 0x7fc984, NO entry dtor
                  buckets[hash] = NULL;      # 0x5512ea, NO relink -- the
                                             # rest of the chain is
                                             # dropped exe-faithfully
              else:
                  prev->m_pNext = entry->m_pNext;   # 0x5512f3-0x5512f7
                  operator delete(entry); add esp,4
              return TRUE;          # 0x551302, ret 0xC
          prev = entry; entry = entry->m_pNext;    # 0x5512c7-0x5512ce
  return FALSE;                     # 0x55130a

Ours (src/CVariableHash.cpp) previously (a) lacked the 32-append cap
(exe 0x551209-0x55120c `cmp edi,0x20; jge 0x551238` exits the WHOLE
loop to the empty-check; the counter counts appends only, inc
0x55122f, so spaces never reset it) and (b) compared case-sensitively
through ?CStringCompare@@YAHPBD0@Z (std::strcmp) where the exe calls
CompareStrings 0x7E8182 whose fast path 0x7EF450-0x7EF496 folds A-Z to
+0x20 on BOTH operands -- ours now caps at 32 appends and compares
with _stricmp (same fix as the FindKey overloads, a15aa9588 /
e592724a5).  The removal path already matched and is pinned here: the
hit gate short-circuits name -> a2 -> value in that order on both
sides, the head hit NULLs the bucket without relinking (leak-by-design
of the chain tail, 0x5512ea), the mid hit relinks prev->m_pNext, and
the exe calls operator delete DIRECTLY with NO entry dtor (the
CVariable CStrings leak -- exe-faithful); ours' `delete pEntry` emits
the identical single ??3 record because the entry dtor is inline and
its CString dtors are inline_ok-filtered per side.

Data flow: as c551090.py plus one plain-int stack arg -- the arg
CString is a BY-VALUE 4-byte param (mode 'val': the pushed dword IS
m_pchData), a2 and nValue are plain dwords pushed by value (mode
'val': the cell content IS the int).  The strip buffer is a case-owned
locked blob the += stub repoints through ECX; Hash and GetName run
REAL.  Entries are sizeof(CVariable)+4 bytes (name +0, m_intValue
+0x28 -- CVariable static_assert pinned, src/CVariableHash.h:19-26 --
m_pNext +0x54, ours' offset read live from the build PDB); each node's
m_intValue, the pushed nValue and the pushed a2 are seeded per set.
All compares stubbed under 'compare' as in c551090.py; the value
compare is plain machine code on both sides (no stub) -- it is
observed through the walk/return stream and through whether an
operator delete record appears.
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
    'odelete': 0x7FC984,     # operator delete(void*) (cdecl, pop 0 --
                             # the head arm's next read is [esp+0x1c]
                             # still shifted, the mid arm add esp,4s)
}

OURS = {
    'construct': ('map', '??0CString@@QAE@ABV0@@Z'),
    'cspbd': ('map', '??0CString@@QAE@PBD@Z'),
    'csdt': ('map', '??1CString@@QAE@XZ'),
    'cspc': ('map', '??YCString@@QAEAAV0@D@Z'),
    'cmp': ('map', '?CStringCompare@@YAHPBD0@Z'),
    'wcmp': ('import', '_stricmp'),
    'mtoup': ('import', 'toupper'),
    'odelete': ('map', '??3@YAXPAX@Z'),
    # MSVC may emit the sized form for `delete pEntry`; same stub name
    # so either variant pairs with the exe's single record
    'odelete_s': ('map', '??3@YAXPAXI@Z'),
}

CASE = {
    'name': 'CNamedCreatureVariableHash::RemoveKey(CString, BOOL, LONG)',
    'short': 'CNamedCreatureVariableHash::RemoveKey(CString, BOOL, LONG)',
    'exe': 0x5511C0,
    # decorated three-arg form (BOOL and LONG both project to int -> HH;
    # U = virtual, E = BOOL return)
    'ours': ('map',
             '?RemoveKey@CNamedCreatureVariableHash@@UAEHVCString@@HH@Z'),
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
    ad = blk_alloc(4)
    nd = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sname', sd, 4, 'val'), ('a2', ad, 4, 'val'),
                 ('nvalue', nd, 4, 'val')])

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
    m.set_arg('a2', 0, struct.pack('<i', inp['a2']))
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
    # operator delete: the exe calls it DIRECTLY on both removal arms
    # with NO entry dtor (0x5512d7 head / 0x5512f7+ mid -- the CVariable
    # CStrings leak, exe-faithful); ours' `delete pEntry` emits the
    # identical single ??3 record (entry dtor inline, its CString dtors
    # inline_ok-filtered per side).  Raw pointer arg normalizes to a
    # blk-offset token identical on both sides.  Record-only, cdecl
    # (head arm keeps esp shifted past the call, mid arm add esp,4s).
    stub('operator delete', 'odelete', 'cdecl', 1, 0)
    if side == 'ours':
        stub('operator delete', 'odelete_s', 'cdecl', 1, 0)

    # --- invisible CString plumbing ------------------------------------
    # exe and ours both call the share copy-ctor for the Hash marshal
    # temp; exe's default ctor for sTemp is INLINE code (no call) and
    # ours' runs REAL (map symbol, no stub) -- neither records a call
    sub('CString::CString(const CString&)', 'construct', 1, 4,
        action='assign_ecx', ret='ecx')
    sub('CString::~CString', 'csdt', 0, 0, default={'ret': 0})

    return m


def _set(key, a2, iv, nodes):
    return {'key': key, 'a2': a2, 'iv': iv, 'nodes': nodes}


_H_IMOEN = vhash('IMOEN')
_H_GORION = vhash('GORION')
_H_32A = vhash('A' * 32)

SETS = {
    # node m_intValue 99 != nValue 5 yet a2==0: the exe jumps straight to
    # the hit at 0x5512a4 without ever reading [esi+0x28] -- pins the
    # a2 gate (hit + one operator delete + TRUE, not a walk to FALSE)
    'head-hit-a2-0': _set('  Imoen  ', 0, 5, [('IMOEN', 99)]),
    # a2=1 and the value matches: plain head hit
    'head-hit-value-match': _set('  Imoen  ', 1, 5, [('IMOEN', 5)]),
    # a2=1 but m_intValue differs: cmp ebp,[esi+0x28] fails on BOTH
    # sides, the chain advances to NULL and NO operator delete appears
    'head-hit-value-miss': _set('  Imoen  ', 1, 5, [('IMOEN', 6)]),
    # decoy ahead of the target: prev != entry -> the RELINK arm
    # (0x5512f3-0x5512f7 prev->m_pNext = entry->m_pNext) then delete
    'mid-hit': _set('  Gorion  ', 0, 5, [('ZZZTOP', 5), ('GORION', 7)]),
    # bucket empty: walk never starts, FALSE right after the empty-check
    'null-bucket': _set('  Imoen  ', 1, 5, []),
    # four decoys chained: four walk compares, chain ends, FALSE
    'full-miss': _set('  Gorion  ', 1, 5,
                      [('WOLSKA', 5), ('XANDAR', 5), ('QELMOT', 5),
                       ('BRUTHA', 5)]),
    # lowercase key char: toupper is visible in the += raw args; hit
    'lowercase-key': _set('  gORION  ', 0, 7, [('GORION', 7)]),
    # lowercase NODE name: the exe folds A-Z on both operands
    # (0x7EF450-0x7EF496) so CompareStrings hits; pre-fix ours' strcmp
    # missed it -- post-fix _stricmp hits too
    'lower-node': _set('  Gorion  ', 0, 5, [('gorion', 5)]),
    # 40 a's: the exe's 32-append cap (0x551209-0x55120c) stops the
    # strip at 32 appends on BOTH sides (pre-fix ours appended all 40
    # and hashed past the node)
    'long-key': _set('a' * 40, 0, 9, [('A' * 32, 9)]),
    # all-space key: zero appends, empty-check ("" vs "") FALSEs before
    # Hash -- exercises the per-side empty statics (no repoint fired)
    'empty-key': _set('   ', 0, 5, []),
}

assert _H_IMOEN is not None and _H_GORION is not None and _H_32A is not None
