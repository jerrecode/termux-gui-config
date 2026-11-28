"""Standalone bounded PNG framing validator."""
import struct
import zlib
MAX_OUTPUT = 256 * 1024
class ThumbnailError(ValueError):
    pass

def validate_png(data, size):
    """Verify bounded PNG framing, CRCs, dimensions and terminal IEND."""
    if not isinstance(data, bytes) or not 45 <= len(data) <= MAX_OUTPUT or not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ThumbnailError("invalid or oversized PNG")
    pos, seen_idat, dimensions = 8, False, None
    while pos + 12 <= len(data):
        length = int.from_bytes(data[pos:pos+4], "big")
        end = pos + 12 + length
        if end > len(data):
            break
        tag = data[pos+4:pos+8]
        chunk = data[pos+8:end-4]
        if zlib.crc32(data[pos+4:end-4]) != int.from_bytes(data[end-4:end], "big"):
            raise ThumbnailError("PNG checksum mismatch")
        if pos == 8:
            if tag != b"IHDR" or length != 13:
                raise ThumbnailError("missing PNG header")
            w, h = struct.unpack(">II", chunk[:8])
            if not 1 <= w <= size or not 1 <= h <= size:
                raise ThumbnailError("PNG dimensions exceed request")
            dimensions = (w, h)
        elif tag == b"IHDR":
            raise ThumbnailError("duplicate PNG header")
        elif tag == b"IDAT":
            seen_idat = True
        elif tag == b"IEND":
            if length == 0 and end == len(data) and seen_idat and dimensions:
                return dimensions
            break
        pos = end
    raise ThumbnailError("incomplete PNG")

