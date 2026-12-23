# SPDX-License-Identifier: Apache-2.0
"""Minecraft-verdener av åpne norske kartdata."""

import os

# numpy velger regnemåte etter hvilke instruksjoner prosessoren har, og siste desimal blir ulik. Da får to maskiner noen få
# ulike blokker av de samme dataene. Må settes før numpy lastes. Målingene står i docs/kilder.md.
os.environ.setdefault("NPY_DISABLE_CPU_FEATURES", "X86_V3 X86_V4 AVX512_ICL AVX512_SPR")
