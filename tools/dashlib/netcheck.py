"""closed: prove the unit's debugging port refuses connections. One host, one port, never a scan."""
import ipaddress
import re
import socket

from .errors import USAGE, DashError

DEFAULT_PORT = 5555
HOSTNAME = re.compile(r"^(?=.*[A-Za-z])[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*$")


def check_host(host):
    try:
        ipaddress.ip_address(host)
        return host
    except ValueError:
        pass
    if HOSTNAME.match(host):
        return host
    raise DashError(USAGE, "closed takes one address, such as 192.0.2.10, not %r. It never scans." % host)


def check_port(text):
    try:
        port = int(text)
    except (TypeError, ValueError):
        port = 0
    if not 1 <= port <= 65535:
        raise DashError(USAGE, "The port must be a number from 1 to 65535, not %r." % text)
    return port


def closed(host, port=DEFAULT_PORT, timeout=5.0, connect=socket.create_connection):
    """(exit code, message): 0 refused, 1 open, 2 nothing answered."""
    where = "port %d on %s" % (port, host)
    try:
        conn = connect((host, port), timeout)
    except ConnectionRefusedError:
        return 0, "Closed: %s refuses connections. Debugging over the network is off." % where
    except (socket.timeout, OSError):
        return 2, (
            "Nothing answered at %s. Check the unit is on and on the same network; this does not "
            "prove the port is closed." % where
        )
    conn.close()
    return 1, (
        "Open: %s accepts connections. Switch off Wireless debugging, ADB over network and USB "
        "debugging in the unit's Developer options, then check again." % where
    )
