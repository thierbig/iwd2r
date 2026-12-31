"""0x56DA10 TString::Delete(this, nPos, nCount) -- erase a span, COW-checked.

exe 0x56DA10..0x56DB21 (ret 8, returns this in EAX; ours
'TString::Delete' src/TString.cpp:218, layout identical on both sides:
{head union @0, m_pData @4, m_nLen @8, m_nRes @0xc}, heap block carries
the reference count at m_pData[-1]).

Shape, verified instruction-by-instruction on both listings:
  1. Xran guard: exe `mov eax,[ebp+8](m_nLen); cmp eax,[esp+0xc](nPos);
     jae` skips 0x7F9C0E -- _Xran fires when m_nLen < nPos.  ours: the
     same guard with the THROW inlined (static void Xran() { throw
     std::out_of_range(...) } src/TString.h:93).  NOT DRIVEN: a throw
     needs MSVC EH unwind, which the machine does not emulate, and both
     sides throw identically, so the arm is behavior-identical and out
     of scope (same exclusion rule as c44bd40's length_error arm).
  2. Detach (exe 0x44BD40) runs INLINED in the exe (0x56DA24..0x56DA7D:
     rc==0/0xFF frozen early-outs, rc--, zero all three members,
     repne scasb strlen, PrepareAssign(len,TRUE) 0x44BC20, inline rep
     movs copy, SetLength 0x44BC00); ours CALLS its real
     TString::Detach (unstubbed, runs real; its Tidy/PrepareAssign/
     SetLength/Grow also run real).
  3. newCount = min(nCount, m_nLen - nPos); newCount == 0 returns early
     (exe 0x56DA94 jbe 0x56DB1C) -- AFTER Detach on both sides.
  4. memmove(m_pData+nPos, m_pData+nPos+nCount, remaining-newCount):
     exe CALLS its real CRT memmove 0x7E84F0 (cdecl, add esp,0xc at
     0x56DAB5); ours calls __imp__memmove through the IAT.  Stubbed
     under ONE name 'memmove' both sides, action='copy', NOT
     inline_ok -- the dst/src/count args are DIFFERENTIALLY COMPARED
     in every erase set (the real check of the erase).  Hook spelling:
     exe side kind='code' on the function entry (statically linked
     VC6 CRT, not an import); ours side kind='iat' on the import slot
     -- kind='code' on an ('import', ...) address never fires because
     the call dereferences the slot, it never jumps to its address.
  5. newlen = m_nLen - newCount; Xlen guard newlen > 0xFFFFFFFD
     (exe 0x56DAB8 jbe skips 0x7F9AC2) never fires for valid sets.
  6. End paths (identical structure both sides): m_pData NULL ->
     plain shrink (m_nLen=newlen, m_pData[newlen]=0; Grow 0x44BE10
     first only if m_nRes < newlen); frozen rc==0/0xFF -> same
     shrink, and newlen == 0 instead zeroes m_nLen and m_pData[0];
     exclusive rc in 1..0xFE ->
     rc--, Tidy(FALSE) -- UNREACHABLE after a detach because Grow's
     fresh block always carries rc byte 0 (pBuf[0]=0), so this arm
     needs a non-detached buffer with a live count, which no
     control path reaches; kept in ours' port for listing parity and
     excluded from the sets on BOTH sides equally.

Everything inside TString runs REAL on both sides (Detach,
PrepareAssign, SetLength, Grow, Tidy); only the allocator primitives
are stubbed, exactly per the c44bd40 precedent: operator new[]
bump_new inline_ok both sides (exe 0x7FC95B, ours ??2@YAPAXI@Z),
operator delete[] 'free' both sides (exe 0x7FC984, ours ??_V@YAXPAX@Z,
NOT inline_ok).  It only fires in the grow-shrink set (Grow's Tidy(TRUE)
frees the frozen old block, symmetric on both sides); every Tidy(TRUE)
on the detach path sees m_pData == NULL after Detach's Tidy(FALSE).
ours-only inline_ok
one-sided: IAT memcpy (Detach's copy + Grow's keep-copy; exe copies
with inline rep movs) and a WATCH on TString::Tidy (exe's Tidy runs
real unwatched; the watch shows ours' bDealloc argument).

Sets drive: detach+erase (rc=1), detach of a SHARED buffer (rc=2),
frozen rc=0xFF erase in place, frozen rc=0 with a clamped count,
erase-to-empty through the Tidy(FALSE) end arm (rc=1, detach gives a
rc=0 fresh block so it takes the frozen-empty shrink), frozen rc=0xFF
erase-to-empty (m_nLen=0, m_pData[0]=0, buffer kept), and
pos == m_nLen (newCount clamps to 0: Detach runs, memmove does NOT),
and grow-shrink: a FROZEN (rc=0xFF) buffer whose planted m_nRes=1 is
smaller than newlen=3 -- Detach is skipped so m_nRes survives, and
Delete's tail takes the Grow arm (exe 0x56db05 -> 0x56db0d call
0x44BE10) with both Grow implementations running real (bump_new,
keep-copy, rc-aware free of the frozen block through delete[],
m_nLen=min(old,nCap), m_nRes=nCap).

Preseed: one 0x21 heap block per set (rc byte + 'abcdef', NUL-padded),
m_pData/m_nLen=6/m_nRes=0x1f planted at the same offsets both sides.
m_nRes=0x1f >= any newlen keeps the capacity-Grow arm off; on the
detach path Detach's Tidy(FALSE) zeroes it before PrepareAssign reads
it, so the value never leaks into a branch.  Returns 'void' (EAX=this
on both sides is not part of the compared contract; state + write
stream carry the result, per c44bd40).
"""

import struct

CASE = {
    'name': 'TString::Delete', 'short': 'TString::Delete',
    'exe': 0x56DA10, 'ours': 'TString::Delete',
    'convention': 'thiscall', 'this_class': None, 'this_size': 16,
    'members': (), 'field_mapped': False,
    'extra': {'new_orig': 0x7FC95B, 'delete_orig': 0x7FC984,
              'memmove_orig': 0x7E84F0,
              'new_ours': ('map', '??2@YAPAXI@Z'),
              'delete_ours': ('map', '??_V@YAXPAX@Z'),
              'memmove_ours': ('import', 'vcruntime140.dll!memmove'),
              'memcpy_ours': ('import', 'memcpy'),
              'tidy_ours': ('map', 'TString::Tidy')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    a_pos, a_cnt = blk_alloc(4), blk_alloc(4)
    this = blk_alloc(16)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 16,
                [('nPos', a_pos, 4, 'val'), ('nCount', a_cnt, 4, 'val')])
    m.set_arg('nPos', 0, struct.pack('<i', inp['pos']))
    m.set_arg('nCount', 0, struct.pack('<i', inp['count']))
    ps = inp['preseed']
    data = m.preseed_heap(ps['size'], ps['content'], ps['refcount'])
    m.set_this(4, struct.pack('<I', data))
    m.set_this(8, struct.pack('<i', ps['len']))
    m.set_this(0xC, struct.pack('<i', ps['res']))
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new',
                'inline_ok': True})
    m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                'addr': addrs['delete_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    if side == 'ours':
        # kind 'iat': the call dereferences the IAT slot, so the hook is
        # the magic dword machine.py writes INTO the slot -- kind 'code'
        # on an import never fires (eip never equals the slot address).
        m.add_stub({'name': 'memmove', 'kind': 'iat',
                    'addr': addrs['memmove_' + side], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy'})
    else:
        # exe's CRT memmove 0x7E84F0 is a real statically-linked VC6
        # function (not an import), so kind 'code' hooks its entry eip.
        m.add_stub({'name': 'memmove', 'kind': 'code',
                    'addr': addrs['memmove_' + side], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy'})
    if side == 'ours':      # kind 'iat': the call goes through the IAT slot
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_watch({'name': 'TString::Tidy', 'addr': addrs['tidy_ours'],
                     'conv': 'thiscall', 'nargs': 1, 'inline_ok': True})
    return m


def _ps(rc, res=0x1F):
    return dict(size=0x21, content=b'abcdef', refcount=rc, len=6, res=res)


SETS = {
    'mid-erase': dict(preseed=_ps(1), pos=2, count=3),
    'shared-erase': dict(preseed=_ps(2), pos=2, count=3),
    'frozen-ff-erase': dict(preseed=_ps(0xFF), pos=2, count=3),
    'frozen-0-clamp': dict(preseed=_ps(0), pos=2, count=99),
    'detach-to-empty': dict(preseed=_ps(1), pos=0, count=6),
    'frozen-ff-to-empty': dict(preseed=_ps(0xFF), pos=0, count=6),
    'pos-eq-len': dict(preseed=_ps(1), pos=6, count=2),
    'grow-shrink': dict(preseed=_ps(0xFF, 1), pos=0, count=3),
}
