# SPDX-License-Identifier: Apache-2.0
"""Sperrer nettet i testene. Et forsøk på å koble til noe er en feil i testen, ikke en grunn til å vente på svar."""

import os
import socket

LOKAL = "127.0.0.1"


class Sperret(RuntimeError):
    pass


def sperr():
    """Stopper alle tilkoblinger ut av denne maskinen. Prøvetjeneren på 127.0.0.1 kan brukes. Gir en funksjon som åpner igjen.

    En mellomtjener på maskinen ville sluppet alt gjennom, så den går testene utenom."""
    ekte = socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo

    def connect(self, adr):
        if self.family == getattr(socket, "AF_UNIX", None) or adr[0] == LOKAL:
            return ekte[0](self, adr)
        raise Sperret(f"Testen prøvde å bruke nettet: {adr}")

    def oppslag(vert, *a, **k):
        if vert == LOKAL:
            return ekte[2](vert, *a, **k)
        raise Sperret(f"Testen prøvde å slå opp {vert}")

    socket.socket.connect = connect
    socket.socket.connect_ex = connect
    socket.getaddrinfo = oppslag
    utenom = os.environ.get("no_proxy")
    os.environ["no_proxy"] = "*"

    def aapne():
        socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo = ekte
        os.environ.pop("no_proxy") if utenom is None else os.environ.update(no_proxy=utenom)

    return aapne
