#!/usr/bin/env python3

"""Command-line interface for downloading Brazil's foreign trade data.

This tool provides access to trade transaction data and auxiliary code tables
from Brazil's Ministry of Economy (SECEX/COMEX).
"""

from quantilica.core.standalone import load_host_app, standalone_main

app, _PLUGIN_ERROR = load_host_app(f"{__package__}.plugin")


def main(argv: list[str] | None = None) -> None:
    """Main entry point.

    Args:
        argv (list[str] | None): Command-line arguments. Defaults to
            sys.argv[1:] if None.
    """
    standalone_main(app, _PLUGIN_ERROR, install_name="comex", argv=argv)


if __name__ == "__main__":
    main()
