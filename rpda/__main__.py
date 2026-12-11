"""Allow `python -m rpda`."""
import sys
from .cli import main

sys.exit(main())
