"""Private object access relative to pinned, non-symlink directory descriptors."""

import os
import stat
from contextlib import contextmanager
from uuid import UUID


class PrivateFiles:
    def __init__(self, root):
        self.root = root

    def path(self, tenant, key):
        return self.root / str(UUID(str(tenant))) / str(UUID(str(key)))

    @contextmanager
    def directory(self, tenant, create=False):
        name = str(UUID(str(tenant)))
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        if create:
            self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        root = os.open(self.root, flags)
        try:
            if create:
                try:
                    os.mkdir(name, mode=0o700, dir_fd=root)
                except FileExistsError:
                    pass
            directory = os.open(name, flags, dir_fd=root)
            try:
                yield root, directory
            finally:
                os.close(directory)
        finally:
            os.close(root)

    @contextmanager
    def reader(self, tenant, key):
        name = str(UUID(str(key)))
        with self.directory(tenant) as (_, directory):
            fd = os.open(
                name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=directory
            )
            try:
                if not stat.S_ISREG(os.fstat(fd).st_mode):
                    raise OSError("Private object is not a regular file")
                with os.fdopen(fd, "rb", closefd=False) as stream:
                    yield stream
            finally:
                os.close(fd)

    def put(self, tenant, key, data):
        name = str(UUID(str(key)))
        with self.directory(tenant, create=True) as (root, directory):
            fd = os.open(
                name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600, dir_fd=directory
            )
            try:
                with os.fdopen(fd, "wb") as file:
                    file.write(data)
                    file.flush()
                    os.fsync(file.fileno())
                os.fsync(directory)
                os.fsync(root)
            except OSError:
                os.unlink(name, dir_fd=directory)
                raise
