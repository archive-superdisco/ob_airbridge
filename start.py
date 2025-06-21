#!/usr/bin/env python3

import sys
import os

# Add src directory to Python path
src_path = os.path.join(os.path.dirname(__file__), 'src')
if src_path not in sys.path:
    sys.path.insert(0, src_path)

# Now import and run the web server
from airbridge.web_server import run_server

if __name__ == '__main__':
    run_server() 