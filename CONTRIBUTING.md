# Contributing to SpaceSense

Thank you for your interest in contributing to SpaceSense! This document provides guidelines for contributing to the project.

## Getting Started

### Prerequisites

- Python 3.8 or higher
- No external dependencies required (pure standard library)
- Git for version control

### Setting Up the Development Environment

1. Fork the repository
2. Clone your fork locally
3. Create a virtual environment (optional but recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
4. Navigate to the project directory

### Running Tests

Run the test suite using the built-in `unittest` module:

```bash
python -m pytest tests/           # If pytest is available
python -m unittest discover tests/  # Using standard library
python -m unittest tests.test_core  # Run specific test module
```

### Running the Demo

Try the demonstration mode to see all features in action:

```bash
python cli.py demo --duration 30
python cli.py demo --scenario person_walking --duration 60
```

## Code Style

- Follow [PEP 8](https://peps.python.org/pep-0008/) conventions
- Use 4 spaces for indentation (no tabs)
- Maximum line length: 100 characters
- All classes and functions must have complete docstrings (English)
- Use type hints for all function signatures
- Keep functions focused and reasonably sized

### Docstring Format

Use Google-style docstrings:

```python
def calculate_variance(data: List[float]) -> float:
    """Calculate the variance of a data series.

    Args:
        data: Input data series.

    Returns:
        Variance of the data series.

    Raises:
        ValueError: If the data series is empty.
    """
```

## Project Structure

```
spacesense/
    __init__.py      # Package initialization
    core.py          # Core sensing engine
    analyzer.py      # Data analysis module
    alert.py         # Alert management
    export.py        # Data export
    tui.py           # Terminal UI dashboard
    config.py        # Configuration management
    utils.py         # Utility functions
cli.py              # Command-line interface
tests/
    test_core.py     # Core module tests
    test_analyzer.py # Analyzer module tests
    test_export.py   # Export module tests
```

## Making Changes

### Branch Naming

Use descriptive branch names:
- `feature/description` for new features
- `fix/description` for bug fixes
- `docs/description` for documentation changes
- `refactor/description` for code refactoring

### Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):
- `feat: add new feature`
- `fix: resolve issue`
- `docs: update documentation`
- `refactor: restructure code`
- `test: add tests`
- `chore: maintenance tasks`

### Pull Request Process

1. Ensure all tests pass
2. Update documentation if needed
3. Add tests for new functionality
4. Keep changes focused and minimal
5. Write a clear description of the changes

## Reporting Issues

When reporting issues, please include:
- Python version
- Operating system
- Steps to reproduce
- Expected vs actual behavior
- Relevant log output or error messages

## Feature Requests

Feature requests are welcome! Please describe:
- The use case or problem you are trying to solve
- Your proposed solution
- Any alternatives you have considered

## Zero Dependency Policy

SpaceSense is designed to work with zero external dependencies using only the Python standard library. When contributing:
- Do not add external package dependencies
- If a feature requires external libraries, consider making it optional
- Prefer standard library solutions (e.g., `argparse` over `click`)

## License

By contributing to SpaceSense, you agree that your contributions will be licensed under the MIT License.
