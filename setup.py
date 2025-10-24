#!/usr/bin/env python3
"""
Setup script for SmartQuote Backend.

Initializes pre-commit hooks, creates .env file, and runs initial checks.
"""

import secrets
import subprocess
import sys
from pathlib import Path


def print_header(message):
    """Print a formatted header."""
    print("\n" + "=" * 60)
    print(f"  {message}")
    print("=" * 60 + "\n")


def run_command(command, description):
    """Run a shell command and handle errors."""
    print(f"▶ {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✓ {description} completed successfully")
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ {description} failed!")
        print(f"Error: {e.stderr}")
        return False


def create_env_file():
    """Create .env file from .env.example if it doesn't exist."""
    env_example = Path(".env.example")
    env_file = Path(".env")

    if env_file.exists():
        print("✓ .env file already exists")
        return True

    if not env_example.exists():
        print("✗ .env.example not found!")
        return False

    print("▶ Creating .env file from .env.example...")

    # Read template
    with open(env_example, "r") as f:
        content = f.read()

    # Generate secure SECRET_KEY
    secret_key = secrets.token_urlsafe(32)
    content = content.replace("your-super-secret-key-change-in-production-min-32-chars", secret_key)

    # Write .env file
    with open(env_file, "w") as f:
        f.write(content)

    print("✓ .env file created with generated SECRET_KEY")
    print(f"  Generated SECRET_KEY: {secret_key}")
    print("\n⚠ Please update email settings in .env file before running the app!")
    return True


def setup_pre_commit():
    """Install and setup pre-commit hooks."""
    print_header("Setting up Pre-commit Hooks")

    if not run_command("pre-commit install", "Installing pre-commit hooks"):
        return False

    print("\n✓ Pre-commit hooks installed successfully")
    print("  Hooks will run automatically on git commit")
    return True


def create_secrets_baseline():
    """Create secrets baseline for detect-secrets."""
    print_header("Creating Secrets Baseline")

    baseline_file = Path(".secrets.baseline")
    if baseline_file.exists():
        print("✓ .secrets.baseline already exists")
        return True

    return run_command("detect-secrets scan > .secrets.baseline", "Creating secrets baseline")


def main():
    """Main setup function."""
    print_header("SmartQuote Backend Setup")

    # Check if we're in the right directory
    if not Path("pyproject.toml").exists():
        print("✗ Error: pyproject.toml not found!")
        print("  Please run this script from the project root directory")
        sys.exit(1)

    # Create .env file
    print_header("Environment Configuration")
    if not create_env_file():
        print("\n✗ Setup failed: Could not create .env file")
        sys.exit(1)

    # Setup pre-commit
    if not setup_pre_commit():
        print("\n⚠ Warning: Pre-commit setup failed")
        print("  You may need to install pre-commit: pip install pre-commit")

    # Create secrets baseline
    if not create_secrets_baseline():
        print("\n⚠ Warning: Secrets baseline creation failed")
        print("  You may need to install detect-secrets: pip install detect-secrets")

    # Final instructions
    print_header("Setup Complete!")
    print("Next steps:")
    print("  1. Review and update .env file (especially email settings)")
    print("  2. Start PostgreSQL: make db-up")
    print("  3. Run migrations: make migration-upgrade")
    print("  4. Start the app: make run")
    print("\nFor testing:")
    print("  - Run tests: make test")
    print("  - Check code quality: pre-commit run --all-files")
    print("\n✓ All done!")


if __name__ == "__main__":
    main()
