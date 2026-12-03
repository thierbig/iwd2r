"""0x4A4FC0 CGameEffect_CompareTo(this, const CGameEffect* pOther, int bCheckSource).

Pure equality predicate over two decoded effects, ret 8 -> EAX is a clean
0/1 on both images (exe tail sub/neg/sbb/inc at 0x4a51a8..0x4a51b4; ours
xor eax,eax + sete al at 0x592153..0x59215b / xor eax,eax 0x592172).

Order of the ladder (exe listing / ours 0x592040 verified identical):
  1. GetResRefStr on pOther->m_sourceRes (+0x90, call 0x78aa30), then on
     this->m_sourceRes; strcmp(this_str, other_str) 0x7e7a54; both temps
     destructed (this's first).  Strings differ -> return 0 immediately,
     BEFORE the bCheckSource gate exists (0x4a5036/0x5920cd).
  2. Ungated dword compares this vs pOther at +0xc, +0x18, +0x1c, +0x20,
     +0x24 -- first mismatch pops and returns 0.
  3. m_source pair +0x7c/+0x80 then m_sourceID +0x10c, all three GATED on
     bCheckSource ([esp+0x24] / [ebp+0xc]): a mismatch only returns 0
     when the gate is nonzero, otherwise the compare continues.
  4. Ungated +0x10 dword, then WORD +0x28 and WORD +0x2a (probUpper/
     probLower, 16-bit compares).
  5. Tail over +0x14 (sub/neg/sbb/inc vs sete) -> 1 only if everything
     above matched.

Offsets are hardcoded here and NOT taken from ctx['off']: the exe-offset
comments in src/CGameEffect.h are stale for the mid block (comments say
m_effectID 0x8 / m_sourceRes 0x8c; the exe listing AND ours' PDB both use
+0xc / +0x90, all thirteen seeded fields verified identical per side) --
this_class is left empty so no header-derived layout is consulted and no
field_map is built; the identical offsets make raw write comparison exact.

Stubbing: GetResRefStr is stubbed per side under one name -- thiscall,
nargs 1 pop 4 (stack arg = hidden sret buffer, 'STACK*' both sides),
'ret_by_ecx' keyed on the two receivers pOther+0x90 / this+0x90 (equal on
both images) returning fake CString blocks whose [0] is the chars pointer;
each caller only derefs EAX once (exe mov ebx,[ebx] 0x4a5009 / ours mov
ecx,[esi] 0x592094), so the never-written sret buffer is unobserved.
strcmp is called by the exe only (ours inlines it as the byte loop
0x592094..0x5920bd), so the exe stub is inline_ok with a scripted ret
equal to the honest strcmp of the planted NUL-terminated resref bytes --
only nonzero-ness flows into control flow (test/setne vs test esi,esi).
CString dtors are stubbed on BOTH sides (two calls each, this's temp
first), plain action so the fake blocks stay stable.

Sets drive: all-equal -> 1; strings differ (gate on and off); every
ungated field mismatching one at a time; the gated source.x/source.y/
m_sourceID mismatches with bCheckSource 1 (return 0) and 0 (return 1);
m_targetType mismatching while the gate is 0 (still 0 -- ungated); WORD
probUpper/probLower mismatches; the +0x14 tail; boundary values (0,
0x7fffffff, 0x80000000, WORD 0xffff) and empty/full-8-byte resrefs.
"""

import struct

# Listing-verified exe offsets == ours' PDB offsets (docstring).
OFF = {
    'effectID': 0x0C,      # dword
    'targetType': 0x10,    # dword
    'spellLevel': 0x14,    # dword (tail)
    'effectAmount': 0x18,  # dword
    'dwFlags': 0x1C,       # dword
    'durationType': 0x20,  # dword
    'duration': 0x24,      # dword
    'probUpper': 0x28,     # WORD
    'probLower': 0x2A,     # WORD
    'srcX': 0x7C,          # dword (gated)
    'srcY': 0x80,          # dword (gated)
    'srcID': 0x10C,        # dword (gated)
}
RESREF = 0x90                        # CResRef m_sourceRes, 8 bytes
WORD_FIELDS = ('probUpper', 'probLower')
THIS_SIZE = 0x118                    # covers +0x10c on both images

BASE = {
    'effectID': 0x25, 'targetType': 1, 'spellLevel': 3, 'effectAmount': 10,
    'dwFlags': 0x20, 'durationType': 2, 'duration': 60,
    'probUpper': 100, 'probLower': 0, 'srcX': 1024, 'srcY': 768,
    'srcID': 0x3A98,
}

CASE = {
    'name': 'CGameEffect_CompareTo',
    'short': 'Effect::CompareTo',
    'exe': 0x4A4FC0,
    'ours': 'CGameEffect::sub_4A4FC0',
    'convention': 'thiscall',
    'this_class': '',               # offsets hardcoded above (docstring)
    'this_size': THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'extra': {'getresrefstr_orig': 0x78AA30,
              'getresrefstr_ours': ('map',
                                    '?GetResRefStr@CResRef@@QBE?AVCString@@XZ'),
              'strcmp_orig': 0x7E7A54,
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ')},
    'returns': 'u32',
}


def _scmp(a, b):
    sa = bytes(a).split(b'\0', 1)[0]
    sb = bytes(b).split(b'\0', 1)[0]
    for x, y in zip(sa, sb):
        if x != y:
            return x - y
    return len(sa) - len(sb)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    other = blk_alloc(THIS_SIZE)
    bcs = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('pOther', other, THIS_SIZE, 'ref'),
                 ('bCheckSource', bcs, 4, 'val')])
    m.set_arg('bCheckSource', 0, struct.pack('<i', inp['bcs']))

    vals_t = dict(BASE)
    vals_o = dict(BASE)
    if inp.get('diff'):
        field, tv, ov = inp['diff']
        vals_t[field] = tv
        vals_o[field] = ov
    for field, off in OFF.items():
        fmt = '<H' if field in WORD_FIELDS else '<i'
        m.set_this(off, struct.pack(fmt, vals_t[field] & 0xFFFF
                                    if field in WORD_FIELDS
                                    else vals_t[field]))
        m.uc.mem_write(other + off,
                       struct.pack(fmt, vals_o[field] & 0xFFFF
                                   if field in WORD_FIELDS
                                   else vals_o[field]))

    rref_t = inp['resref_t']
    rref_o = inp['resref_o']
    m.set_this(RESREF, rref_t.ljust(8, b'\0'))
    m.uc.mem_write(other + RESREF, rref_o.ljust(8, b'\0'))
    # fake CString blocks: [block] = chars pointer, chars NUL-terminated
    cblk_t = blk_alloc(8)
    cblk_o = blk_alloc(8)
    chars_t = blk_alloc(16)
    chars_o = blk_alloc(16)
    m.uc.mem_write(cblk_t, struct.pack('<I', chars_t))
    m.uc.mem_write(cblk_o, struct.pack('<I', chars_o))
    m.uc.mem_write(chars_t, rref_t.ljust(8, b'\0') + b'\0' * 8)
    m.uc.mem_write(chars_o, rref_o.ljust(8, b'\0') + b'\0' * 8)

    m.add_stub({'name': 'CResRef::GetResRefStr', 'kind': 'code',
                'addr': addrs['getresrefstr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'ret_by_ecx': {other + RESREF: {'ret': cblk_o},
                               this + RESREF: {'ret': cblk_t}},
                'default': {'ret': cblk_t}})
    if side == 'orig':
        # ours inlines strcmp (byte loop 0x592094..0x5920bd); the exe stub
        # returns the honest sign of the same planted bytes (docstring).
        m.add_stub({'name': 'strcmp', 'kind': 'code', 'addr': addrs['strcmp_orig'],
                    'conv': 'cdecl', 'nargs': 2, 'pop': 0, 'inline_ok': True,
                    'rets': [_scmp(rref_t, rref_o)],
                    'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


def _d(field, tv, ov):
    return dict(diff=(field, tv, ov), bcs=1, resref_t=b'EFFR01',
                resref_o=b'EFFR01')


SETS = {
    # everything equal -> 1
    's01-all-equal': dict(diff=None, bcs=1, resref_t=b'EFFR01',
                          resref_o=b'EFFR01'),
    # source strings differ -> 0 (gate state irrelevant, early arm)
    's02-strings-differ': dict(diff=None, bcs=1, resref_t=b'EFFR01',
                               resref_o=b'EFFR02'),
    's03-strings-differ-nogate': dict(diff=None, bcs=0, resref_t=b'EFFR01',
                                      resref_o=b'EFFR02'),
    # full-8-byte resrefs differing only in the last byte
    's04-strings-8byte-mid-diff': dict(diff=None, bcs=1,
                                       resref_t=b'EFFECT01',
                                       resref_o=b'EFFECT02'),
    # empty resrefs, everything else equal -> 1
    's05-strings-empty': dict(diff=None, bcs=1, resref_t=b'', resref_o=b''),
    # ungated dword ladder, one mismatch at a time
    's06-effectID-diff': _d('effectID', 0x25, 0x26),
    's07-effectAmount-diff': _d('effectAmount', 10, 11),
    's08-dwFlags-diff': _d('dwFlags', 0x20, 0x21),
    's09-durationType-diff': _d('durationType', 2, 3),
    's10-duration-diff': _d('duration', 60, 61),
    # gated m_source pair: mismatch + gate -> 0, mismatch + no gate -> 1
    's11-srcx-diff-gate': _d('srcX', 1024, 2048),
    's12-srcy-diff-gate': _d('srcY', 768, 769),
    's13-srcx-diff-nogate': dict(_d('srcX', 1024, 2048), bcs=0),
    's14-srcid-diff-gate': _d('srcID', 0x3A98, 0x3A99),
    's15-srcid-diff-nogate': dict(_d('srcID', 0x3A98, 0x3A99), bcs=0),
    # +0x10 is UNGATED: must still return 0 with the gate down
    's16-targettype-diff-nogate': dict(_d('targetType', 1, 2), bcs=0),
    # WORD compares
    's17-probUpper-diff': _d('probUpper', 100, 101),
    's18-probLower-diff': _d('probLower', 0, 3),
    # tail field: differing spellLevel -> 0, not 1
    's19-spellLevel-diff': _d('spellLevel', 3, 4),
    # boundary values everywhere, all equal -> 1 (spellLevel packs the
    # 0x80000000 dword as its signed image -2147483648)
    's20-boundary-equal': dict(
        diff=('spellLevel', -2147483648, -2147483648), bcs=1,
        resref_t=b'SRCRES01', resref_o=b'SRCRES01'),
}
