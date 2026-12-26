"""0x59ABD0 CGameObjectArray::FindObjectId(SHORT id) -> LONG, diff emu.

Vanilla (0x59ABD0-0x59ACB4, ret 4): SEH frame (fs:[0] push/pop -- TIB
writes are not compared, machine.py drops the 'tib' lane).  CSingleLock
ctor 0x7E6CBB(&m_cs, FALSE) + Lock 0x7E6CE2(-1) run native (fake
CSyncObject vtable, exe Lock +0xC / Unlock +0x14, ours +4/+8;
c59a740/c59a0f0 precedent).  Lock failure (ret 0) -> UtilAssert 0x780C00
(InfGame.cpp line 0x46a = 1130), NORETURN-stubbed both sides (ours'
assert aborts; machine compares the terminations, reporter args fully
masked).  Scan: ax = word [esi+0x28] (m_nMaxArrayIndex); `test ax,ax /
jl` skips to notfound; edx = [esi+0x20] (m_pArray); si = word
[esp+0x20] (the SHORT arg's low word).  Loop 0x59AC39: `lea ecx,
[ecx+ecx*2]` / `cmp word [edx+ecx*4+6], si` -- 12-byte entries, objectId
word at +6, scanning slots maxidx, maxidx-1 .. 0 inclusive.  Found:
`movsx esi, word [entry+6]` / `movsx eax, ax` (slot) / `shl eax, 0x10`
/ `or esi, eax` -> (slot << 16) | id through the double Unlock
(explicit wrapper dispatch + dead dtor wrapper).  Notfound: same double
Unlock, `or eax, -1`.  ours: src/CGameObjectArray.cpp 661 -- same
skeleton (`SHORT arrayIndex = m_nMaxArrayIndex; while (arrayIndex >= 0)
...  m_pArray[arrayIndex].m_objectId == id` -> `(arrayIndex << 16) |
id` / -1).  Sign semantics pinned by found-negid: both images
sign-extend the matched id to 32 bits BEFORE the `|` (slot<<16), so a
negative id at a nonzero slot returns the sign-extended value on both
sides (0xFFFFFFFE, not 0x0001FFFE).

Fixtures: entry id words are planted in an input-only blk area -- this
function only READS entries (no compared writes land outside the lock
temp on the stack), so preseed_heap is not needed (c59a740 needed it
for the entry+8 store; there is no store here).  Receiver plants:
this+0 = fake CSyncObject vtable, this+0x20 = m_pArray, this+0x28 =
m_nMaxArrayIndex (word, signed -- drives the jl skip and the scan
start).  The arg cell is a full dword whose low word is the SHORT id
(the exe reads only word [esp+0x20]; the harness pushes the same cell
for both sides).  VT_LOCK's ret drives lockfail vs proceed; VT_UNLOCK
ret 1 covers the explicit Unlock on both exit paths (the dtor wrapper
does not dispatch after it on either image).
"""

import struct

CASE = {
    'name': 'CGameObjectArray::FindObjectId',
    'short': 'CGameObjectArray::FindObjectId(SHORT) -> LONG',
    'exe': 0x59ABD0,
    'ours': ('map', '?FindObjectId@CGameObjectArray@@QAEHF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObjectArray',
    'this_size': 0x2E,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'ua': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'u32',
}

VT_LOCK = 0x800    # CSingleLock::Lock vstub (STUB_PAGE + this)
VT_UNLOCK = 0x810  # CSingleLock::Unlock vstub

DEFAULT = dict(maxidx=2, id=7, ok=1, i0=5, i1=7, i2=9)


def _s(**kw):
    d = dict(DEFAULT)
    d.update(kw)
    return d


SETS = {
    'found-mid':       _s(),
    'found-top':       _s(id=9),
    'found-bottom':    _s(id=5),
    'found-single':    _s(maxidx=0, i0=5, id=5),
    'found-negid':     _s(i1=-2, id=-2),
    'notfound':        _s(id=11),
    'notfound-single': _s(maxidx=0, id=11),
    'notfound-neg':    _s(maxidx=-1),
    'lockfail':        _s(ok=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    S = side == 'orig'

    this = blk_alloc(CASE['this_size'])
    lockvt = blk_alloc(0x18)
    acell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('id', acell, 4, 'val')])

    # entries: input-only plant -- FindObjectId only reads them (id word
    # at +6 of each 12-byte slot), no compared writes land in the array.
    arr = blk_alloc(24)
    for k, idv in enumerate((inp['i0'], inp['i1'], inp['i2'])):
        m.uc.mem_write(arr + 12 * k + 6, pack('<h', idv))

    # planted receiver state
    m.uc.mem_write(this + 0x00, pack('<I', lockvt))
    m.uc.mem_write(this + 0x20, pack('<I', arr))
    m.uc.mem_write(this + 0x28, pack('<h', inp['maxidx']))

    # fake CSyncObject vtable at &m_cs: exe Lock +0xC / Unlock +0x14,
    # ours +4/+8; the native wrappers 0x7E6CBB/0x7E6CE2/0x7E6CF7 run.
    if S:
        m.uc.mem_write(lockvt + 0x0C, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(lockvt + 0x14, pack('<I', STUB_PAGE + VT_UNLOCK))
    else:
        m.uc.mem_write(lockvt + 0x04, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(lockvt + 0x08, pack('<I', STUB_PAGE + VT_UNLOCK))

    # the SHORT arg rides in the low word of a full-dword cell (exe reads
    # word [esp+0x20]; ours reads cx/si)
    m.uc.mem_write(acell, pack('<I', inp['id'] & 0xFFFF))

    m.add_stub({'name': 'CSingleLock_Lock', 'kind': 'code',
                'addr': STUB_PAGE + VT_LOCK, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['ok']}})
    m.add_stub({'name': 'CSingleLock_Unlock', 'kind': 'code',
                'addr': STUB_PAGE + VT_UNLOCK, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 1}})
    # UtilAssert: NORETURN both sides (InfGame.cpp line 1130 lock-fail
    # arm; ours' real one aborts, the exe arm falls through -- compared
    # as terminations, reporter args fully masked).
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua' if S else 'ua_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'noreturn': True})

    return m
