"""Append a Linux seccomp filter before importing any application dependency."""

import ctypes as ct
import errno
import os
import socket
from pathlib import Path


def check(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def status(pid="self"):
    return dict(
        line.split(":\t", 1)
        for line in Path(f"/proc/{pid}/status").read_text().splitlines()
        if ":\t" in line
    )


class Compare(ct.Structure):
    _fields_ = [
        ("arg", ct.c_uint),
        ("op", ct.c_int),
        ("first", ct.c_uint64),
        ("second", ct.c_uint64),
    ]


def restrict(*, application):
    # libseccomp from the pinned Debian base. Retain Docker's default filter.
    check(
        len(list(Path("/proc/self/task").iterdir())) == 1, "filter must precede threads"
    )
    lib = ct.CDLL("libseccomp.so.2")
    lib.seccomp_init.restype = ct.c_void_p
    lib.seccomp_rule_add_array.argtypes = [
        ct.c_void_p,
        ct.c_uint32,
        ct.c_int,
        ct.c_uint,
        ct.POINTER(Compare),
    ]
    ctx = ct.c_void_p(lib.seccomp_init(0x7FFF0000))  # SCMP_ACT_ALLOW
    check(ctx.value, "seccomp init")
    before = int(status()["Seccomp_filters"])

    def deny(name, cmp=None):
        nr = lib.seccomp_syscall_resolve_name(name.encode("ascii"))
        check(nr >= 0, "unknown syscall")
        rc = lib.seccomp_rule_add_array(
            ctx,
            0x00050000 | errno.EPERM,
            nr,
            int(cmp is not None),
            ct.byref(cmp) if cmp is not None else None,
        )
        check(rc == 0, "seccomp rule")

    try:
        # SCMP_CMP_NE. asyncio uses socketpair, not Internet datagrams.
        deny("socket", Compare(0, 1, socket.AF_INET, 0))
        for kind in set(range(16)) - {socket.SOCK_STREAM}:
            deny("socket", Compare(1, 7, 15, kind))  # SCMP_CMP_MASKED_EQ
        deny("socketpair", Compare(0, 1, socket.AF_UNIX, 0))
        deny("sendto", Compare(4, 1, 0, 0))
        for name in (
            "io_uring_setup",
            "io_uring_enter",
            "io_uring_register",
            "sendmsg",
            "sendmmsg",
            "ptrace",
            "process_vm_writev",
            "pidfd_getfd",
        ):
            deny(name)
        if application:
            deny("connect")
        check(lib.seccomp_load(ctx) == 0, "seccomp load")
    finally:
        lib.seccomp_release(ctx)
    after = status()
    check(
        after["NoNewPrivs"] == "1" and int(after["Seccomp_filters"]) > before,
        "filter not active",
    )
    for family, kind in [
        (socket.AF_INET, socket.SOCK_DGRAM),
        (socket.AF_INET6, socket.SOCK_STREAM),
    ]:
        try:
            with socket.socket(family, kind):
                raise RuntimeError("unexpected socket")
        except PermissionError as e:
            check(e.errno == errno.EPERM, "wrong denial")
    if application:
        with socket.socket() as probe:
            check(probe.connect_ex(("127.0.0.1", 8501)) == errno.EPERM, "outbound TCP")
    os.umask(0o077)
