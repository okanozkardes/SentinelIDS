"""Fixed transport for the unmodified loopback-only Streamlit profile."""

import asyncio
import ipaddress
import os
import signal
import socket
import sys
from pathlib import Path

from guard import check, restrict, status

HOST = "127.0.0.1"
PORT = 8501
UI = "src/sentinelids/app/ui.py"
OPTIONS = [
    "--server.address=127.0.0.1",
    "--server.port=8501",
    "--browser.serverAddress=127.0.0.1",
    "--server.allowedHosts=127.0.0.1",
    "--server.headless=true",
    "--server.enableCORS=true",
    "--server.enableXsrfProtection=true",
    "--server.maxUploadSize=64",
    "--browser.gatherUsageStats=false",
    "--client.showErrorDetails=none",
    "--client.showErrorLinks=false",
    "--client.disableDataExport=true",
    "--server.disconnectedSessionTTL=60",
    "--server.fileWatcherType=none",
    "--server.enableAgentApi=false",
    "--server.enableStaticServing=false",
    "--runner.fastReruns=false",
    "--client.toolbarMode=minimal",
]


def identity():
    s = status()
    check(os.getuid() == os.geteuid() == os.getgid() == os.getegid() == 10001, "user")
    check(
        s["NoNewPrivs"] == "1"
        and s["Seccomp"] == "2"
        and all(int(s[k], 16) == 0 for k in ("CapEff", "CapBnd", "CapPrm", "CapAmb")),
        "privileges",
    )
    check(os.statvfs("/").f_flag & os.ST_RDONLY, "root writable")
    t = Path("/tmp").stat()
    check(
        t.st_uid == t.st_gid == 10001 and t.st_mode & 0o7777 == 0o700,
        "temporary directory",
    )
    check(sys.version_info[:3] == (3, 12, 16) and not sys.flags.optimize, "interpreter")


def loopback_only(event, args):
    # Additional policy for the trusted Python transport. The child has
    # its own kernel-level blanket denial of outbound connect.
    if event == "socket.connect":
        check(args[1] == (HOST, PORT), "unexpected transport destination")


def transport_policy():
    restrict(application=False)
    sys.addaudithook(loopback_only)
    with socket.socket() as probe:
        try:
            probe.connect_ex((HOST, 1))
        except RuntimeError as error:
            check(str(error) == "unexpected transport destination", "unexpected denial")
        else:
            raise RuntimeError("transport restriction inactive")


def application():
    restrict(application=True)
    sys.argv = ["streamlit", "run", UI, *OPTIONS]
    from streamlit.web.cli import main

    main()


def interface():
    # Numeric address from Docker's hosts file only. No resolver or destination input.
    names = [line.split() for line in Path("/etc/hosts").read_text().splitlines()]
    addresses = {row[0] for row in names if socket.gethostname() in row[1:]}
    check(len(addresses) == 1, "expected one interface")
    ip = ipaddress.IPv4Address(addresses.pop())
    check(
        ip.is_private and not (ip.is_loopback or ip.is_link_local or ip.is_unspecified),
        "bridge",
    )
    return str(ip)


async def pump(reader, writer):
    while data := await asyncio.wait_for(reader.read(32768), timeout=1800):
        writer.write(data)
        await asyncio.wait_for(writer.drain(), timeout=30)


class Transport:
    """Bounded, byte-transparent TCP forwarding. No HTTP, file or URL handling."""

    active = 0

    async def accept(self, reader, writer):
        if self.active >= 32:
            writer.close()
            return
        self.active += 1
        upstream = None
        tasks = []
        try:
            source, upstream = await asyncio.wait_for(
                asyncio.open_connection(HOST, PORT, family=socket.AF_INET), timeout=3
            )
            tasks = [
                asyncio.create_task(pump(reader, upstream)),
                asyncio.create_task(pump(source, writer)),
            ]
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        except OSError:
            pass
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            for stream in (writer, upstream):
                if stream:
                    stream.close()
            self.active -= 1


async def supervise(ip):
    done = asyncio.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(sig, done.set)
    child = await asyncio.create_subprocess_exec(sys.executable, __file__, "ui")
    waiter = asyncio.create_task(child.wait())
    stop = asyncio.create_task(done.wait())
    try:
        async with await asyncio.start_server(
            Transport().accept, ip, PORT, family=socket.AF_INET, backlog=32
        ):
            await asyncio.wait([waiter, stop], return_when=asyncio.FIRST_COMPLETED)
            check(stop.done(), "UI exited")
    finally:
        stop.cancel()
        if child.returncode is None:
            child.terminate()
            try:
                await asyncio.wait_for(child.wait(), 8)
            except TimeoutError:
                child.kill()
                await child.wait()
                raise
        check(child.returncode in (0, -signal.SIGTERM), "child failed")


if __name__ == "__main__":
    identity()
    if sys.argv[1:] == ["ui"]:
        application()
    else:
        check(len(sys.argv) == 1, "unexpected arguments")
        ip = interface()
        transport_policy()
        asyncio.run(supervise(ip))
