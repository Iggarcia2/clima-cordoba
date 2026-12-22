"""File-like object that reads a remote file over HTTP Range requests, with a block cache.

Lets h5py read a single grid point from a large netCDF4 file without downloading it whole.
"""
import io
import os
import ssl
import urllib.request

BLOCK = 256 * 1024


def _ctx():
    cafile = os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE")
    return ssl.create_default_context(cafile=cafile) if cafile else ssl.create_default_context()


class RangeFile(io.RawIOBase):
    def __init__(self, url, size=None, timeout=60):
        self.url = url
        self.timeout = timeout
        self.ctx = _ctx()
        self.pos = 0
        self.cache = {}
        self.bytes_fetched = 0
        if size is None:
            req = urllib.request.Request(url, method="HEAD")
            with urllib.request.urlopen(req, timeout=timeout, context=self.ctx) as r:
                size = int(r.headers["Content-Length"])
        self.size = size

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        if whence == 0:
            self.pos = offset
        elif whence == 1:
            self.pos += offset
        else:
            self.pos = self.size + offset
        return self.pos

    def _fetch(self, first, last):
        start = first * BLOCK
        end = min((last + 1) * BLOCK, self.size) - 1
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={start}-{end}"})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout, context=self.ctx) as r:
                    data = r.read()
                break
            except Exception:
                if attempt == 3:
                    raise
        self.bytes_fetched += len(data)
        for b in range(first, last + 1):
            off = (b - first) * BLOCK
            self.cache[b] = data[off:off + BLOCK]

    def readinto(self, buf):
        n = len(buf)
        if self.pos >= self.size or n == 0:
            return 0
        n = min(n, self.size - self.pos)
        first, last = self.pos // BLOCK, (self.pos + n - 1) // BLOCK
        missing = [b for b in range(first, last + 1) if b not in self.cache]
        if missing:
            self._fetch(missing[0], missing[-1])
        out = b"".join(self.cache[b] for b in range(first, last + 1))
        off = self.pos - first * BLOCK
        buf[:n] = out[off:off + n]
        self.pos += n
        return n
