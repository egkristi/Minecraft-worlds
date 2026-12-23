# SPDX-License-Identifier: Apache-2.0
"""Meldinger til den som bygger."""

import time


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)
