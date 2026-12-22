#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ponto de entrada do Dragão Py. Execute:  python main.py"""
import asyncio

import pygame  # noqa: F401  (o pygbag precisa ver o import aqui)

from game import main

if __name__ == "__main__":
    asyncio.run(main())
