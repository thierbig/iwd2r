#!/usr/bin/env python3
"""The function-independent Unicorn core of the differential emulator.

Moved from the Task 72 spike (tools/emu/emu_diff.py) unchanged: for one
function it maps a whole PE image at its ImageBase, gives it a stack, a
deterministic bump scratch heap, a zeroed `this` block and arg blocks, sets
the arguments per calling convention, runs until return, and records

  (a) every memory write as (region, offset, size, value),
  (b) every outgoing call (stubbed, or watched while really running) with its
      args per the callee's convention,
  (c) the return value (EAX).

run_case() runs the same case on both images and prints the verdict.  The
paths (original exe, our build) are parameters here; cases live in
tools/emu/cases/, and tools/oracle.py's `emu` subcommand drives this module
through the emulation venv's interpreter ($IWD2R_HOME/emu-venv).
"""

import os
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP, UC_X86_REG_EBP, UC_X86_REG_EIP,
    UC_X86_REG_CS, UC_X86_REG_DS, UC_X86_REG_ES, UC_X86_REG_SS, UC_X86_REG_FS,
    UC_X86_REG_GDTR, UC_X86_REG_FPCW,
)

IMAGE_BASE = 0x400000
# scratch regions sit above the largest image (ours spans ~0x102c000)
STACK_LO, STACK_SZ = 0x10000000, 0x00100000
HEAP_LO, HEAP_SZ = 0x11000000, 0x00100000
BLK_LO, BLK_SZ = 0x12000000, 0x00020000
TIB_LO = 0x7FF9E000
RET_MAGIC = 0x60000000       # emu_start() until-address; never executed
STUB_PAGE = 0x61000000       # address space for IAT-slot stub redirects
GDT_LO = 0x62000000          # x86-32 has no FS_BASE reg; point FS at the TIB via a GDT
ESP0 = STACK_LO + STACK_SZ - 0x1000
# list_init scaffolding below the caller's frame (the stack lane, which the
# verdict drops: std::list teardown shape is the implementation's, not the
# port's -- see the action's note)
LIST_SCRATCH = ESP0 - 0x20000
HEAP_BUMP0 = HEAP_LO + 0x1000
BLK_PTR = [BLK_LO]           # bump cursor for this/args/sentinel blocks

# fixed sentinel object addresses (inputs; never dereferenced by stubs)
SENT = {'anim': BLK_LO + 0x18000, 'shadow': BLK_LO + 0x19000, 'vidcell': BLK_LO + 0x1A000}


def blk_alloc(size):
    addr = (BLK_PTR[0] + 0xF) & ~0xF
    BLK_PTR[0] = addr + size
    assert BLK_PTR[0] < SENT['anim'], 'block area exhausted'
    return addr


# ---------------------------------------------------------------- PE loading

class PeImage:
    def __init__(self, path):
        self.path = path
        self.data = path.read_bytes()
        d = self.data
        pe = struct.unpack_from('<I', d, 0x3C)[0]
        assert d[pe:pe + 4] == b'PE\0\0', f'{path}: not a PE'
        machine, nsec, _, _, _, opt_size, _ = struct.unpack_from('<HHIIIHH', d, pe + 4)
        assert machine == 0x14C, f'{path}: not i386'
        opt = pe + 24
        magic = struct.unpack_from('<H', d, opt)[0]
        assert magic == 0x10B, f'{path}: not PE32'
        self.image_base = struct.unpack_from('<I', d, opt + 28)[0]
        assert self.image_base == IMAGE_BASE, hex(self.image_base)
        self.sections = []
        so = opt + opt_size
        for i in range(nsec):
            name, vsize, va, rsize, roff = struct.unpack_from('<8sIIII', d, so + 40 * i)
            self.sections.append((name.rstrip(b'\0').decode(), va, vsize, rsize, roff))
        self.span = max(va + max(vsize, rsize) for _, va, vsize, rsize, _ in self.sections)
        self.span = (self.span + 0xFFF) & ~0xFFF

    def section_of(self, va):
        for name, sva, vsize, rsize, _ in self.sections:
            if sva <= va < sva + max(vsize, rsize):
                return name
        return None

    def foff(self, rva):
        """file offset of an RVA."""
        for _name, sva, vsize, rsize, roff in self.sections:
            if sva <= rva < sva + max(vsize, rsize):
                return roff + (rva - sva)
        raise ValueError(f'{self.path}: rva {rva:#x} outside every section')

    def import_slots(self):
        """IAT slot addresses from the import table, for ours-side addresses
        that must not be pinned to one build (fix 2):

            {'kernel32.dll!copyfilea': slot VA, ..., 'copyfilea': VA}

        Keys are 'dll!name' (dll lowercased; ordinals as 'dll!#N'), plus a
        bare-name key when exactly one DLL imports that name.  Values are
        absolute VAs (image_base + FirstThunk + 4*i).
        """
        if getattr(self, '_import_slots', None):
            return self._import_slots
        d = self.data
        pe = struct.unpack_from('<I', d, 0x3C)[0]
        opt = pe + 24
        imp_rva = struct.unpack_from('<I', d, opt + 96 + 8)[0]      # dir 1
        slots, plain = {}, {}
        desc = self.foff(imp_rva)
        while True:
            oft, _ts, _fwd, name_rva, ft = struct.unpack_from('<IIIII', d, desc)
            if not oft and not ft:
                break
            n_off = self.foff(name_rva)
            dll = d[n_off:d.index(b'\0', n_off)].decode(errors='replace').lower()
            ent_off = self.foff(oft or ft)
            i = 0
            while True:
                ent = struct.unpack_from('<I', d, ent_off + 4 * i)[0]
                if not ent:
                    break
                if ent & 0x80000000:
                    bare = f'#{ent & 0xFFFF}'
                else:
                    h = self.foff(ent)
                    bare = d[h + 2:d.index(b'\0', h + 2)].decode(errors='replace')
                key = f'{dll}!{bare}'
                slots[key] = self.image_base + ft + 4 * i
                plain.setdefault(bare.lower(), set()).add(key)
                i += 1
            desc += 20
        for bare, keys in plain.items():
            if len(keys) == 1:
                slots.setdefault(bare, slots[next(iter(keys))])
        self._import_slots = slots
        return slots


# ---------------------------------------------------------------- one machine

class Machine:
    """One Unicorn instance running one side (original or ours) of one case.

    arg_blocks: [(name, addr, size, mode)] where mode is 'ref' (the 4-byte
    address of a memory block is pushed) or 'val' (the block holds one dword
    that is pushed by value).  Every x86 argument push here is 4 bytes.
    """

    def __init__(self, side, pe, entry, conv, this_addr, this_size, arg_blocks,
                 sents=None):
        self.side, self.pe, self.entry, self.conv = side, pe, entry, conv
        self.this_addr, self.this_size = this_addr, this_size
        self.arg_blocks = arg_blocks
        # per-machine normalization sentinels ({key: addr}): own-image data
        # addresses a side pushes by value (e.g. CVidPalette::Realize's
        # rgbTempPal -- exe literal 0x9064F8 vs ours' map-resolved static).
        # Checked in _norm before every region test; module SENT cannot
        # hold one key for both lanes because both machines exist (and
        # normalize) before either starts.
        self.sents = dict(sents or {})
        self.writes = []                      # (region, offset, size, value)
        self.calls = []                       # [name, [norm args], ret, inline_ok]
        # last-executed PCs ring buffer, only when EMU_DEBUG_TRACE is set
        # (a Unicorn code hook on every instruction is far too slow to pay
        # for outside an error hunt); printed by run_case's ERROR path.
        # EMU_DEBUG_TRACE=/path dumps the FULL history to that file instead
        # (unwinding a derailment needs more than the 64-PC ring).
        val = os.environ.get('EMU_DEBUG_TRACE')
        self._trace = [] if val else None
        self._trace_file = val if (val and '/' in val) else None
        # Callables run after a normal return; each gives [name, decoded] for
        # the end of the compared call stream.  For a result whose bytes hold
        # pointers (an object with a CString in it), compared by content.
        self.at_end = []
        self.ret = None
        self.error = None
        self.bump = HEAP_BUMP0
        self.uc = Uc(UC_ARCH_X86, UC_MODE_32)
        self._build()

    # -- setup ------------------------------------------------------------
    @staticmethod
    def _gdt_desc(base, limit, access, gran):
        b = bytearray(8)
        b[0] = limit & 0xFF
        b[1] = (limit >> 8) & 0xFF
        b[2] = base & 0xFF
        b[3] = (base >> 8) & 0xFF
        b[4] = (base >> 16) & 0xFF
        b[5] = access
        b[6] = ((limit >> 16) & 0x0F) | (gran & 0xF0)
        b[7] = (base >> 24) & 0xFF
        return bytes(b)

    def _build(self):
        uc = self.uc
        base = self.pe.image_base
        uc.mem_map(base, self.pe.span)
        uc.mem_write(base, self.pe.data[:0x1000])          # headers page
        for _, va, vsize, rsize, roff in self.pe.sections:
            if rsize:
                uc.mem_write(base + va, self.pe.data[roff:roff + rsize])
        uc.mem_map(STACK_LO, STACK_SZ)
        uc.mem_map(HEAP_LO, HEAP_SZ)
        uc.mem_map(BLK_LO, BLK_SZ)
        uc.mem_map(TIB_LO, 0x1000)
        uc.mem_write(TIB_LO, b'\xff' * 4)                  # SEH chain end
        uc.mem_map(RET_MAGIC, 0x1000)
        uc.mem_map(STUB_PAGE, 0x1000)
        uc.mem_map(GDT_LO, 0x1000)
        flat = self._gdt_desc(0, 0xFFFFF, 0x9A, 0xC0)       # [1] code, base 0, 32-bit
        flat += self._gdt_desc(0, 0xFFFFF, 0x92, 0xC0)      # [2] data/stack, base 0
        flat += self._gdt_desc(TIB_LO, 0xFFFFF, 0x92, 0xC0)  # [3] fs -> TIB
        uc.mem_write(GDT_LO, self._gdt_desc(0, 0, 0, 0) + flat)
        uc.reg_write(UC_X86_REG_GDTR, (0, GDT_LO, 31, 0))   # selector, base, limit, flags
        uc.reg_write(UC_X86_REG_CS, 0x08)
        uc.reg_write(UC_X86_REG_DS, 0x10)
        uc.reg_write(UC_X86_REG_ES, 0x10)
        uc.reg_write(UC_X86_REG_SS, 0x10)                   # B=1: 32-bit stack, no 64K wrap
        uc.reg_write(UC_X86_REG_FS, 0x18)                   # selector for entry 3
        # Unicorn's reset FPU control word is 0x0000 (no exception masks). A real
        # Windows thread starts with CW=0x027F (all masks set), and the CRT's
        # exception-aware _ftol2 relies on it: iwd2.exe 0x7EA074 -> 0x7F3726 does
        # fstcw and treats a clear precision-mask bit as "unmasked inexact" and
        # throws (_invalid_parameter, 0x7f2f4f). Give both machines the startup CW.
        uc.reg_write(UC_X86_REG_FPCW, 0x027F)
        for _, addr, size, _ in self.arg_blocks:
            uc.mem_write(addr, b'\0' * size)
        uc.mem_write(self.this_addr, b'\0' * self.this_size)
        self.heap_init = bytes(uc.mem_read(HEAP_LO, HEAP_SZ))
        self.block_init = {n: bytes(uc.mem_read(a, s)) for n, a, s, _ in self.arg_blocks}
        self.this_init = bytes(uc.mem_read(self.this_addr, self.this_size))

        self.stubs = {}                                    # hook addr -> spec
        self.watch = {}                                    # addr -> spec
        self._retseq = {}                                  # hook addr -> next 'rets' index
        self._flagseq = {}                        # (hook addr, flip idx) -> call count
        self.icount = 0
        self.terminated = None        # noreturn stub: (name, [args]) at stop (fix 3)
        uc.hook_add(UC_HOOK_CODE, self._on_code)
        uc.hook_add(UC_HOOK_MEM_WRITE, self._on_write)

    def set_this(self, off, data):
        self.uc.mem_write(self.this_addr + off, data)

    def set_arg(self, name, off, data):
        addr = next(a for n, a, _s, _m in self.arg_blocks if n == name)
        self.uc.mem_write(addr + off, data)

    def preseed_heap(self, size, content, refcount):
        """One deterministic pre-run allocation; returns the data pointer."""
        assert len(content) <= size, 'preseed content larger than reservation'
        addr = self._bump(size)
        buf = bytes([refcount & 0xFF]) + content
        # Reserve/write size+1: the leading refcount byte lives INSIDE the
        # block, but must not eat the last content byte when len == size
        # (fix 86e23c0: that byte used to spill onto the next preseed's
        # refcount slot and be zeroed by it, corrupting vtable pointers).
        self.uc.mem_write(addr, buf.ljust(size + 1, b'\0'))
        return addr + 1

    def _bump(self, size):
        addr = (self.bump + 7) & ~7
        self.bump = addr + size + 1      # +1: the refcount byte's own slot
        assert self.bump < HEAP_LO + HEAP_SZ, 'scratch heap exhausted'
        return addr

    def add_stub(self, spec):
        # 'side': the only side it is for. An address of the original in our
        # image is whatever this build put there.
        if spec.get('side', self.side) != self.side:
            return
        if spec.get('kind') == 'iat':                      # call goes through [slot]
            magic = STUB_PAGE + 0x10 * (1 + len(self.stubs))
            self.uc.mem_write(spec['addr'], struct.pack('<I', magic))
            spec = dict(spec, hook_addr=magic)
        else:
            spec = dict(spec, hook_addr=spec['addr'])
        self.stubs[spec['hook_addr']] = spec

    def add_watch(self, spec):
        self.watch[spec['addr']] = spec

    # -- run ----------------------------------------------------------------
    def start(self):
        uc = self.uc
        esp = ESP0
        # push args right-to-left (each is one 4-byte push), then sentinel ret
        for name, addr, _size, mode in reversed(self.arg_blocks):
            v = addr if mode == 'ref' else struct.unpack('<I', uc.mem_read(addr, 4))[0]
            esp -= 4
            uc.mem_write(esp, struct.pack('<I', v))
        esp -= 4
        uc.mem_write(esp, struct.pack('<I', RET_MAGIC))
        uc.reg_write(UC_X86_REG_ESP, esp)
        self.entry_esp = esp                                # ESP at entry: [ESP]=ret, [ESP+4]=arg0
        if self.conv == 'thiscall':
            uc.reg_write(UC_X86_REG_ECX, self.this_addr)
        uc.reg_write(UC_X86_REG_EBP, ESP0)
        try:
            uc.emu_start(self.entry, RET_MAGIC, count=2_000_000)
        except UcError as e:
            self.error = f'{e} at eip=0x{uc.reg_read(UC_X86_REG_EIP):08x} (icount={self.icount})'
            if __import__('os').environ.get('EMU_DEBUG_CALLS'):
                import struct as _s
                esp = uc.reg_read(UC_X86_REG_ESP)
                ib = self.pe.image_base
                try:
                    stack = uc.mem_read(esp, 0x400)
                    out = []
                    for i in range(0, 0x400, 4):
                        v = _s.unpack_from('<I', stack, i)[0]
                        if ib <= v < ib + self.pe.span:
                            out.append(f'esp+{i:#x}:{v:#x}')
                    print(f'  [stack rets@fault] {" ".join(out[:16])}')
                except UcError:
                    pass
            return
        if self.terminated:            # stopped at a noreturn callee (fix 3)
            return
        if uc.reg_read(UC_X86_REG_EIP) != RET_MAGIC:
            self.error = f'instruction budget exhausted (icount={self.icount})'
            return
        self.ret = uc.reg_read(UC_X86_REG_EAX)
        for decode in self.at_end:
            self.calls.append([*decode(), None, False])

    # -- hooks ---------------------------------------------------------------
    def _region(self, addr):
        if STACK_LO <= addr < STACK_LO + STACK_SZ:
            return 'stack', addr - self.entry_esp
        if self.this_addr <= addr < self.this_addr + self.this_size:
            return 'this', addr - self.this_addr
        for n, a, s, _m in self.arg_blocks:
            if a <= addr < a + s:
                return 'arg:' + n, addr - a
        if HEAP_LO <= addr < HEAP_LO + HEAP_SZ:
            return 'heap', addr - HEAP_LO
        if TIB_LO <= addr < TIB_LO + 0x1000:
            return 'tib', addr - TIB_LO
        if self.pe.image_base <= addr < self.pe.image_base + self.pe.span:
            return 'image', addr - self.pe.image_base
        return 'other', addr

    def _rec_write(self, addr, size, value):
        region, off = self._region(addr)
        if region == 'heap':
            hm = getattr(self, 'heap_map', None)
            if hm is not None:
                off = hm(off) if callable(hm) else hm.get(off, off)
        self.writes.append((region, off, size, value & ((1 << (size * 8)) - 1)))

    def _rec_write_bytes(self, addr, data):
        """Record a synthetic (stub-emulated) write of arbitrary bytes."""
        for i in range(0, len(data), 4):
            chunk = data[i:i + 4].ljust(4, b'\0')
            self._rec_write(addr + i, 4, struct.unpack('<I', chunk)[0])
        if len(data) % 4:
            pass  # tail handled by the ljust chunk above (over-recorded by <=3 bytes)

    def _on_write(self, uc, access, addr, size, value, ud):
        self._rec_write(addr, size, value)

    def _norm(self, v):
        # per-machine sentinels first: exact matches on addresses that live
        # in each side's OWN image (.data), so no region check can claim
        # them -- see Machine.__init__'s sents comment.
        for k, s in self.sents.items():
            if v == s:
                return 'sent:' + k
        if STACK_LO <= v < STACK_LO + STACK_SZ:
            return 'STACK*'
        if HEAP_LO <= v < HEAP_LO + HEAP_SZ:
            return 'heap+0x%x' % (v - HEAP_LO)
        if BLK_LO <= v < BLK_LO + BLK_SZ:
            if v == self.this_addr:
                return 'this'
            for n, a, _s, _m in self.arg_blocks:
                if v == a:
                    return 'arg:' + n
            for k, s in SENT.items():
                if v == s:
                    return 'sent:' + k
            return 'blk+0x%x' % (v - BLK_LO)
        return '0x%08x' % v

    def _stack_args(self, esp, n):
        return [struct.unpack('<I', self.uc.mem_read(esp + 4 + 4 * i, 4))[0] for i in range(n)]

    def _rec_args(self, spec, raw):
        # Recorded call arguments, normalized.  An optional spec['arg_masks']
        # (aligned to raw, so index 0 is `this` for thiscall) masks an
        # argument to its declared parameter width before normalizing: the
        # x86 ABI leaves a sub-dword argument's upper bits unspecified, and
        # ours' codegen does push them (mov cl, [flag] into an ECX that
        # still holds a pointer, then push ecx), so a BYTE parameter is
        # compared at the byte.  None (or a short list) leaves the argument
        # at full width.
        #
        # An optional spec['arg_cstr'] (same alignment) derefs an argument
        # instead of normalizing the pointer: printf-family calls push a
        # format-literal address that lives in each image's own .rdata/
        # .data, so raw pointer tokens can never compare EQUAL across
        # sides.  The honest comparison is the pointed-to NUL-terminated
        # bytes -- both sides picking the same arm yields the same
        # 'cstr:' token, one side picking the wrong arm is a real DIFF.
        # Reads cap at 200 bytes; a slot that is not a real literal
        # faults loudly rather than degrading to the pointer token.
        masks = spec.get('arg_masks')
        derefs = spec.get('arg_cstr')
        dwords = spec.get('arg_dwords')
        if not masks and not derefs and not dwords:
            return [self._norm(a) for a in raw]
        out = []
        for i, a in enumerate(raw):
            if dwords and i in dwords:
                # A pointer argument whose POINTEE matters (c4ec390: the
                # CVariable& of CNamedCreatureVariableHash::AddKey): record
                # the dwords at [arg+off] for each off of dwords[i], after
                # the pointer's own token (or its 'arg_cstr' text).  A
                # stack temp's address is 'STACK*' on both sides; its
                # fields are the claim.
                tok = self._cstr_at(a) if (
                    derefs and i < len(derefs) and derefs[i]) else self._norm(
                    a & (masks[i] if masks and i < len(masks)
                         and masks[i] is not None else 0xFFFFFFFF))
                out.append(tok + '->' + ','.join(
                    '%08x' % struct.unpack('<I', self.uc.mem_read(a + off, 4))[0]
                    for off in dwords[i]))
                continue
            if derefs and i < len(derefs) and derefs[i]:
                out.append(self._cstr_at(a))
                continue
            if masks and i < len(masks) and masks[i] is not None:
                a &= masks[i]
            out.append(self._norm(a))
        return out

    def _cstr_at(self, addr):
        data = bytearray()
        while len(data) < 200:
            b = bytes(self.uc.mem_read(addr + len(data), 1))
            if b == b'\0':
                break
            data += b
        return 'cstr:' + data.decode('latin-1')

    def _on_code(self, uc, addr, size, ud):
        self.icount += 1
        if self._trace is not None:
            self._trace.append(addr)
            if len(self._trace) > 64:
                del self._trace[:32]
        if addr == RET_MAGIC:
            uc.emu_stop()
            return
        spec = self.stubs.get(addr)
        if spec is not None:
            self._apply_stub(spec)
            return
        w = self.watch.get(addr)
        if w is not None:
            esp = uc.reg_read(UC_X86_REG_ESP)
            raw = ([uc.reg_read(UC_X86_REG_ECX)] if w['conv'] == 'thiscall' else []) \
                + self._stack_args(esp, w['nargs'])
            self.calls.append([w['name'], self._rec_args(w, raw), None,
                               w.get('inline_ok', False)])

    def _apply_stub(self, spec):
        uc = self.uc
        esp = uc.reg_read(UC_X86_REG_ESP)
        retaddr = struct.unpack('<I', uc.mem_read(esp, 4))[0]
        stack_args = self._stack_args(esp, spec['nargs'])
        raw = ([uc.reg_read(UC_X86_REG_ECX)] if spec['conv'] == 'thiscall' else []) + stack_args
        action = spec.get('action', 'plain')
        retval = spec.get('ret', 0)

        if spec.get('noreturn'):
            # fix 3: the callee never returns (assert/abort).  End this
            # side's run AT the call and record it; run_case compares the
            # two terminations instead of ret/state.
            self.terminated = (spec['name'], self._rec_args(spec, raw))
            self.calls.append([spec['name'], self._rec_args(spec, raw), None,
                               spec.get('inline_ok', False)])
            uc.emu_stop()
            return

        if callable(action):
            # A stub written in Python: action(machine, raw) -> (ret, rec).
            # `raw` is the undecoded argument list (`this` first for a
            # thiscall).  rec is what the compared call stream records --
            # normally the arguments decoded to their content, because
            # string and file helpers take pointers that never agree across
            # the images -- or None for a helper with no effect of its own
            # (tools/emu/lib_model.py).
            retval, rec = action(self, raw)
            self.calls.append([spec['name'], self._rec_args(spec, raw) if rec is None else rec,
                               None, rec is None])
            uc.reg_write(UC_X86_REG_ESP, esp + 4 + spec.get('pop', 0))
            uc.reg_write(UC_X86_REG_EAX, retval & 0xFFFFFFFF)
            uc.reg_write(UC_X86_REG_EIP, retaddr)
            return
        if action == 'bump_new':
            size = stack_args[0]
            ptr = self._bump(size)
            if size:
                uc.mem_write(ptr, b'\0' * size)
                self._rec_write_bytes(ptr, b'\0' * size)
            retval = ptr
        elif action == 'copy':
            dst, src, n = stack_args[0], stack_args[1], stack_args[2]
            data = bytes(uc.mem_read(src, n)) if n else b''
            if n:
                uc.mem_write(dst, data)
                self._rec_write_bytes(dst, data)
            retval = dst
        elif action == 'copy_n':
            # Fixed-size copy for a 2-arg ABI where the length is a
            # property of the callee, not a stack arg (c4765c0:
            # user32!CopyRect(dst, src) always moves 16 bytes -- the exe
            # pushes no length for the 'copy' action's third arg to read).
            dst, src = stack_args[0], stack_args[1]
            n = spec.get('n', 0)
            if n:
                data = bytes(uc.mem_read(src, n))
                uc.mem_write(dst, data)
                self._rec_write_bytes(dst, data)
            retval = dst
        elif action == 'fill':
            # memset(dst, val, n): write n copies of val's low byte at dst,
            # recording the synthetic bytes (mirror of 'copy' for the
            # (dst, val, n) ABI).
            dst, val, n = stack_args[0], stack_args[1], stack_args[2]
            if n:
                data = bytes([val & 0xFF]) * n
                uc.mem_write(dst, data)
                self._rec_write_bytes(dst, data)
            retval = dst
        elif action == 'strncpy':
            # strncpy(dst, src, n): copy src up to its NUL (capped at n) and
            # NUL-pad the rest of n -- what the real CRT does.  'copy' would
            # drag n bytes of the image past a short literal (c4ec390: ours'
            # CVariable ctor strncpy(m_name, "", 0x20) sits right beside a
            # pointer table in .rdata).  Ours' ucrt strncpy is an import
            # (IAT stub); the exe's statically linked _strncpy 0x7E83A0 is
            # real code and needs no stub.
            dst, src, n = stack_args[0], stack_args[1], stack_args[2]
            if n:
                chunk = bytes(uc.mem_read(src, n))
                data = chunk.split(b'\0', 1)[0]
                data = data.ljust(n, b'\0')
                uc.mem_write(dst, data)
                self._rec_write_bytes(dst, data)
            retval = dst
        elif action == 'free':
            retval = 0
        elif action in ('interlocked_inc', 'interlocked_dec'):
            # InterlockedIncrement/Decrement(LONG*): read-modify-write the
            # target DWORD and hand back the NEW value.  The branchy caller
            # (VC6 CString release path: `if (InterlockedDecrement(&nRefs)
            # <= 0) FreeBuffer()`) reads EAX signed, so a plain ret stub
            # corrupts COW sharing -- the share never counts and the release
            # sees <= 0, frees a block a live CString still points into, and
            # the LIFO pool hands that same block to the next alloc, which
            # overwrites the live string's bytes.
            ptr = stack_args[0]
            val = (struct.unpack('<i', uc.mem_read(ptr, 4))[0]
                   + (1 if action == 'interlocked_inc' else -1))
            val &= 0xFFFFFFFF
            uc.mem_write(ptr, struct.pack('<I', val))
            self._rec_write(ptr, 4, val)
            retval = val
        elif action == 'assign_ecx':
            # thiscall shared-pointer assign/copy-ctor primitive: store the
            # 4-byte word at stack_args[0] through ECX (`this`), return ECX
            # (*this).  Both implementations' real bodies (exe operator=
            # 0x7FCD07 refcount dance, ours copy-ctor) reduce to this store;
            # give both sides the SAME stub name so the calls compare while
            # the string internals stay out of the case by construction.
            # deref=False (operator=(const char*) shape): stack_args[0] IS the
            # char* to store, not a pointer to the source object -- both
            # implementations store an own-image string pointer (exe literal /
            # ours Empty() singleton), which vptr_norm normalizes per side.
            if spec.get('deref', True):
                val = struct.unpack('<I', uc.mem_read(stack_args[0], 4))[0]
            else:
                val = stack_args[0] & 0xFFFFFFFF
            ecx = uc.reg_read(UC_X86_REG_ECX)
            uc.mem_write(ecx, struct.pack('<I', val))
            self._rec_write(ecx, 4, val)
            retval = ecx
        elif action == 'copy_ecx':
            # thiscall operator=(const T&) primitive for 8-byte-by-value
            # PODs (CResRef): copy spec['n'] (default 8) bytes from
            # stack_args[0] through ECX (`this`), return ECX (*this).
            # Mirror of 'copy' with the destination in ECX; the real
            # bodies both sides reduce to the inline 2x dword rep movs.
            n = spec.get('n', 8)
            ecx = uc.reg_read(UC_X86_REG_ECX)
            if n:
                data = bytes(uc.mem_read(stack_args[0], n))
                uc.mem_write(ecx, data)
                self._rec_write_bytes(ecx, data)
            retval = ecx
        elif action == 'copy_ecx2':
            # exe CResRef entry-move helper 0x78AC30 (AddMusicPosition
            # shift/insert callee): thiscall with TWO stack args and
            # `ret 8` -- stack_args[1] is the 8-byte source, ECX the
            # primary destination, and stack_args[0] a SECOND
            # destination (the caller's dead stack scratch, written
            # but never read): mov eax,[esp+8] / mov edx,[eax] / mov
            # [ecx],edx / mov eax,[eax+4] / mov [ecx+4],eax / mov
            # eax,[esp+4] / mov [eax],edx / mov ecx,[ecx+4] / mov
            # [eax+4],ecx / ret 8.  Ours' operator= (??4CResRef at
            # 0x6ef1d0) has the SAME two-stack-arg ret-8 dual-write ABI --
            # ECX=dst1, [ebp+8]=dst2 (its caller's dead temp), [ebp+0xc]=
            # src -- so one stub spec serves both sides; inline_ok=True
            # drops the call records out of calls_eq and the write lane
            # carries the comparison (dst2 lands in the stack region,
            # dropped by keep()).
            src, dst2 = stack_args[1], stack_args[0]
            ecx = uc.reg_read(UC_X86_REG_ECX)
            if src:
                data = bytes(uc.mem_read(src, 8))
                uc.mem_write(ecx, data)
                self._rec_write_bytes(ecx, data)
                if dst2:
                    uc.mem_write(dst2, data)
                    self._rec_write_bytes(dst2, data)
            retval = ecx
        elif action == 'clear_len':
            # thiscall CString::Empty-shaped primitive: the observable
            # contract is "nDataLength becomes 0" -- both implementations
            # keep the length at [m_pchData-8] (CStringData header), and
            # loop gates like CSpawnFile::ParseData's `cmp dword [ecx-8],0`
            # read it there for real.  Write that dword through the
            # object's buffer pointer; the real bodies are not runnable
            # here (exe COW release path 0x7FCB51, ours free() in
            # compat/mfc_string.cpp Release for any non-singleton buffer).
            ptr = struct.unpack('<I', uc.mem_read(uc.reg_read(UC_X86_REG_ECX), 4))[0]
            uc.mem_write(ptr - 8, struct.pack('<i', 0))
            self._rec_write(ptr - 8, 4, 0)
            retval = 0
        elif action in ('append_char', 'append_str', 'append_ref'):
            # thiscall CString += primitive: append stack_args[0]'s low byte
            # (char overload), the NUL-terminated bytes read at
            # stack_args[0] (LPCTSTR overload), or -- append_ref, the const
            # CString& overload (case 0x4ED730 CtrlAltDelete_CheckVar) --
            # the bytes at the m_pchData the source object holds (the arg is
            # the object's address, one deref deeper).  Grows nDataLength at
            # [ptr-8] -- loop gates and the inline
            # GetAt-style last-char checks read both for real.  In-place is
            # the honest COW shortcut: every blob these stubs touch is a
            # case-owned fixture with nRefs -1 (locked -> no copy) and spare
            # nAllocLength, so neither implementation would allocate; the
            # real bodies are not runnable here (exe 0x7FCFAA GetBuffer/COW
            # machinery, ours compat CString realloc + free of the
            # bump-allocated blob header).  Recorded per byte so final state
            # stays exact.  spec['at'] pins the target buffer explicitly --
            # needed when the exe object's own m_pchData is an image static
            # the other side can never hold (exe CVariableHash::FindKey
            # 0x54FECA-FED0's inline default ctor stores image static
            # 0x8c1758 straight into its strip buffer, so += must land on a
            # case-owned blob instead; same rationale as setat_char's
            # KickPlayer pin below).
            # spec['repoint'] stores the fixture buffer pointer through ECX
            # (the object's own stack slot, dropped from the write sequence
            # like the inline ctor's store) BEFORE the target-buffer read:
            # a strip loop's caller keeps appending through the object
            # (exe 0x550F70 0x550fe0's empty-check derefs [sTemp], ours
            # compares the same way), so the object's m_pchData must end up
            # on the case-owned blob for the later compares to read the
            # stripped bytes -- 'at' alone would leave it on the per-side
            # empty-string static and every walk compare would see "".
            rep = spec.get('repoint')
            if rep is not None:
                uc.mem_write(uc.reg_read(UC_X86_REG_ECX),
                             struct.pack('<I', rep))
            ptr = spec.get('at')
            if ptr is None:
                ptr = struct.unpack('<I',
                                    uc.mem_read(uc.reg_read(UC_X86_REG_ECX),
                                                4))[0]
            if action == 'append_char':
                data = bytes([stack_args[0] & 0xFF])
            else:
                src = stack_args[0] & 0xFFFFFFFF
                if action == 'append_ref':
                    src = struct.unpack('<I', uc.mem_read(src, 4))[0]
                data = b''
                while True:
                    b = uc.mem_read(src + len(data), 1)[0]
                    if b == 0:
                        break
                    data += bytes([b])
            old = struct.unpack('<i', uc.mem_read(ptr - 8, 4))[0]
            uc.mem_write(ptr + old, data + b'\0')
            for i, b in enumerate(data + b'\0'):
                self._rec_write(ptr + old + i, 1, b)
            uc.mem_write(ptr - 8, struct.pack('<i', old + len(data)))
            self._rec_write(ptr - 8, 4, old + len(data))
            retval = 0
        elif action == 'concat_obj':
            # free CString operator+(const CString&, const CString&) with the
            # VC6-style hidden sret as the FIRST stack arg: stack_args[0] =
            # &result cell, [1] = &lhs cell, [2] = &rhs cell; every cell holds
            # an m_pchData pointer (the same ptr-cell convention the += and
            # assign_ecx stubs use).  Appends the rhs text into the lhs blob
            # (in place: every blob is a case-owned fixture, nRefs -1 locked,
            # spare nAllocLength, so neither implementation would allocate;
            # the real bodies are not runnable here) and stores the lhs
            # pointer through the sret cell; EAX = the sret cell, which the
            # caller re-pushes as operator='s arg (exe 0x7813b8, ours
            # 0x8152c6 -- both push EAX, neither re-reads the slot).  An
            # EMPTY rhs writes nothing -- the real ConcatInPlace early-outs
            # on nSrcLen == 0, and iteration 0's rhs is the exe's image
            # afxEmptyString vs ours' fixture blob, so the empty path must
            # not touch any comparable byte.  Serves c781330's two helper
            # shapes with one recorded contract (3 x STACK* args, per-byte
            # buffer writes): exe CString_Concat 0x7FCDFD (sret-stdcall,
            # callee ret 0xC -> spec pop 0xC) and ours
            # ??H@YA?AVCString@@ABV0@0@Z (cdecl, caller `add esp,0xc`
            # 0x8152c3 -> spec pop 0).
            dptr = struct.unpack('<I', uc.mem_read(stack_args[1], 4))[0]
            sptr = struct.unpack('<I', uc.mem_read(stack_args[2], 4))[0]
            data = b''
            while True:
                b = uc.mem_read(sptr + len(data), 1)[0]
                if b == 0:
                    break
                data += bytes([b])
            if data:
                old = struct.unpack('<i', uc.mem_read(dptr - 8, 4))[0]
                uc.mem_write(dptr + old, data + b'\0')
                for i, b in enumerate(data + b'\0'):
                    self._rec_write(dptr + old + i, 1, b)
                uc.mem_write(dptr - 8, struct.pack('<i', old + len(data)))
                self._rec_write(dptr - 8, 4, old + len(data))
            uc.mem_write(stack_args[0], struct.pack('<I', dptr))
            self._rec_write(stack_args[0], 4, dptr)  # stack cell -> dropped
            retval = stack_args[0]
        elif action == 'init_cstr':
            # thiscall CString default-ctor-shaped primitive: store a fixed
            # fixture buffer pointer (spec['val']) through ECX (`this`) as
            # the object's m_pchData and return 0.  The real bodies are not
            # runnable here: the exe inlines its ctor (0x7a6d33/0x7a6dd2 in
            # KickPlayer load the image's empty-string static 0x8c1758 -- an
            # own-image VA the other side can never hold) and ours points at
            # the compat Empty() singleton, which would COW-copy on first
            # write.  Pointing the object at one case-planted buffer makes
            # the caller's inline GetLength/SetAt ([m_pchData-8] header
            # reads) run for real on identical bytes.  The store lands in
            # the object's own stack slot, so like the inline ctor's store
            # it drops from the write sequence; the calls lane carries it.
            ecx = uc.reg_read(UC_X86_REG_ECX)
            val = spec.get('val', 0) & 0xFFFFFFFF
            via = spec.get('via')
            if via == 'stack0':
                # UDT-return getters (CString::Left/Right, GetString1): VC6
                # hands the hidden sret slot in as the first stack arg while
                # ECX is the source `this`.  Store through the sret slot and
                # hand the slot back as the by-value result.
                tgt = stack_args[0]
                retval = tgt
            elif via == 'ecx_deref_arg0':
                # operator=(const CString&)/copy-ctor shape: *this := the
                # source object's buffer pointer (share without refcount
                # traffic); ECX is `this`, stack_args[0] the source ref.
                val = struct.unpack('<I', uc.mem_read(stack_args[0], 4))[0]
                tgt = ecx
                retval = ecx
            else:
                tgt = ecx
                retval = spec.get('ret', 0)
            if 'cstr_vals' in spec:
                # Keyed by the LPCTSTR literal's CONTENT: one caller can
                # build two different strings through the same ctor call
                # target (sub_4D1220 pushes "\validate\" then "\final\"),
                # and the literal pointers are image-private per side.
                raw = bytes(uc.mem_read(stack_args[0] & 0xFFFFFFFF, 16))
                val = spec['cstr_vals'].get(raw.split(b'\0')[0],
                                            val) & 0xFFFFFFFF
            uc.mem_write(tgt, struct.pack('<I', val))
            self._rec_write(tgt, 4, val)
        elif action == 'cstr_char':
            # CString(TCHAR, int)-ctor / operator=(TCHAR)-shaped primitive:
            # reset a case-planted scratch buffer to [at]=ch, [at+1]=0 and
            # nDataLength [at-8]=1, store the buffer pointer through ECX
            # (this->m_pchData) and return this.  Both shapes reduce to the
            # same recorded stream, so one stub serves the exe's
            # FromRepeatedChar 0x7fa7c1 / op=(TCHAR) 0x7fa827 pair and ours'
            # ??0CString@@QAE@DH@Z / ??4CString@@QAEAAV0@D@Z pair; only the
            # planted buffer writes compare (object cells are per-side
            # stack temps, dropped), so the byte stream is identical no
            # matter which construction each side used.
            ch = stack_args[0] & 0xFF
            at = spec.get('at')
            uc.mem_write(at, bytes([ch, 0]))
            self._rec_write(at, 1, ch)
            self._rec_write(at + 1, 1, 0)
            uc.mem_write(at - 8, struct.pack('<i', 1))
            self._rec_write(at - 8, 4, 1)
            ecx = uc.reg_read(UC_X86_REG_ECX)
            uc.mem_write(ecx, struct.pack('<I', at))
            self._rec_write(ecx, 4, at)
            retval = ecx
        elif action == 'setat_char':
            # thiscall CString::SetAt(i, ch) primitive: store stack_args[1]'s
            # low byte at m_pchData[stack_args[0]] and return 0.  Only one
            # side ever carries it (in KickPlayer the exe calls SetAt
            # 0x7fd114 while ours inlines the header's m_pchData[i] = ch, so
            # the exe stub is marked inline_ok); 'at' pins the case-planted
            # buffer because the exe object's own m_pchData is its image
            # static 0x8c1758.
            pch = spec.get('at')
            if pch is None:
                pch = struct.unpack('<I', uc.mem_read(uc.reg_read(UC_X86_REG_ECX), 4))[0]
            idx = stack_args[0] & 0xFFFFFFFF
            ch = stack_args[1] & 0xFF
            uc.mem_write(pch + idx, bytes([ch]))
            self._rec_write(pch + idx, 1, ch)
            retval = spec.get('ret', 0)
        elif action == 'set_at':
            # thiscall CString::SetAt(i, ch) primitive: write stack_args[1]'s
            # low byte at [this]+stack_args[0] -- both implementations reduce
            # to that one byte store (exe 0x7FD114 `mov [eax+ecx], dl`, ours
            # inlines `mov byte [esi+ecx], 0`).  Recorded per byte so the
            # final state carries the truncation.
            ptr = struct.unpack('<I', uc.mem_read(uc.reg_read(UC_X86_REG_ECX), 4))[0]
            off = stack_args[0]
            val = stack_args[1] & 0xFF
            uc.mem_write(ptr + off, bytes([val]))
            self._rec_write(ptr + off, 1, val)
            retval = 0
        elif action == 'remove_at':
            # thiscall CPtrList::RemoveAt(POSITION) primitive: unlink the
            # node at stack_args[0] from the list in ECX and drop the
            # count -- MFC's CList::RemoveAt body (exe 0x7FB3E3: head/tail
            # member fixups + neighbour cross-links + m_nCount--) exactly
            # as ours inlines it inline (e.g. CGameJournal::DeleteEntry
            # 0x593B..: same four stores + operator delete + dec), so both
            # sides must perform identical recorded stores for the state
            # lanes to compare when the exe calls the real helper while
            # ours has no call at all (the free of the node itself stays
            # unrecorded on both sides -- ours' operator delete is a
            # separate inline_ok stub, the exe's runs inside this stub).
            # Node layout: pNext +0, pPrev +4, data +8; list object:
            # m_pNodeHead +4, m_pNodeTail +8, m_nCount +0xC.
            lst = uc.reg_read(UC_X86_REG_ECX)
            node = stack_args[0]
            head = struct.unpack('<I', uc.mem_read(lst + 4, 4))[0]
            tail = struct.unpack('<I', uc.mem_read(lst + 8, 4))[0]
            nxt = struct.unpack('<I', uc.mem_read(node, 4))[0]
            prv = struct.unpack('<I', uc.mem_read(node + 4, 4))[0]
            if head == node:
                uc.mem_write(lst + 4, struct.pack('<I', nxt))
                self._rec_write(lst + 4, 4, nxt)
            else:
                uc.mem_write(prv, struct.pack('<I', nxt))
                self._rec_write(prv, 4, nxt)
            if tail == node:
                uc.mem_write(lst + 8, struct.pack('<I', prv))
                self._rec_write(lst + 8, 4, prv)
            else:
                uc.mem_write(nxt + 4, struct.pack('<I', prv))
                self._rec_write(nxt + 4, 4, prv)
            cnt = (struct.unpack('<i', uc.mem_read(lst + 0xC, 4))[0] - 1) \
                & 0xFFFFFFFF
            uc.mem_write(lst + 0xC, struct.pack('<i', cnt))
            self._rec_write(lst + 0xC, 4, cnt)
            retval = 0
        elif action == 'remove_head':
            # thiscall CPtrList::RemoveHead() primitive, sibling of
            # 'remove_at' above: unlink the head node from the list in ECX
            # and drop the count -- MFC's CList::RemoveHead body (exe
            # 0x7FBE77: m_pNodeHead = old->pNext, neighbour pPrev/tail
            # fixup, m_nCount--, returns the entry) exactly as ours
            # inlines it (compat CList::RemoveHead: same three recorded
            # stores + operator delete + dec), for when the exe calls the
            # real helper while ours has no call at all (the free of the
            # node itself and FreeNode's free-list recycling stay
            # unrecorded on both sides).  Same node/list layout as
            # 'remove_at'; returns the entry (eax = node->data), which is
            # what the exe's callers consume.
            lst = uc.reg_read(UC_X86_REG_ECX)
            node = struct.unpack('<I', uc.mem_read(lst + 4, 4))[0]
            nxt = struct.unpack('<I', uc.mem_read(node, 4))[0]
            prv = struct.unpack('<I', uc.mem_read(node + 4, 4))[0]
            uc.mem_write(lst + 4, struct.pack('<I', nxt))
            self._rec_write(lst + 4, 4, nxt)
            tail = struct.unpack('<I', uc.mem_read(lst + 8, 4))[0]
            if tail == node:
                uc.mem_write(lst + 8, struct.pack('<I', prv))
                self._rec_write(lst + 8, 4, prv)
            else:
                uc.mem_write(nxt + 4, struct.pack('<I', prv))
                self._rec_write(nxt + 4, 4, prv)
            cnt = (struct.unpack('<i', uc.mem_read(lst + 0xC, 4))[0] - 1) \
                & 0xFFFFFFFF
            uc.mem_write(lst + 0xC, struct.pack('<i', cnt))
            self._rec_write(lst + 0xC, 4, cnt)
            retval = struct.unpack('<I', uc.mem_read(node + 8, 4))[0]
        elif action == 'add_tail':
            # thiscall CObList::AddTail(void*) primitive, sibling of
            # 'remove_at'/'remove_head' above: append one node to the
            # list in ECX -- MFC's CObList::AddTail (exe 0x7FBE4E, whose
            # NewNode 0x7FB2C1 holds the m_nCount++) bump-allocates a
            # zeroed node {pNext +0, pPrev +4, data +8}, stores pNext=0,
            # pPrev=old tail, data=arg, then links the old tail's pNext
            # (or the head on an empty list), bumps the count and moves
            # the tail -- exactly the store order ours inlines
            # (CChitin::AddEngine ours 0x4a20a0: operator new(0xC), the
            # same zeroed ctor block, then the identical sequence
            # against the embedded CObList at +0x54), so the recorded
            # write streams line up address-for-address when the exe
            # calls the real helper while ours has no call at all.
            # Same node/list layout as 'remove_at'; returns NULL.
            lst = uc.reg_read(UC_X86_REG_ECX)
            elem = stack_args[0]
            node = self._bump(12)
            uc.mem_write(node, b'\0' * 12)
            self._rec_write_bytes(node, b'\0' * 12)
            self._rec_write(node, 4, 0)                # pNext = NULL
            self._rec_write(node + 4, 4, 0)            # pPrev = NULL
            uc.mem_write(node + 8, struct.pack('<I', elem))
            self._rec_write(node + 8, 4, elem)         # data = arg
            tail = struct.unpack('<I', uc.mem_read(lst + 8, 4))[0]
            uc.mem_write(node + 4, struct.pack('<I', tail))
            self._rec_write(node + 4, 4, tail)         # pPrev = old tail
            cnt = (struct.unpack('<i', uc.mem_read(lst + 0xC, 4))[0] + 1) \
                & 0xFFFFFFFF
            if tail:
                # non-empty: ours 0x4a20e2 pNext link, 0x4a20e4 count,
                # 0x4a20e8 tail
                uc.mem_write(tail, struct.pack('<I', node))
                self._rec_write(tail, 4, node)
                uc.mem_write(lst + 0xC, struct.pack('<I', cnt))
                self._rec_write(lst + 0xC, 4, cnt)
                uc.mem_write(lst + 8, struct.pack('<I', node))
                self._rec_write(lst + 8, 4, node)
            else:
                # empty: ours 0x4a20f0 count, 0x4a20f3 head, 0x4a20f6 tail
                uc.mem_write(lst + 0xC, struct.pack('<I', cnt))
                self._rec_write(lst + 0xC, 4, cnt)
                uc.mem_write(lst + 4, struct.pack('<I', node))
                self._rec_write(lst + 4, 4, node)
                uc.mem_write(lst + 8, struct.pack('<I', node))
                self._rec_write(lst + 8, 4, node)
            retval = 0
        elif action == 'free_node':
            # thiscall CList::FreeNode(void*) count primitive, sibling of
            # 'remove_at'/'remove_head' above: MFC's RemoveAt (0x7FB3E3) is
            # unlink-ONLY -- the m_nCount-- lives in the FreeNode it calls
            # (0x7FBE35: `dec DWORD PTR [ecx+0xc]` at 0x7FBE3E, ECX = the
            # list, reloaded from the RemoveAt caller's thiscall ECX and
            # never touched in between 0x7fb3d0..0x7fb411) -- while ours'
            # compat CList::RemoveAt decrements inline.  When a case keeps
            # the exe RemoveAt real and stubs only FreeNode, a plain 'free'
            # stub would therefore leave the exe machine unable to move the
            # count lane the ours machine moves for real (c554b70 s09: list
            # 3->2->1).  Record exactly that one store through ECX; the
            # free-list recycling (node pNext = old m_pNodeFree 0x7FBE3C,
            # m_pNodeFree = node 0x7FBE41) stays unrecorded on both sides
            # per the established rep-divergence scope -- same rationale as
            # 'remove_head''s unrecorded free-node recycling.  Returns 0.
            lst = uc.reg_read(UC_X86_REG_ECX)
            cnt = (struct.unpack('<i', uc.mem_read(lst + 0xC, 4))[0] - 1) \
                & 0xFFFFFFFF
            uc.mem_write(lst + 0xC, struct.pack('<i', cnt))
            self._rec_write(lst + 0xC, 4, cnt)
            retval = 0
        elif action == 'write_args':
            # e.g. SetRect(lprc, lprc+1..): store args[1:] as dwords through args[0]
            ptr = stack_args[0]
            for i, dw in enumerate(stack_args[1:5]):
                uc.mem_write(ptr + 4 * i, struct.pack('<I', dw & 0xFFFFFFFF))
                self._rec_write(ptr + 4 * i, 4, dw)
            retval = spec.get('ret', 1)
        elif action == 'intersect':
            # user32::IntersectRect(dest, src1, src2): dest = intersection
            # of the two caller rects (max of lefts/tops, min of
            # rights/bottoms), EAX = nonzero iff the result is non-empty.
            # Needed when a body gates per-glyph rects through GDI rect
            # calls the other side inlines (c793820 CVidFont::TextOut
            # 0x7939b1), so the dest fields must be recomputed per call
            # from the caller's own stack rects -- static rets_writes
            # cannot track the per-glyph coordinates.
            def _rc(i, j):
                return struct.unpack('<i', uc.mem_read(stack_args[i] + 4 * j, 4))[0]
            l = max(_rc(1, 0), _rc(2, 0))
            t = max(_rc(1, 1), _rc(2, 1))
            r = min(_rc(1, 2), _rc(2, 2))
            b = min(_rc(1, 3), _rc(2, 3))
            data = struct.pack('<4i', l, t, r, b)
            uc.mem_write(stack_args[0], data)
            self._rec_write_bytes(stack_args[0], data)
            retval = spec.get('ret', int(l < r and t < b))
        elif action == 'offset_rect':
            # user32::OffsetRect(rect, dx, dy): shift left/top by dx and
            # right/bottom by dy, EAX = nonzero.  Companion to the
            # 'intersect' action (c793820 precedent): a body feeds the
            # intersected clip through OffsetRect into UnionRect
            # (c4d3810 CUIPanel::InvalidateRect dirty-rect lane), so the
            # rect state must be recomputed per call or the final
            # m_rDirty comparison loses the feed-forward.
            def _rc4(i):
                return list(struct.unpack('<4i', uc.mem_read(stack_args[i], 16)))
            vals = _rc4(0)
            dx = struct.unpack('<i', struct.pack('<I', stack_args[1] & 0xFFFFFFFF))[0]
            dy = struct.unpack('<i', struct.pack('<I', stack_args[2] & 0xFFFFFFFF))[0]
            vals[0] += dx
            vals[1] += dy
            vals[2] += dx
            vals[3] += dy
            data = struct.pack('<4i', *vals)
            uc.mem_write(stack_args[0], data)
            self._rec_write_bytes(stack_args[0], data)
            retval = spec.get('ret', 1)
        elif action == 'union_rect':
            # user32::UnionRect(dest, src1, src2): Win32 semantics --
            # both empty -> dest = (0,0,0,0), EAX = 0; exactly one empty
            # -> dest = the other, EAX = 1; else the bounding box
            # (min/max per edge), EAX = 1.  c4d3810 merges the panel's
            # pre-existing dirty rect with the clipped invalid rect, so
            # the empty-source cases are load-bearing state, not just
            # return values.
            def _rc(i, j):
                return struct.unpack('<i', uc.mem_read(stack_args[i] + 4 * j, 4))[0]

            def _empty(i):
                r = [_rc(i, j) for j in range(4)]
                return r[0] >= r[2] or r[1] >= r[3]
            e1, e2 = _empty(1), _empty(2)
            if e1 and e2:
                data = struct.pack('<4i', 0, 0, 0, 0)
                ret = 0
            elif e1:
                data = struct.pack('<4i', *[_rc(2, j) for j in range(4)])
                ret = 1
            elif e2:
                data = struct.pack('<4i', *[_rc(1, j) for j in range(4)])
                ret = 1
            else:
                data = struct.pack('<4i', min(_rc(1, 0), _rc(2, 0)),
                                   min(_rc(1, 1), _rc(2, 1)),
                                   max(_rc(1, 2), _rc(2, 2)),
                                   max(_rc(1, 3), _rc(2, 3)))
                ret = 1
            uc.mem_write(stack_args[0], data)
            self._rec_write_bytes(stack_args[0], data)
            retval = spec.get('ret', ret)
        elif action == 'store_arg':
            # A FetchString-shaped callee that fills the caller's buffer
            # through a STACK-ARG pointer (c4269c0: exe thiscall
            # FetchString(strref, CString& out) -> out at k=1, strref at
            # sref=0; ours' static CString FetchString(unsigned) returns
            # through the hidden sret slot -> sret at k=0, strref at
            # sref=1).  The stored value comes from spec['vals'] keyed by
            # the strref arg (numerically identical on both sides:
            # 0x50ea/0x50eb/0x50ec = 20714/20715/20716), falling back to
            # spec['val'].  The retval is the pointer itself: ours' caller
            # re-pushes EAX as the operator= source, so the sret pointer
            # must survive in EAX.
            ptr = stack_args[spec.get('k', 0)] & 0xFFFFFFFF
            key = stack_args[spec.get('sref', 1)] & 0xFFFFFFFF
            val = spec.get('vals', {}).get(key,
                                           spec.get('val', 0)) & 0xFFFFFFFF
            uc.mem_write(ptr, struct.pack('<I', val))
            self._rec_write(ptr, 4, val)
            retval = ptr
        elif action == 'store_point':
            # A CPoint-returning callee whose two callers take the value
            # differently (c4765c0 exe: GetWorldCoordinates returns
            # &local and the caller reads [eax]; ours' MSVC2022 build
            # reads its own hidden-sret buffer).  Write the spec'd (x, y)
            # pair through stack_args[k] -- each side's own buffer -- and
            # hand back spec['ret'] if given (the exe reads [eax]), else
            # the pointer.
            ptr = stack_args[spec.get('k', 0)] & 0xFFFFFFFF
            data = struct.pack('<ii', spec.get('x', 0), spec.get('y', 0))
            uc.mem_write(ptr, data)
            self._rec_write_bytes(ptr, data)
            retval = spec.get('ret', ptr)
        elif action == 'read_buf':
            # A Read(buf, count) callee that deposits scripted file content:
            # each call pops the next bytes blob off spec['script'] and
            # writes it through stack_args[spec.get('k', 0)], truncated /
            # zero-padded to the caller's count arg (spec['cnt'], default
            # stack_args[1]).  No stock action can fill a Read buffer with
            # multi-byte content, and without it any chain that re-reads
            # what an earlier read wrote is undriveable (c7b6500
            # CFile::Read fills m_nNextFreeOffset and the 0x20C entry
            # struct the splice loop walks).  Both sides run the same
            # script in call order, so the deposits land identically; a
            # call-sequence divergence desyncs the queues and shows up as
            # a DIFF instead of hiding one.
            ptr = stack_args[spec.get('k', 0)] & 0xFFFFFFFF
            n = stack_args[spec.get('cnt', 1)] & 0xFFFFFFFF
            script = spec.get('script')
            blob = script.pop(0) if script else b''
            data = blob[:n].ljust(n, b'\0')
            uc.mem_write(ptr, data)
            self._rec_write_bytes(ptr, data)
            retval = spec.get('ret', 1)
        elif action == 'list_init':
            # A callee that returns an x86 std::list BY VALUE builds it
            # through the hidden sret slot (the caller's buffer, stack_args
            # [spec['slot']]).  The caller then iterates it as
            # `_Myhead->_Next == _Myhead` for end() and deletes the nodes,
            # so the buffer has to hold a self-referential head: a plain
            # ret leaves it zeroed (head = NULL, the loop faults) and a
            # planted literal can never equal the pointer the loop compares
            # against (0x4A5C50/0x56A730/0x4C21E0 all walk the list
            # GetSpellResrefEffects 0x586220 hands back this way).  This
            # action builds the structure the callee would have built: a
            # sentinel node whose _Next/_Prev point at itself plus one
            # linked node per planted value, written as the list object's
            # head/size dwords at the side's own offsets (the exe's VC6
            # std::list keeps _Myhead at +4 and the count at +8, ours'
            # MSVC2022 list _Myhead at +0 and _Mysize at +4 -- the case
            # supplies them like any other layout literal).
            #
            # The scaffolding nodes sit in the stack lane (LIST_SCRATCH,
            # far below the caller's frame), not in the block lane: the two
            # implementations tear a list down differently -- VC6 unlinks
            # and deletes, MSVC2022 also zeroes the sentinel's _Next -- so
            # the node bytes themselves are stdlib shape, not port
            # behaviour.  What the case compares is the value stream (the
            # planted pointers, which stay real blocks) and the callee's
            # arguments.
            sret = stack_args[spec.get('slot', 0)]
            vals = [v & 0xFFFFFFFF for v in spec.get('values') or ()]
            base = self._list_scratch = getattr(self, '_list_scratch',
                                                LIST_SCRATCH)
            need = 12 * (len(vals) + 1)
            self._list_scratch = base + need + 16
            sentinel = base
            nodes = [base + 12 * (i + 1) for i in range(len(vals))]
            uc.mem_write(base, b'\0' * need)
            for i, node in enumerate(nodes):
                nxt = nodes[i + 1] if i + 1 < len(nodes) else sentinel
                prv = nodes[i - 1] if i else sentinel
                uc.mem_write(node, struct.pack('<III', nxt, prv, vals[i]))
            uc.mem_write(sentinel, struct.pack('<III',
                                               nodes[0] if nodes else sentinel,
                                               nodes[-1] if nodes else sentinel,
                                               0))
            for off, val in ((spec['head_off'], sentinel),
                             (spec['size_off'], len(nodes))):
                uc.mem_write(sret + off, struct.pack('<I', val))
                self._rec_write(sret + off, 4, val)
        elif action == 'toupper':
            # CRT toupper(c): ASCII lower -> upper on the low byte.  Needed
            # because ours' name-normalize loops call the real _toupper
            # import (a plain 'ret 0' stub would corrupt every lookup key).
            c = stack_args[0] & 0xFF
            retval = (c - 0x20) if 0x61 <= c <= 0x7A else c
        elif action == 'point_key':
            # GetAtLong-style cell key: read the caller's CPoint at
            # stack_args[0] ({LONG x; LONG y}) and return (x<<16)|y so
            # each call is keyed by the CELL it names instead of by call
            # order.  Order-based 'rets' scripts feed both sides the same
            # value sequence and structurally cannot see a row-offset
            # divergence: c428ad0's cellkeyed-3rows set uses this to prove
            # the exe reads color cells (0,0),(0,1),(0,2) and then fills
            # subtitle rows from (0,3).. — i.e. it enters the fill loop at
            # y=3 (third color-loop increment 0x428cde/0x428cdf), same as
            # ours' CPoint pt(0, 3).  Read-only on the point; the compared
            # token is the return value itself.
            pt = stack_args[0]
            x, y = struct.unpack('<ii', bytes(uc.mem_read(pt, 8)))
            retval = ((x & 0xFFFF) << 16) | (y & 0xFFFF)
        elif action == 'store_this':
            # thiscall member planter: write spec['stores'] entries
            # (byte-offset, nbytes, value) through ECX (`this`).  For a
            # stubbed loader whose contract is "fill the caller's object"
            # (C2DArray::Load plants the m_nSizeX/m_nSizeY pair its
            # caller's inline GetHeight then reads for real), the store
            # must land in the receiver or the driven control flow dies.
            # The receiver lives in each side's own frame, so these
            # writes fall in the dropped 'stack' region on both sides;
            # honesty comes from the call list and the identical control
            # flow it drives.
            ecx = uc.reg_read(UC_X86_REG_ECX)
            for off, nb, val in spec.get('stores', []):
                uc.mem_write(ecx + off,
                             struct.pack('<I', val & 0xFFFFFFFF)[:nb])
                self._rec_write(ecx + off, nb, val)
            retval = spec.get('ret', 0)
        elif action in ('strlen', 'strchr', 'strrchr'):
            # CRT string scans over live emulated memory (strlen(s),
            # strchr(s, ch), strrchr(s, ch)): the compared token is the
            # byte content at the pointer, not the returned address --
            # each side's CRT hands back a pointer into its own buffer
            # and _norm can never make raw pointer tokens match, so the
            # scan must actually run over the emulated bytes (c5efb60:
            # exe in-image CRT vs ours ucrt strchr/strrchr imports both
            # landing on the same fetched text).
            if action == 'strlen':
                s = stack_args[0]
                n = 0
                while uc.mem_read(s + n, 1)[0]:
                    n += 1
                retval = n
            else:
                s = stack_args[0]
                ch = stack_args[1] & 0xFF
                retval = 0
                i = 0
                while True:
                    b = uc.mem_read(s + i, 1)[0]
                    if b == 0:
                        break
                    if b == ch:
                        retval = (s + i) & 0xFFFFFFFF
                        if action == 'strchr':
                            break
                    i += 1
        elif action == 'strstr':
            # CRT substring search over live emulated memory
            # (strstr(haystack, needle)): the returned in-buffer pointer is
            # consumed by the caller (CString::Find subtracts the base for
            # its int index) and never compared across sides -- each side's
            # CRT hands back a pointer into its own buffer -- so the scan
            # must actually run over the emulated bytes, like
            # strlen/strchr above (c4688a0: ours' CString::Find calls ucrt
            # strstr through the IAT while the exe's MFC Find CRT runs
            # in-image).
            hay = stack_args[0]
            ned = stack_args[1]
            retval = 0
            i = 0
            while uc.mem_read(hay + i, 1)[0]:
                j = 0
                while True:
                    nb = uc.mem_read(ned + j, 1)[0]
                    if not nb:
                        retval = (hay + i) & 0xFFFFFFFF
                        break
                    if uc.mem_read(hay + i + j, 1)[0] != nb:
                        break
                    j += 1
                if retval:
                    break
                i += 1
        elif action == 'strcmp':
            # CRT strcmp over live emulated memory (strcmp(a, b)): the
            # caller branches on the sign/zero of the result, so the
            # compare must actually run over the emulated bytes -- a
            # scripted constant would silently force every string
            # relation to "equal". Returns the canonical -1/0/1 of the
            # first differing unsigned byte pair, like
            # strlen/strstr above (c79d970: exe in-image CRT strcmp vs
            # ours' CStringCompare -> std::strcmp both comparing the
            # live font-name bytes).
            a = stack_args[0]
            b = stack_args[1]
            i = 0
            while True:
                ca = uc.mem_read(a + i, 1)[0]
                cb = uc.mem_read(b + i, 1)[0]
                if ca != cb:
                    retval = 0xFFFFFFFF if ca < cb else 1
                    break
                if ca == 0:
                    retval = 0
                    break
                i += 1
        elif action == 'stricmp':
            # Case-insensitive compare over live emulated memory: same
            # canonical -1/0/1 retvals as strcmp, but each byte folds A-Z
            # to lowercase before the compare, mirroring the exe's
            # CompareStrings fast path 0x7EF450-0x7EF496 (sub 0x20 on
            # 'A'..'Z' of BOTH operands; ours calls the same fold through
            # its stricmp import).
            a = stack_args[0]
            b = stack_args[1]
            i = 0
            while True:
                ca = uc.mem_read(a + i, 1)[0]
                cb = uc.mem_read(b + i, 1)[0]
                if 0x41 <= ca <= 0x5A:
                    ca += 0x20
                if 0x41 <= cb <= 0x5A:
                    cb += 0x20
                if ca != cb:
                    retval = 0xFFFFFFFF if ca < cb else 1
                    break
                if ca == 0:
                    retval = 0
                    break
                i += 1
        else:
            resp = spec.get('ret_by_ecx')
            if resp is not None:
                r = resp.get(uc.reg_read(UC_X86_REG_ECX), spec.get('default', {}))
            else:
                r = spec.get('default', {})
            retval = r.get('ret', 0)
            for slot, dwords in r.get('writes', []):
                ptr = stack_args[slot]
                for i, dw in enumerate(dwords):
                    # an item may be (value, nbytes): a sub-dword store,
                    # e.g. a short& out-param the exe writes with
                    # mov WORD PTR.  Recording the real size keeps the
                    # write-seq lanes honest about neighbouring stack
                    # bytes a DWORD store would clobber (in the exe an
                    # ESP-relative frame often packs locals tightly).
                    val, nb = dw if isinstance(dw, tuple) else (dw, 4)
                    uc.mem_write(ptr + 4 * i,
                                 struct.pack('<I', val & 0xFFFFFFFF)[:nb])
                    self._rec_write(ptr + 4 * i, nb, val)

        # spec['ret'] == 'ecx': hand back whatever ECX holds now -- for a
        # thiscall stub that is the caller's `this`, i.e. "ctor returns this".
        if spec.get('ret') == 'ecx':
            retval = uc.reg_read(UC_X86_REG_ECX)
        # spec['ret'] == 'ecx_deref': hand back the dword at [ECX] -- for a
        # CString helper called through a stack temp whose data pointer the
        # ctor stub planted ('init_cstr'), that is the temp's buffer.  One
        # caller building two strings through the same helper (sub_4D1220:
        # GetBuffer on "\validate\" then "\final\") needs a different
        # buffer per call site, and a scripted 'rets' sequence cannot
        # follow the branch that jumps straight to the second site.
        if spec.get('ret') == 'ecx_deref':
            retval = struct.unpack(
                '<I', uc.mem_read(uc.reg_read(UC_X86_REG_ECX), 4))[0]
        # spec['ret'] == 'arg0': hand back the first STACK argument -- the
        # VC6 sret slot of a by-value struct return (CAIObjectType::GetName's
        # CString result).  The caller derefs EAX immediately after the call
        # (`mov eax,[eax]; mov eax,[eax-8]`), so the stub must return the
        # slot the writes above filled.  _norm maps both sides' slots to
        # 'STACK*', so the recorded ret compares equal.
        if spec.get('ret') == 'arg0':
            retval = stack_args[0]
        # spec['rets'] = [v1, v2, ...]: scripted per-call return sequence
        # (exhausts to 0), e.g. a GetAbility(i) that must vary with i.
        seq = spec.get('rets')
        # spec['rets_writes'] = [[(slot, [dwords]), ...], ...]: per-call
        # writes consumed in lockstep with 'rets' (or, with no 'rets', with
        # their own call counter) and exhausting to none, e.g. two GetShare
        # call sites in one body whose out-params must receive different
        # objects.  A dwords item may be (value, nbytes) for a sub-dword
        # store, same as 'writes'.  Without 'rets' the spec's 'ret' still
        # supplies EAX -- that combination is how a VC6 sret stub (CString
        # operator+/Left, ret 'arg0') hands back the callee-written result
        # slot while the writes materialize the result string.
        wr = spec.get('rets_writes')
        if seq is not None or wr is not None:
            i = self._retseq.get(spec['hook_addr'], 0)
            if seq is not None:
                retval = seq[i] if i < len(seq) else 0
            self._retseq[spec['hook_addr']] = i + 1
            if wr is not None:
                for slot, dwords in (wr[i] if i < len(wr) else []):
                    ptr = stack_args[slot]
                    for j, dw in enumerate(dwords):
                        val, nb = dw if isinstance(dw, tuple) else (dw, 4)
                        uc.mem_write(ptr + 4 * j,
                                     struct.pack('<I', val & 0xFFFFFFFF)[:nb])
                        self._rec_write(ptr + 4 * j, nb, val)

        # spec['flips'] = [{'nth': N, 'addr': A, 'val': V}, ...]: side-effect
        # planter for driver loops.  On the call whose 1-based index reaches
        # nth (never before it), write V (default 1) as a BYTE at absolute
        # A and record it through _rec_write so the flip lands in the
        # compared write stream at its blk-relative lane on both sides.
        # Needed when a state byte the body only READS (an exit flag, a
        # session-open byte) must transition mid-run -- e.g. a stubbed
        # SleepEx flipping the caller's m_bExitMessageThread: nothing
        # inside a MessageThreadMain-shaped body ever writes it, so
        # without a planted transition every such loop is undrivable.
        for fi, flip in enumerate(spec.get('flips', ())):
            key = (spec['hook_addr'], fi)
            n = self._flagseq.get(key, 0) + 1
            self._flagseq[key] = n
            if n >= flip.get('nth', 1):
                fv = flip.get('val', 1)
                fa = flip['addr']
                uc.mem_write(fa, struct.pack('<B', fv & 0xFF))
                self._rec_write(fa, 1, fv)

        self.calls.append([spec['name'], self._rec_args(spec, raw), self._norm(retval),
                           spec.get('inline_ok', False)])
        uc.reg_write(UC_X86_REG_ESP, esp + 4 + spec.get('pop', 0))
        if spec.get('keep_eax'):
            # EAX-preserving stub (ours' /GS epilogue __security_check_
            # cookie runs AFTER `mov eax,<ret>` and the real helper never
            # touches EAX -- hand the caller's value straight through so
            # the return value survives the check).
            retval = uc.reg_read(UC_X86_REG_EAX)
        uc.reg_write(UC_X86_REG_EAX, retval & 0xFFFFFFFF)
        uc.reg_write(UC_X86_REG_EIP, retaddr)


# ---------------------------------------------------------------- diff engine

def final_state(m, writes=None):
    """Replay the write log onto the initial region snapshots."""
    snaps = [('this', m.this_init)] + [('arg:' + n, b) for n, b in m.block_init.items()] \
        + [('heap', m.heap_init)]
    writes = m.writes if writes is None else writes
    out = {}
    for name, init in snaps:
        buf = bytearray(init)
        for region, off, size, value in writes:
            if region != name:
                continue
            for i in range(size):
                if 0 <= off + i < len(buf):
                    buf[off + i] = (value >> (8 * i)) & 0xFF
        out[name] = bytes(buf)
    return out


def first_diffs(a, b, n=6):
    out = []
    for i in range(max(len(a), len(b))):
        x = a[i] if i < len(a) else None
        y = b[i] if i < len(b) else None
        if x != y:
            out.append((i, x, y))
            if len(out) >= n:
                break
    return out


def state_diff(sa, sb):
    diffs = []
    for k in sa:
        if sa[k] != sb[k]:
            offs = [i for i in range(len(sa[k])) if sa[k][i] != sb[k][i]][:8]
            diffs.append((k, offs))
    return diffs


# ---------------------------------------------------------------- string lane

# The exe's VC6 TString and our MSVC2022 std::string hold the same chars in
# different shapes, so a ctor that assigns a literal DIFFs on representation
# alone (0x573460: ptr 0x11001001 / capacity 31 against ptr 0x11001000 /
# _Myres 15, the same "ISto" first dword in both blocks).  A case names such
# members in CASE['strings']; the lane compares their CONTENT first, then
# takes the writes that only build the representation out of the write lists
# before anything else is compared.
#
# TString (src/TString.h) is a 16-byte object: head dword +0, char pointer
# m_pData +4, length m_nLen +8, capacity m_nRes +0xC.  The exe names it by
# the pointer -- 0x5734A7 `lea ebx,[ebp+0x4E2]`, 0x5734C5 `mov edi,[ebx+4]`
# -- so CASE['strings'] carries the m_pData offset and the lane covers the
# whole object around it (the ctor stores m_nLen and m_nRes as well, and
# PrepareAssign zero-stores all three).
# The chars sit in one heap block whose header size comes from ONE read of
# the exe's allocation, TString::Grow 0x44BE10: 0x44BE4B `lea eax,[esi+2]`
# (esi = the new capacity | 0x1F, 31 for a short literal) then 0x44BE5C
# `call 0x7FC95B` operator new[] -- `new char[nRes + 2]`: one refcount byte
# ahead of the chars, the NUL behind them.  A data pointer p is backed by
# [p - 1, p + nRes + 1).
#
# x86 std::string is 24 bytes: union {char buf[16]; char* ptr} +0, _Mysize
# +16, _Myres +20; the chars sit in buf while _Myres < 16, behind ptr once
# they outgrow it.
#
# When the member is NEITHER of those shapes, an entry may carry explicit
# 'orig_span'/'ours_span' (lo, hi) this-offsets to name exactly the
# representation-divergent region: 0x57E030's m_sVisualEffect is a 4-byte
# MFC CString on BOTH sides (compat/mfc_string.h: one m_pchData store each),
# and the default reaches would swallow our real neighbours (m_animation)
# while the exe's stay kept — an asymmetric drop the code did not make.
# Defaults keep the canonical reaches for every existing case.
#
# 'ours_shape': 'tstring' opts the OURS side of an entry into the TString
# reader and the 16-byte object reach: our engine strings are TStrings now
# (src/TString.h, CProjectileAreaExplosion since a18e52419) — same 16-byte
# shape as the exe, and the entry names the m_pData slot (member base+4)
# exactly like the exe entries, so the reach is (entry−4, entry+12) on both
# sides.  The default stays the 24-byte std::string for cases whose ours
# members are still std::string (entry = object base there, reach
# [entry, entry+24)).
TSTRING_HDR = 1              # refcount byte ahead of a TString's chars
STRING_MAX = 4096            # bound of the NUL scan


def _u32(m, addr):
    return struct.unpack('<I', m.uc.mem_read(addr, 4))[0]


def _cstring(m, ptr):
    """Bytes up to the NUL at ptr (bounded); None when unreadable or unterminated."""
    out = bytearray()
    while len(out) < STRING_MAX:
        n = min(64, STRING_MAX - len(out))
        try:
            chunk = bytes(m.uc.mem_read(ptr + len(out), n))
        except UcError:
            return None
        i = chunk.find(b'\0')
        if i >= 0:
            return bytes(out + chunk[:i])
        out += chunk
    return None


def _read_tstring(m, off, keep_refcount=False):
    """(chars, backing-block range | None) of the TString whose m_pData is at this+off.

    keep_refcount (CASE['strings'] entry key, add-only 2026-12-30): the block
    range starts AT the chars, so the refcount byte ahead of them (m_pData[-1])
    stays in the compared write lists and the final heap state.  Default False
    keeps the canonical reach: the byte leaves the lists with the chars, which
    hid every TString::Tidy(TRUE) release that only decrements it (0x56F1F0).
    """
    ptr, res = _u32(m, m.this_addr + off), _u32(m, m.this_addr + off + 8)
    if not ptr and not res:
        return b'', None          # zeroed object: nothing was ever assigned into it
    text = _cstring(m, ptr)
    if text is None:
        return None, None
    block = None
    if HEAP_LO <= ptr < HEAP_LO + HEAP_SZ:
        cap = res if res < HEAP_SZ else len(text)       # capacity clamps the block
        lo = ptr if keep_refcount else ptr - TSTRING_HDR
        block = (lo - HEAP_LO, ptr + cap + 1 - HEAP_LO)   # heap offsets
    return text, block


def _read_std_string(m, off):
    """(chars, backing-block range | None) of the std::string at this+off."""
    base = m.this_addr + off
    ptr, size, res = _u32(m, base), _u32(m, base + 16), _u32(m, base + 20)
    if size > 1 << 24:              # no engine string runs to 16 MiB: a wrong offset
        return None, None           # must not become a multi-gigabyte mem_read
    # _Myres < 16 is the inline rule, but a +0 word that names the scratch
    # heap is a heap block whatever _Myres says: measured on 0x573460, our
    # assign helper 0x4137FA stores _Mysize/_Myres = 15 for a 7-char literal
    # and still allocates new(0x10) and memcpys the chars into it (the base
    # ctor is stubbed there, so the string was never default-constructed and
    # grew from a zeroed capacity 0).
    heap_backed = res >= 16 or HEAP_LO <= ptr < HEAP_LO + HEAP_SZ
    try:
        text = bytes(m.uc.mem_read(ptr if heap_backed else base, size))
    except UcError:
        return None, None
    if not heap_backed:
        return text, None
    res = res if res < HEAP_SZ else size                # capacity clamps the block
    return text, (ptr - HEAP_LO, ptr + res + 1 - HEAP_LO)                # heap offsets


def run_case(name, build, inp, pe_o, pe_u, strict=False, verbose=False, field_map=None,
             norm_vptr=False, vptr_keep=None, returns=None, strings=None,
             image_watch=None):
    """field_map: {orig this-offset: ours this-offset} — reconcile known class-layout
    divergence between the VC6 original and our MSVC rebuild before comparing.
    norm_vptr: constructors of virtual classes store their own image's vtable
    pointer into the object; the two images can never agree on that value, so
    zero any own-image pointer written into `this` or into a heap allocation
    (a heap-constructed message's +0, e.g. FadeToColor's new CMessageFadeColor)
    — the comparison then asks "was a vptr stored, and at which offset", not
    "is it the same address".  vptr_keep: {'orig': [(off, size), ...],
    'ours': [...]} member ranges whose stores are plain data immediates — a
    merged MSVC store of two adjacent WORDs can produce a dword that merely
    lands inside the own image span (0x01000100) without being a pointer, and
    data there compares by value, so the zap must not touch those writes
    (0x52CCE0 m_strikeRange/m_preCheckRange); run.py coalesces touching
    ranges before matching, so a fused store spanning two named neighbours
    stays exempt too.
    returns — the return value is part of the verdict (fix 1): 'void' ignores
    EAX; 'u8'/'u16'/'u32' compare EAX masked to that width (BOOLEAN/BYTE
    returns leave garbage in the upper bytes); 'ptr' compares through the same
    region normalization the writes use, so equal heap/this-relative pointers
    are equal.  Each case takes its spec from the original's disassembly and
    our header's signature and cites both in its docstring.
    strings — the string lane: [{'orig': this-offset of the TString m_pData
    pointer, 'ours': this-offset of the std::string}, ...] (CASE['strings']).
    Each named member is decoded from its side's emulated memory after the
    run and compared by CONTENT; unequal content is a DIFF whatever else
    matches (one `string <orig>/<ours>: orig=b'..' ours=b'..'` line each).
    The writes that only build the representation -- the string object in
    `this` (the exe's 16-byte TString around m_pData, our 24-byte
    std::string) and the writes into its backing heap block -- leave the
    write lists before the write-seq / final-state comparison, raw offsets,
    ahead of field_map.  Everything else is compared as before: a non-string
    field that differs is still a DIFF, and so is a named member that one
    side stored into and the other never touched (the zeroed emu `this`
    decodes as the empty string exactly like a constructed one).
    image_watch -- the image-globals lane: [{'name', 'orig', 'ours', 'size'},
    ...] of per-side VAs into each image's data/BSS (run.py resolves the
    CASE['image'] specs; ours-side statics come from layout.our_data_symbols,
    the build PDB).  After the run each watched span is re-read from both
    emulators and compared BYTE-WISE; any mismatch is a DIFF whatever the
    other lanes said, and each watched name prints once.  This is the only
    way a function whose effects are image-global writes (Init layout
    adjusters, palette fiddles) can be compared at all: such writes stay in
    the write-seq with side-specific raw addresses (relocation + store
    shape), final_state never sees them (it replays this/arg/heap only), and
    stubs are no help -- the point IS the values.
    An entry may also carry explicit 'orig_span'/'ours_span' (lo, hi)
    this-offsets narrowing which of the member's representation writes
    count as representation for the drop filter -- for a member that is
    neither of the two canonical shapes (see the string-lane note at
    TSTRING_HDR)."""
    for s in strings or ():
        keys = set(s)
        # 'ours_shape' is a per-entry option (see TSTRING_HDR note above):
        # build() patches it in live for PDB-resolved ours offsets, and a
        # multi-set case re-validates on every set, so it must be accepted
        # here, not just consumed after build (single-set cases never hit
        # this because the patch lands after the first validation).
        shape_ok = s.get('ours_shape') in (None, 'tstring')
        spans_ok = all(
            isinstance(s.get(k), tuple) and len(s.get(k)) == 2
            and all(isinstance(x, int) for x in s.get(k))
            for k in ('orig_span', 'ours_span') if k in keys)
        if (not isinstance(s, dict)
                or not keys <= {'orig', 'ours', 'orig_span', 'ours_span', 'ours_shape',
                                'keep_refcount'}
                or not {'orig', 'ours'} <= keys
                or not all(isinstance(s[k], int) for k in ('orig', 'ours'))
                or not shape_ok
                or not spans_ok
                or not isinstance(s.get('keep_refcount', False), bool)):
            raise ValueError("run_case: strings entries must be {'orig': int, 'ours': int} "
                             'optionally with (lo, hi) this-offset spans '
                             "(this-offsets of the TString m_pData pointer and of the "
                             "std::string), ours_shape='tstring' and keep_refcount=bool, "
                             f'got {s!r}')
    print(f'--- {name} ---')
    mo, mu = build('orig', inp, pe_o), build('ours', inp, pe_u)
    mo.start()
    mu.start()
    for m, tag in ((mo, 'orig'), (mu, 'ours')):
        if m.error:
            print(f'  {tag}: ERROR {m.error} writes={len(m.writes)} calls={len(m.calls)}')
            if __import__('os').environ.get('EMU_DEBUG_CALLS'):
                print(f'  {tag} calls: {m.calls}')
            if m._trace:
                if m._trace_file:
                    with open(m._trace_file, 'w') as fh:
                        fh.write(' '.join(hex(p) for p in m._trace) + '\n')
                    print(f'  {tag} PCs -> {m._trace_file} '
                          f'({len(m._trace)} entries)')
                else:
                    print(f'  {tag} last PCs: '
                          + ' '.join(hex(p) for p in m._trace))
            return 'ERROR'

    if mo.terminated or mu.terminated:
        # noreturn callee (fix 3): the run ends at the call, so ret /
        # write-seq / final-state are past the endpoint.  Both sides
        # stopping at the same callee with equal args is EQUAL; one side
        # terminating and the other returning is DIFF.
        to, tu = mo.terminated, mu.terminated
        term_eq = (to is not None and tu is not None
                   and to[0] == tu[0] and to[1] == tu[1])
        fmt = lambda t: f'{t[0]}({", ".join(t[1])})' if t else '(returned)'
        print(f'  terminated: orig {fmt(to)}   ours {fmt(tu)}')
        print(f'  verdict: {"EQUAL" if term_eq else "DIFF"}   '
              f'writes orig={len(mo.writes)} ours={len(mu.writes)}   '
              f'calls {len(mo.calls)}/{len(mu.calls)}   icount {mo.icount}/{mu.icount}')
        return 'EQUAL' if term_eq else 'DIFF'

    if returns == 'ptr':
        ro, ru = mo._norm(mo.ret), mu._norm(mu.ret)
        ret_eq = ro == ru
    elif returns in ('u8', 'u16', 'u32'):
        mask = {'u8': 0xFF, 'u16': 0xFFFF, 'u32': 0xFFFFFFFF}[returns]
        ro, ru = mo.ret & mask, mu.ret & mask
        ret_eq = ro == ru
    elif returns == 'u64':
        # 8-byte POD struct return (VC edx:eax, e.g. CPoint): compare the
        # full edx:eax pair, high dword = EDX.
        from unicorn.x86_const import UC_X86_REG_EDX
        ro = (mo.uc.reg_read(UC_X86_REG_EDX) << 32) | mo.ret
        ru = (mu.uc.reg_read(UC_X86_REG_EDX) << 32) | mu.ret
        ret_eq = ro == ru
    elif returns == 'void':
        ro, ru = mo.ret, mu.ret
        ret_eq = True                              # EAX is not part of the contract
    else:
        raise ValueError(f"run_case: returns must be 'void'|'u8'|'u16'|'u32'|'ptr'|'u64', "
                         f'got {returns!r}')

    co_f = [c for c in mo.calls if not c[3]]
    cu_f = [c for c in mu.calls if not c[3]]
    inline_notes = sorted({c[0] for c in mo.calls + mu.calls if c[3]})
    calls_eq = co_f == cu_f

    # string lane: content first, then the writes that only build the
    # representation leave the lists (raw this-offsets, before field_map)
    def brief(text):
        r = repr(text)
        return r if len(r) <= 60 else r[:57] + '...'
    str_all, str_bad, str_lanes = [], [], {'orig': ([], []), 'ours': ([], [])}
    for s in strings or ():
        krc = bool(s.get('keep_refcount'))
        co_s, bo = _read_tstring(mo, s['orig'], krc)
        u_ts = s.get('ours_shape') == 'tstring'
        cu_s, bu = (_read_tstring(mu, s['ours'], krc) if u_ts
                    else _read_std_string(mu, s['ours']))
        line = (f"string {s['orig']:#x}/{s['ours']:#x}: orig={brief(co_s)} "
                f"ours={brief(cu_s)}")
        str_all.append(line)
        if co_s != cu_s:
            str_bad.append(line)
        # An all-zero object decodes as the empty string on BOTH sides, so
        # content alone cannot tell "constructed empty" from "never
        # constructed" (0x56FDC0: the lane names two default-constructed
        # members): a member that ONE side stored into and the other never
        # touched is a DIFF, whatever the content says.
        no_s = sum(1 for r, o, z, _v in mo.writes
                   if r == 'this' and o < s['orig'] + 12 and s['orig'] - 4 < o + z)
        # the reach is base-relative on both sides: an entry names the
        # m_pData slot (base+4) on the exe side, and a 'tstring' ours entry
        # names it too, so both reaches are (base, base+16) — 24-byte
        # std::string entries name the object base and reach [base, base+24)
        u_lo_s, u_hi_s = (s['ours'] - 4, s['ours'] + 12) if u_ts else \
                         (s['ours'], s['ours'] + 24)
        nu_s = sum(1 for r, o, z, _v in mu.writes
                   if r == 'this' and o < u_hi_s and u_lo_s < o + z)
        if (no_s == 0) != (nu_s == 0):
            str_bad.append(f"string {s['orig']:#x}/{s['ours']:#x}: stores into the object "
                           f'orig={no_s} ours={nu_s}')
        if co_s is not None:
            o_lo, o_hi = s.get('orig_span') or (s['orig'] - 4, s['orig'] + 12)  # the 16-byte object
            str_lanes['orig'][0].append((o_lo, o_hi))
            if bo:
                str_lanes['orig'][1].append(bo)
        if cu_s is not None:
            u_lo, u_hi = s.get('ours_span') or (u_lo_s, u_hi_s)
            str_lanes['ours'][0].append((u_lo, u_hi))
            if bu:
                str_lanes['ours'][1].append(bu)

    def keep(w):
        return True if strict else w[0] not in ('stack', 'tib')

    def drop_strings(m, w):
        """string lane: the named strings were already compared by content."""
        objs, blocks = str_lanes[m.side]
        r, o, s, _v = w
        if r == 'this' and any(lo <= o and o + s <= hi for lo, hi in objs):
            return False
        # overlap, not containment: the bump_new stub zeroes its block in whole
        # dwords and the log over-records up to 3 bytes past the block's end
        return not (r == 'heap' and any(o < hi and lo < o + s for lo, hi in blocks))

    wo = [w for w in mo.writes if keep(w) and drop_strings(mo, w)]
    wu = [w for w in mu.writes if keep(w) and drop_strings(mu, w)]
    if norm_vptr:
        def zap(m, w):
            r, o, s, v = w
            if r in ('this', 'heap') and m.pe.image_base <= v < m.pe.image_base + m.pe.span:
                keep = (vptr_keep or {}).get(m.side)
                if keep and any(ko <= o and o + s <= ko + ks for ko, ks in keep):
                    return w                       # plain data, compares by value
                return (r, o, s, 0)
            return w
        wo = [zap(mo, w) for w in wo]
        wu = [zap(mu, w) for w in wu]
    if field_map:
        wo = [(r, field_map.get(o, o) if r == 'this' else o, s, v) for r, o, s, v in wo]
    seq_eq = wo == wu

    so, su = final_state(mo, wo), final_state(mu, wu)
    sd = state_diff(so, su)
    if field_map and not sd and calls_eq and ret_eq:
        verdict = 'EQUAL(layout)' if seq_eq else 'EQUAL(state,layout)'
    else:
        verdict = ('EQUAL' if seq_eq else 'EQUAL(state)') if (not sd and calls_eq and ret_eq) else 'DIFF'
    if str_bad:
        verdict = 'DIFF'

    img_bad = []
    if image_watch:
        for w in image_watch:
            vo = bytes(mo.uc.mem_read(w['orig'], w['size']))
            vu = bytes(mu.uc.mem_read(w['ours'], w['size']))
            mask = w.get('mask') or ()
            diff = [i for i in range(w['size']) if vo[i] != vu[i]]
            bad = [i for i in diff if i not in mask]
            if bad:
                img_bad.append(f'image {w["name"]}: orig={vo.hex()} '
                               f'ours={vu.hex()}')
                verdict = 'DIFF'
            else:
                note = ''
                if diff:
                    note = (f' (kept-divergence mask: offsets {diff}'
                            f' orig={[vo[i] for i in diff]}'
                            f' ours={[vu[i] for i in diff]})')
                img_bad.append(f'image {w["name"]}: {vo.hex()} == '
                               f'{vu.hex()}{note}')

    print(f'  verdict: {verdict}   writes orig={len(mo.writes)} ours={len(mu.writes)} '
          f'(kept {len(wo)}/{len(wu)}{" strict" if strict else ""})   '
          f'calls {len(co_f)}/{len(cu_f)}   icount {mo.icount}/{mu.icount}')
    # one merged pass: string/image lane lines print when bad (or verbose);
    # each watched image name prints exactly once either way
    for line in str_all + img_bad + [b for b in str_bad if b not in str_all]:
        if line in str_bad or line in img_bad or verbose:
            print(f'  {line}')
    if not ret_eq:
        print(f'  ret orig={ro} ours={ru} (ptr)' if returns == 'ptr'
              else f'  ret orig=0x{ro:08x} ours=0x{ru:08x} ({returns})')
    if inline_notes:
        print(f'  inline-ok one-sided (ignored): {inline_notes}')
    if not calls_eq:
        print('  call diff (first 6):')
        for i, x, y in first_diffs(co_f, cu_f):
            print(f'    [{i}] orig {x}')
            print(f'        ours {y}')
    if not seq_eq:
        print('  write-seq diff (first 6):')
        for i, x, y in first_diffs(wo, wu):
            print(f'    [{i}] orig {x}')
            print(f'        ours {y}')
    if sd:
        print('  final-state diff:')
        for k, offs in sd:
            print(f'    {k}: differing bytes at {["0x%x" % o for o in offs]}')
            print(f'      orig bytes: {bytes(final_state(mo, wo)[k][o] for o in offs).hex()}')
            print(f'      ours bytes: {bytes(final_state(mu, wu)[k][o] for o in offs).hex()}')
            print(f'      orig writes({k}): {[w for w in mo.writes if w[0] == k][:12]}')
            print(f'      ours writes({k}): {[w for w in mu.writes if w[0] == k][:12]}')
    if returns == 'u64':
        print(f'  ret: orig=0x{ro:016x} ours=0x{ru:016x} ({returns}'
              f'{"" if ret_eq else ", mismatch"})')
    else:
        print(f'  ret: orig=0x{mo.ret:08x} ours=0x{mu.ret:08x} ({returns}'
              f'{"" if ret_eq else ", mismatch"})')
    if verbose:
        print('  orig calls:')
        for c in mo.calls:
            print('   ', c)
        print('  ours calls:')
        for c in mu.calls:
            print('   ', c)
        print('  orig writes (kept):')
        for w in wo:
            print('   ', w)
        print('  ours writes (kept):')
        for w in wu:
            print('   ', w)
    return verdict
