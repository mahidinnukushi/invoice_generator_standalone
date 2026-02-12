#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys
import argparse


def main():
    """Run administrative tasks."""
    # Parse command-line arguments for environment
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('-e', '--environment', dest='environment', help='Set environment (local, staging, production)')
    parser.add_argument('--env', dest='environment', help='Set environment (local, staging, production)')
    
    # Parse known args to extract environment, but pass rest to Django
    args, remaining_args = parser.parse_known_args()
    
    # Set environment variable if provided
    if args.environment:
        os.environ['ENVIRONMENT'] = args.environment
    
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'invoice_generator.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    # Execute with remaining arguments (excluding the -e/--environment flags)
    execute_from_command_line([sys.argv[0]] + remaining_args)


if __name__ == '__main__':
    main()

