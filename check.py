import sys
import httpx

print("Python version:", sys.version.split()[0])
print("Using venv:", ".venv" in sys.executable)
print("httpx version:", httpx.__version__)
print("WIKIBOT setup complete!")