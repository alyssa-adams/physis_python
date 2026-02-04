#!/usr/bin/env python3
"""Run the Physis web visualization."""

from physis.web_server import run_server

if __name__ == "__main__":
    run_server(
        host="localhost",
        port=8080,
        lattice_width=80,
        lattice_height=60,
        initial_organisms=5,
    )
