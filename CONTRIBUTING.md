# Contributing to CloudGuard AI

Thank you for your interest in contributing to CloudGuard AI! We welcome contributions from the community.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [How to Contribute](#how-to-contribute)
- [Development Setup](#development-setup)
- [Coding Standards](#coding-standards)
- [Testing Guidelines](#testing-guidelines)
- [Submitting Changes](#submitting-changes)
- [Reporting Bugs](#reporting-bugs)
- [Suggesting Enhancements](#suggesting-enhancements)
- [Security Vulnerabilities](#security-vulnerabilities)

## Code of Conduct

This project follows the [Contributor Covenant Code of Conduct](https://www.contributor-covenant.org/version/2/1/code_of_conduct/). By participating, you are expected to uphold this code. Please report unacceptable behavior to the project maintainers.

### Our Standards

- Be respectful and inclusive
- Welcome newcomers and help them learn
- Focus on what is best for the community
- Show empathy towards others
- Accept constructive criticism gracefully

## Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally
   ```bash
   git clone https://github.com/YOUR_USERNAME/cloudguard-ai-security-platform.git
   cd cloudguard-ai-security-platform
   ```
3. **Create a branch** for your changes
   ```bash
   git checkout -b feature/your-feature-name
   ```

## How to Contribute

### Types of Contributions

We welcome various types of contributions:

- **Bug fixes** - Fix issues in existing code
- **New features** - Add new functionality
- **Documentation** - Improve or add documentation
- **Tests** - Add or improve test coverage
- **Performance improvements** - Optimize existing code
- **Code refactoring** - Improve code quality
- **Security improvements** - Enhance security posture

### Areas for Contribution

- **Flag Finders**: Create new specialized finders (Finder #40+)
- **AI Integration**: Improve Gemini integration or add new AI models
- **Cloud Security**: Add support for new cloud providers
- **OSINT**: Expand Google Dorks database
- **Web UI**: Enhance frontend features
- **Documentation**: Improve guides and tutorials
- **Testing**: Increase test coverage
- **Performance**: Optimize scanning algorithms

## Development Setup

### Prerequisites

- Python 3.10 or higher
- Git
- Virtual environment tool (venv, virtualenv, or conda)

### Setup Instructions

1. **Create virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**:
   ```bash
   # Core dependencies
   pip install -r web/backend/requirements_flag_finders.txt

   # Development dependencies
   pip install -r requirements-dev.txt  # If available
   ```

3. **Set up environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. **Run tests**:
   ```bash
   pytest web/backend/flag_finders/test_suite.py -v
   ```

5. **Start development server**:
   ```bash
   cd web/backend
   python app.py
   ```

## Coding Standards

### Python Style Guide

We follow [PEP 8](https://pep8.org/) with some modifications:

- **Line length**: 100 characters (not 79)
- **Indentation**: 4 spaces (no tabs)
- **Imports**: Group and sort (stdlib, third-party, local)
- **Type hints**: Required for all functions
- **Docstrings**: Required for all public classes and functions

### Code Style Example

```python
from typing import List, Optional
from pathlib import Path

from flag_finders.base import BaseFlagFinder, FlagResult


class ExampleFinder(BaseFlagFinder):
    """
    Example flag finder implementation.

    This finder demonstrates the standard structure and style
    for implementing new flag finders.
    """

    @property
    def name(self) -> str:
        """Return the name of this finder."""
        return "Example Finder"

    @property
    def supported_extensions(self) -> List[str]:
        """Return list of supported file extensions."""
        return [".txt", ".log"]

    def scan(self, file_path: str, content: bytes) -> List[FlagResult]:
        """
        Scan file content for flags.

        Args:
            file_path: Path to the file being scanned
            content: Raw file content as bytes

        Returns:
            List of found flags with confidence scores
        """
        results = []
        # Implementation here
        return results
```

### Code Quality Tools

We use the following tools (recommended):

```bash
# Format code
black web/backend/

# Sort imports
isort web/backend/

# Check style
flake8 web/backend/

# Type checking
mypy web/backend/

# Security checks
bandit -r web/backend/
```

## Testing Guidelines

### Writing Tests

All new features and bug fixes should include tests:

```python
import pytest
from flag_finders.finder_XX_example import ExampleFinder


class TestExampleFinder:
    """Test suite for Example Finder."""

    def setup_method(self):
        """Set up test fixtures."""
        self.finder = ExampleFinder()

    def test_basic_flag_detection(self):
        """Test basic flag detection."""
        content = b"FLAG{test_123}"
        results = self.finder.scan("test.txt", content)

        assert len(results) == 1
        assert results[0].flag == "FLAG{test_123}"
        assert results[0].confidence > 0.9

    def test_no_false_positives(self):
        """Test that non-flags are not detected."""
        content = b"This is normal text"
        results = self.finder.scan("test.txt", content)

        assert len(results) == 0
```

### Running Tests

```bash
# Run all tests
pytest web/backend/flag_finders/test_suite.py -v

# Run specific test class
pytest web/backend/flag_finders/test_suite.py::TestExampleFinder -v

# Run with coverage
pytest --cov=web/backend/flag_finders --cov-report=html

# Run performance benchmarks
pytest web/backend/flag_finders/test_suite.py -k benchmark
```

### Test Coverage Requirements

- **New features**: Minimum 80% code coverage
- **Bug fixes**: Include regression tests
- **Critical paths**: 100% coverage required

## Submitting Changes

### Pull Request Process

1. **Update your branch** with latest main:
   ```bash
   git checkout main
   git pull upstream main
   git checkout your-branch
   git rebase main
   ```

2. **Run tests and checks**:
   ```bash
   pytest web/backend/flag_finders/test_suite.py -v
   black web/backend/
   flake8 web/backend/
   ```

3. **Commit your changes** with clear messages:
   ```bash
   git add .
   git commit -m "Add: New feature X

   - Detailed description of changes
   - Why this change is needed
   - Any breaking changes"
   ```

4. **Push to your fork**:
   ```bash
   git push origin your-branch
   ```

5. **Create Pull Request** on GitHub:
   - Use descriptive title (e.g., "Add: Support for X", "Fix: Issue with Y")
   - Reference related issues (#123)
   - Describe what changed and why
   - Add screenshots for UI changes
   - List any breaking changes

### Pull Request Template

```markdown
## Description
Brief description of the changes

## Type of Change
- [ ] Bug fix (non-breaking change which fixes an issue)
- [ ] New feature (non-breaking change which adds functionality)
- [ ] Breaking change (fix or feature that would cause existing functionality to not work as expected)
- [ ] Documentation update

## Testing
- [ ] Tests pass locally
- [ ] New tests added for new features
- [ ] All existing tests still pass

## Checklist
- [ ] Code follows project style guidelines
- [ ] Self-review completed
- [ ] Comments added for complex logic
- [ ] Documentation updated
- [ ] No new warnings generated
- [ ] Tests added/updated
- [ ] All tests passing
```

### Commit Message Guidelines

Follow [Conventional Commits](https://www.conventionalcommits.org/):

- **Add**: New feature (`Add: Support for PDF parsing`)
- **Fix**: Bug fix (`Fix: Memory leak in scanner`)
- **Update**: Improvements (`Update: Optimize search algorithm`)
- **Docs**: Documentation (`Docs: Add API examples`)
- **Test**: Testing (`Test: Add unit tests for X`)
- **Refactor**: Code restructuring (`Refactor: Simplify parser logic`)
- **Style**: Formatting (`Style: Format with black`)
- **Chore**: Maintenance (`Chore: Update dependencies`)

## Reporting Bugs

### Before Submitting a Bug Report

1. **Check existing issues** - Search for similar issues
2. **Update to latest version** - Ensure bug exists in current version
3. **Check documentation** - Review docs for expected behavior
4. **Minimal reproduction** - Create minimal example that reproduces the issue

### Bug Report Template

```markdown
**Description**
Clear description of the bug

**To Reproduce**
Steps to reproduce:
1. Go to '...'
2. Click on '...'
3. See error

**Expected Behavior**
What you expected to happen

**Actual Behavior**
What actually happened

**Environment**
- OS: [e.g., Ubuntu 22.04]
- Python Version: [e.g., 3.10.5]
- CloudGuard Version: [e.g., 1.0.0]
- Installation Method: [pip, source]

**Additional Context**
- Screenshots
- Error logs
- Stack traces
- Configuration files (sanitized)
```

### Bug Labels

- `bug` - Something isn't working
- `critical` - Severe issue requiring immediate attention
- `regression` - Previously working feature now broken
- `security` - Security-related issue

## Suggesting Enhancements

### Enhancement Request Template

```markdown
**Feature Description**
Clear description of the proposed feature

**Problem Solved**
What problem does this solve?

**Proposed Solution**
How should this work?

**Alternatives Considered**
What other approaches did you consider?

**Additional Context**
- Use cases
- Examples
- Mockups
- References
```

### Enhancement Labels

- `enhancement` - New feature request
- `improvement` - Enhancement to existing feature
- `performance` - Performance improvement
- `documentation` - Documentation improvement

## Security Vulnerabilities

**DO NOT** report security vulnerabilities through public GitHub issues.

Please follow our [Security Policy](SECURITY.md):

1. Email security@cloudguard-ai.dev (if available)
2. Use GitHub Security Advisories
3. Include detailed description and POC
4. Allow 90 days for coordinated disclosure

See [VULNERABILITY_DISCLOSURE.md](VULNERABILITY_DISCLOSURE.md) for the disclosure template.

## Development Workflow

### Branch Naming Convention

- `feature/description` - New features
- `fix/description` - Bug fixes
- `docs/description` - Documentation updates
- `test/description` - Test additions
- `refactor/description` - Code refactoring

### Release Process

1. Version bump in `__version__`
2. Update CHANGELOG.md
3. Create release tag
4. Build and test
5. Publish to PyPI (if applicable)
6. GitHub release with notes

## Adding New Flag Finders

To add a new flag finder (e.g., Finder #40):

1. **Create new file**: `web/backend/flag_finders/finder_40_your_finder.py`

2. **Implement finder class**:
   ```python
   from typing import List
   from flag_finders.base import BaseFlagFinder, FlagResult

   class YourFinder(BaseFlagFinder):
       @property
       def name(self) -> str:
           return "Your Finder Name"

       @property
       def supported_extensions(self) -> List[str]:
           return [".txt"]

       def scan(self, file_path: str, content: bytes) -> List[FlagResult]:
           # Your implementation
           pass
   ```

3. **Add tests**: `test_suite.py`
4. **Register finder**: Update `core.py`
5. **Document**: Update `FLAG_FINDERS_README.md`

## Documentation Guidelines

### Documentation Requirements

- All public APIs must be documented
- Include usage examples
- Document parameters and return values
- Add troubleshooting section for complex features

### Documentation Format

Use Google-style docstrings:

```python
def scan_file(file_path: str, options: dict = None) -> List[FlagResult]:
    """
    Scan a file for flags.

    Args:
        file_path: Absolute path to the file to scan
        options: Optional configuration dictionary
            - 'min_confidence': Minimum confidence threshold (default: 0.7)
            - 'max_results': Maximum number of results (default: None)

    Returns:
        List of FlagResult objects with confidence scores

    Raises:
        FileNotFoundError: If file_path does not exist
        PermissionError: If file cannot be read

    Example:
        >>> results = scan_file("challenge.txt", {"min_confidence": 0.8})
        >>> for result in results:
        ...     print(f"Found: {result.flag}")
    """
    pass
```

## Community

### Getting Help

- GitHub Discussions
- Issue tracker
- Documentation
- Examples directory

### Stay Updated

- Watch the repository for updates
- Read CHANGELOG.md
- Follow release notes

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

## Recognition

Contributors will be:
- Listed in CONTRIBUTORS.md
- Credited in release notes
- Acknowledged in relevant documentation

Thank you for contributing to CloudGuard AI!

---

**Questions?** Open an issue or discussion on GitHub.
