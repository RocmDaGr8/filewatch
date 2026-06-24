"""FileWatch — a dependency-free file integrity monitor.

Takes a cryptographic baseline (SHA-256) of a directory tree, then detects
files that have been added, modified, or deleted on later scans — plus risky
permission changes (world-writable, setuid/setgid). Inspired by Tripwire/AIDE.
"""

__version__ = "1.0.0"
