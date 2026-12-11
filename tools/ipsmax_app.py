"""Entry point for the macOS application bundle."""

import sys

from ipsmax.gui import main


if __name__ == "__main__":
    main(smoke_test="--smoke-test" in sys.argv[1:])
