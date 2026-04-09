#!/usr/bin/env python3
"""
运行系统
"""

import sys
import os
sys.path.append('src')

from main import XTweetTranslator

app = XTweetTranslator()
app.start()