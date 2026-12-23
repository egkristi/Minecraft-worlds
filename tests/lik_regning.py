"""Får numpy til å regne likt på alle prosessorer. Må importeres før numpy.

numpy velger regnemåte etter hvilke instruksjoner prosessoren har, og siste desimal blir ulik. Målt 23. desember 2026: på den
oppdiktede øya skiftet én blokk fra andesitt til tuff. Operativsystemets mattebibliotek har også noe å si, så fasiten gjelder
Ubuntu 24.04. Se docs/kilder.md.
"""
import os

os.environ["NPY_DISABLE_CPU_FEATURES"] = "X86_V3 X86_V4 AVX512_ICL AVX512_SPR"
