"""Minimal reader for the MSF 7.00 container used by PDB files.

Only what is needed to pull streams out of a PDB: the superblock, the
stream directory and per-stream block lists. Written from the public
format description (LLVM "The MSF File Format" documentation).
"""
import struct

MAGIC = b"Microsoft C/C++ MSF 7.00\r\n\x1aDS\x00\x00\x00"


class MsfError(Exception):
    pass


class MsfFile:
    def __init__(self, data: bytes):
        if not data.startswith(MAGIC):
            raise MsfError("not an MSF 7.00 (PDB) file")
        self.data = data
        (self.block_size, _fpm, self.num_blocks, dir_bytes, _unk,
         block_map_addr) = struct.unpack_from("<6I", data, len(MAGIC))
        if self.block_size not in (512, 1024, 2048, 4096, 8192, 16384, 32768):
            raise MsfError("bad block size %d" % self.block_size)
        n_dir_blocks = -(-dir_bytes // self.block_size)
        dir_block_idx = struct.unpack_from(
            "<%dI" % n_dir_blocks, data, block_map_addr * self.block_size)
        directory = b"".join(self._block(i) for i in dir_block_idx)[:dir_bytes]
        (n_streams,) = struct.unpack_from("<I", directory, 0)
        sizes = struct.unpack_from("<%dI" % n_streams, directory, 4)
        pos = 4 + 4 * n_streams
        self.streams = []
        for size in sizes:
            if size == 0xFFFFFFFF:
                self.streams.append(None)
                continue
            n = -(-size // self.block_size)
            blocks = struct.unpack_from("<%dI" % n, directory, pos)
            pos += 4 * n
            self.streams.append((size, blocks))

    def _block(self, idx: int) -> bytes:
        off = idx * self.block_size
        return self.data[off:off + self.block_size]

    def stream(self, index: int) -> bytes:
        if index >= len(self.streams) or self.streams[index] is None:
            return b""
        size, blocks = self.streams[index]
        return b"".join(self._block(b) for b in blocks)[:size]


def pdb_info(msf: MsfFile):
    """Return (version, signature, age, guid_hex) from the PDB info stream (1)."""
    s = msf.stream(1)
    version, signature, age = struct.unpack_from("<3I", s, 0)
    guid = s[12:28]
    d1, d2, d3 = struct.unpack_from("<IHH", guid, 0)
    guid_str = "%08X%04X%04X%s" % (d1, d2, d3, guid[8:].hex().upper())
    return version, signature, age, guid_str
