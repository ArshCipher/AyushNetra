# Contributing to AyushNetra

Thank you for your interest in contributing to AyushNetra! This document provides guidelines for contributing to the project.

## Code of Conduct

- Be respectful and inclusive
- Focus on constructive criticism
- Prioritize patient safety and data privacy
- Follow responsible AI principles

## How to Contribute

### Reporting Bugs

1. Check existing issues to avoid duplicates
2. Use the bug report template
3. Include:
   - Environment details (OS, Python version, etc.)
   - Steps to reproduce
   - Expected vs actual behavior
   - Logs/screenshots if applicable

### Suggesting Enhancements

1. Open an issue with the enhancement template
2. Clearly describe:
   - The problem it solves
   - Proposed solution
   - Alternative approaches considered
   - Impact on existing functionality

### Pull Requests

1. **Fork the repository**
2. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make your changes**
   - Follow code style guidelines (Black, isort)
   - Add tests for new functionality
   - Update documentation
   - Ensure all tests pass

4. **Commit with clear messages**
   ```
   feat: Add Prakriti classification to NER
   fix: Resolve FHIR bundle validation error
   docs: Update API documentation
   test: Add unit tests for anomaly detector
   ```

5. **Push and create PR**
   ```bash
   git push origin feature/your-feature-name
   ```
   - Fill out the PR template
   - Link related issues
   - Request review

## Development Setup

```bash
# Clone repository
git clone https://github.com/your-org/ayushnetra.git
cd ayushnetra

# Run setup script
.\setup.ps1  # Windows
./setup.sh   # Linux/Mac

# Run tests
pytest tests/ -v

# Format code
black modules/ services/
isort modules/ services/

# Lint
pylint modules/ services/
```

## Code Style

### Python

- **Formatter:** Black (line length 100)
- **Import sorting:** isort
- **Linter:** pylint, mypy
- **Docstrings:** Google style

Example:
```python
def extract_entities(text: str, language: str = "hi") -> NERResult:
    """
    Extract AYUSH entities from text.
    
    Args:
        text: Input clinical text
        language: Language code (default: Hindi)
    
    Returns:
        NERResult with extracted entities
    
    Raises:
        ValueError: If text is empty
    """
    pass
```

### Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation only
- `test:` Adding tests
- `refactor:` Code refactoring
- `perf:` Performance improvement
- `chore:` Maintenance tasks

## Testing

### Writing Tests

```python
import pytest
from modules.voiceehr import AyushNER

def test_ner_entity_extraction():
    """Test AYUSH entity extraction"""
    ner = AyushNER()
    result = ner.extract_entities("Patient has Ashmari")
    assert len(result.entities) > 0
```

### Running Tests

```bash
# All tests
pytest tests/ -v

# Specific module
pytest tests/test_voiceehr.py -v

# With coverage
pytest --cov=modules --cov-report=html

# Integration tests
pytest tests/integration/ -v
```

## Documentation

- Update docstrings for all public functions/classes
- Add examples to README if introducing new features
- Update API documentation in `docs/API.md`
- Keep IMPLEMENTATION_GUIDE.md current

## Security

### Reporting Security Issues

**DO NOT** open public issues for security vulnerabilities.

Email: security@ayushnetra.ai

Include:
- Description of vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

### Security Best Practices

- Never commit credentials or API keys
- Use environment variables for secrets
- Follow OWASP guidelines
- Run security scans before PR
  ```bash
  bandit -r modules/
  safety check
  ```

## AYUSH Domain Expertise

When contributing AYUSH-specific features:

1. **Cite Sources:** Reference classical texts (Charaka Samhita, Sushruta Samhita, etc.)
2. **Validation:** Consult with AYUSH practitioners
3. **Terminology:** Use NAMASTE portal terminology
4. **Safety:** Ensure contraindication checks

## Responsible AI

All AI/ML contributions must:

- Include bias evaluation
- Provide explainability (SHAP, confidence scores)
- Respect privacy (federated learning)
- Maintain audit trails (MLflow)
- Allow practitioner override

## Review Process

1. **Automated Checks**
   - Tests pass (pytest)
   - Code formatted (black, isort)
   - No lint errors (pylint)
   - Security scan clean (bandit)

2. **Human Review**
   - Code quality
   - Documentation
   - Test coverage
   - AYUSH domain accuracy (if applicable)

3. **Approval & Merge**
   - Requires 1 approving review
   - All checks passing
   - No merge conflicts

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

## Questions?

- GitHub Discussions for questions
- GitHub Issues for bugs/features
- Email: team@ayushnetra.ai for general inquiries

---

Thank you for contributing to AyushNetra! 🙏
