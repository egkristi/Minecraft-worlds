# SPDX-License-Identifier: Apache-2.0
"""Versjonen verdenene lages for. Verdiene står i configuration.yaml."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Versjon:
    navn: str  # for eksempel 1.21.1
    data: int  # tallet Minecraft bruker i filene
    datapakke: int  # pack_format for datapakker
    bunn_y: int  # laveste blokk i en vanlig verden
    topp_y: int  # første y over byggehøyden
