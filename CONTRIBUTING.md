# Contributing to SEC Rule 606(a) Order Routing Disclosure System

Thank you for your interest in contributing to this educational project!

## Purpose

This project is designed for graduate-level computer science students studying distributed systems and cloud architecture. Contributions should enhance the educational value while maintaining simplicity and clarity.

## Types of Contributions

We welcome:

1. **Documentation improvements**: Clarifications, corrections, additional examples
2. **Test cases**: Additional unit tests, integration tests, property-based tests
3. **Bug fixes**: Corrections to logic errors or implementation issues
4. **Educational enhancements**: Better explanations, diagrams, tutorials
5. **Code quality**: Refactoring for clarity (not performance optimization)

We generally do NOT accept:
- Production-grade features (this is educational)
- Complex optimizations that obscure learning
- Additional AWS services beyond the core architecture
- Real regulatory compliance features

## Getting Started

### 1. Fork and Clone

```bash
git clone https://github.com/yourusername/sec-606a-order-routing-disclosure.git
cd sec-606a-order-routing-disclosure
```

### 2. Set Up Development Environment

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies
pip install pytest pytest-cov black flake8
```

### 3. Run Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=batch --cov-report=html
```

### 4. Generate Sample Data

```bash
python tools/generate_synthetic_data.py --year 2024 --quarter 1
```

### 5. Run Locally

```bash
make local-quarter YEAR=2024 Q=1
```

## Development Workflow

### 1. Create a Branch

```bash
git checkout -b feature/your-feature-name
```

Use prefixes:
- `feature/` - New features
- `fix/` - Bug fixes
- `docs/` - Documentation changes
- `test/` - Test additions

### 2. Make Changes

Follow these guidelines:

**Code Style:**
- Use Black for formatting: `black batch/ tools/ tests/`
- Follow PEP 8: `flake8 batch/ tools/ tests/`
- Add docstrings to functions and classes
- Keep functions small and focused

**Documentation:**
- Update relevant docs in `docs/`
- Add inline comments for complex logic
- Update README if needed

**Tests:**
- Add tests for new functionality
- Ensure existing tests pass
- Aim for >80% code coverage

### 3. Test Your Changes

```bash
# Format code
black batch/ tools/ tests/

# Lint
flake8 batch/ tools/ tests/

# Run tests
pytest tests/ -v

# Validate output
python tools/validate_output.py --output-dir dist/
```

### 4. Commit Changes

Write clear commit messages:

```bash
git add .
git commit -m "Add validation for negative percentages

- Add check in compute_aggregations()
- Add test case for negative values
- Update documentation in 04-aggregation-math.md"
```

Format:
- First line: Brief summary (50 chars or less)
- Blank line
- Detailed explanation (wrap at 72 chars)
- List specific changes

### 5. Push and Create Pull Request

```bash
git push origin feature/your-feature-name
```

Then create a pull request on GitHub with:
- Clear title
- Description of changes
- Why the change is needed
- How it was tested

## Code Review Process

1. Automated checks run (tests, linting)
2. Maintainer reviews code
3. Discussion and iteration
4. Approval and merge

## Specific Contribution Areas

### Documentation

Documentation is in `docs/` and uses Markdown.

**Good documentation contributions:**
- Clarify confusing sections
- Add diagrams
- Provide additional examples
- Fix typos and grammar
- Add cross-references

**Example:**

```markdown
## Computing Percentages

The percentage calculation is straightforward:

```python
pct_total = (venue_order_count / total_orders) * 100
```

For example, if BATS received 450 out of 1000 orders:
```
pct_total = (450 / 1000) * 100 = 45.0%
```
```

### Tests

Tests are in `tests/` and use pytest.

**Good test contributions:**
- Edge cases (empty data, single venue, etc.)
- Property-based tests (percentages always sum to 100%)
- Integration tests (full pipeline)
- Reproducibility tests

**Example:**

```python
def test_single_venue():
    """Test handling when all orders go to one venue."""
    orders = create_orders(venue='XNAS', count=100)
    result = process_606a(orders, year=2024, quarter=1)
    
    # Single venue should have 100% of orders
    assert result['XNAS']['pct_total'] == 100.0
```

### Bug Fixes

**Process:**
1. Create issue describing bug
2. Add failing test that reproduces bug
3. Fix bug
4. Verify test passes
5. Submit PR referencing issue

**Example:**

```python
# Issue: Percentages don't sum to 100% when rounding

def test_percentage_rounding():
    """Test that rounding doesn't break percentage sum."""
    # Create data that causes rounding issues
    orders = create_orders_with_thirds()
    result = process_606a(orders, year=2024, quarter=1)
    
    total = sum(v['pct_total'] for v in result.values())
    assert abs(total - 100.0) < 0.01  # Allow small rounding error
```

### Educational Enhancements

**Good enhancements:**
- Additional workshop exercises
- Comparison with alternative architectures
- Cost analysis scenarios
- Troubleshooting guides

**Example:**

Add to `docs/`:

```markdown
## Exercise: Implement PFOF Detection

Modify the aggregation logic to flag venues with suspicious routing patterns:

1. Calculate expected market order percentage
2. Compare actual vs expected for each venue
3. Flag venues with >10% deviation
4. Add to HTML report

Hint: Expected percentage = (total market orders / total orders) * 100
```

## Style Guide

### Python

```python
# Good
def compute_percentage(count: int, total: int) -> float:
    """
    Calculate percentage with proper rounding.
    
    Args:
        count: Number of items
        total: Total number of items
        
    Returns:
        Percentage rounded to 2 decimal places
    """
    if total == 0:
        return 0.0
    return round((count / total) * 100, 2)


# Bad
def calc_pct(c, t):
    return c/t*100 if t else 0
```

### Documentation

```markdown
# Good

## Step 1: Generate Data

Generate synthetic order data for testing:

```bash
python tools/generate_synthetic_data.py --year 2024 --quarter 1
```

This creates `data/sample_orders.csv` with 10,000 orders.


# Bad

## generate data

run the script
```

### Terraform

```hcl
# Good
resource "aws_s3_bucket" "reports" {
  bucket = "${var.project_name}-reports-${var.environment}"
  
  tags = merge(var.tags, {
    Name = "${var.project_name}-reports-${var.environment}"
  })
}


# Bad
resource "aws_s3_bucket" "reports" {
  bucket="${var.project_name}-reports-${var.environment}"
  tags=var.tags
}
```

## Questions?

- Open an issue for questions
- Tag with `question` label
- Provide context and what you've tried

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

## Code of Conduct

- Be respectful and constructive
- Focus on educational value
- Help others learn
- Assume good intentions

Thank you for contributing to this educational project!
