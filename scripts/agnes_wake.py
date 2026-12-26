"""Radxa: optional, nonblocking PCM copy to the local SSH relay."""
import os
import socket


def start(model=None):
    path = f'/run/user/{os.getuid()}/agnes-pcm.sock'
    out = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    out.setblocking(False)

    def feed(data):
        try:
            out.sendto(data, path)
        except OSError:
            # A slow or absent Mac must never block local command detection.
            pass
    return feed
