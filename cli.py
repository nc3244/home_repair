#!/usr/bin/env python3
"""Main CLI entry point for the home repair tracker."""
import asyncio
import sys


def main() -> None:
    try:
        from agent.runner import run_chat
        asyncio.run(run_chat())
    except KeyboardInterrupt:
        print("\nGoodbye!")
        sys.exit(0)
    except ImportError as exc:
        print(f"Import error: {exc}")
        print("\nMake sure you've installed dependencies: pip install -e .")
        sys.exit(1)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
