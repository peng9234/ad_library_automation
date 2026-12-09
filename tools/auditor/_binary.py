"""Bounds-checked primitives shared by the two OLE2 readers."""

import re
import struct
from collections import Counter

import olefile


class LibraryFormatError(ValueError):
    pass


class Reader:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0

    def __bool__(self):
        return self.pos < len(self.data)

    def take(self, size):
        end = self.pos + size
        if end > len(self.data) or size < 0:
            raise LibraryFormatError(f"truncated binary field at offset {self.pos} (size {size})")
        result = self.data[self.pos:end]
        self.pos = end
        return result

    def integer(self, fmt="I"):
        return struct.unpack("<" + fmt, self.take(struct.calcsize("<" + fmt)))[0]

    def block(self):
        return self.take(self.integer())

    def string(self):
        return decode(self.take(self.integer("B")))

    def end(self):
        if self:
            raise LibraryFormatError(f"unexpected data at offset {self.pos}")


def decode(data):
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="surrogateescape")


def properties(data):
    fields = {}
    wide = {}
    # AD23 writes UTF-8 values and ANSI fallbacks as separate pipe-delimited byte fields.
    for field in data.rstrip(b"\0\r\n").split(b"|"):
        key, equal, value = field.partition(b"=")
        if not equal:
            continue
        if key.upper().startswith(b"%UTF8%"):
            wide[decode(key[6:]).upper()] = value.decode("utf-8")
        else:
            fields[decode(key).upper()] = decode(value)
    return fields | wide


def flag(text):
    return text.upper() in {"T", "TRUE", "1"}


def stream(ole, path):
    with ole.openstream(path) as handle:
        data = handle.read()
    if len(data) != ole.get_size(path):
        raise LibraryFormatError(f"truncated OLE stream: {path}")
    return data


def stream_count(ole, path):
    return struct.unpack("<I", stream(ole, path))[0]


def storage_key(name):
    return re.sub(r'[\\/:!*?"<>|]', "_", name)[:31]


def key_mapping(ole):
    if not ole.exists("SectionKeys"):
        return {}
    reader = Reader(stream(ole, "SectionKeys"))
    result = {}
    for _ in range(reader.integer()):
        fields = []
        for _ in range(2):
            word = Reader(reader.block())
            fields.append(word.string())
            word.end()
        name, key = fields
        if name in result or not name or not key:
            raise LibraryFormatError("invalid duplicate SectionKeys entry")
        result[name] = key
    reader.end()
    return result


def index_issues(ole, names, sections, *, reserved=()):
    roots = {path[0] for path in ole.listdir(streams=False, storages=True) if len(path) == 1}
    mapped = {sections.get(name, storage_key(name)).casefold() for name in names}
    dup = sorted(name for name, count in Counter(n.casefold() for n in names).items() if count > 1)
    orphan = sorted(name for name in roots if name.casefold() not in mapped | set(reserved)
                    and not name.startswith("\x01"))
    missing = sorted(mapped - {root.casefold() for root in roots})
    issues = [f"duplicate entry: {name}" for name in dup]
    issues.extend(f"orphan SectionKeys entry: {name}" for name in sorted(sections.keys() - set(names)))
    issues.extend(f"empty indexed name: {i}" for i, name in enumerate(names) if not name.strip())
    issues.extend(f"orphan storage: {name}" for name in orphan)
    issues.extend(f"missing storage: {name}" for name in missing)
    if len(mapped) != len(set(names)):
        issues.append("multiple entries resolve to the same storage")
    issues.extend(f"OLE: {issue}" for _, issue in ole.parsing_issues)
    return dup, orphan, issues


def open_library(path):
    return olefile.OleFileIO(path, raise_defects=olefile.DEFECT_INCORRECT)
