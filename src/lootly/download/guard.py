import asyncio
import ipaddress
import socket

from lootly.links import host_of


async def is_public_url(url: str) -> bool:
    host = host_of(url)
    if not host:
        return False
    try:
        addresses = await asyncio.get_running_loop().getaddrinfo(host, None)
    except socket.gaierror:
        return False
    return all(_is_public_address(address[4][0]) for address in addresses)


def _is_public_address(address: str) -> bool:
    return ipaddress.ip_address(address.split("%", maxsplit=1)[0]).is_global
