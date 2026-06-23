#!/usr/bin/env bash
set -e

# Term Vault Pre-Commit Security Checks
# Ensures no secrets leak and security-critical code maintains quality

echo "🔐 Running Term Vault pre-commit security checks..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

ERRORS=0

# Check 1: Scan for hardcoded secrets/passwords
echo -e "\n${YELLOW}[1/5]${NC} Scanning for hardcoded secrets..."
if git diff --cached --name-only | grep -E '\.(py|md|txt|json)$' | xargs grep -nE '(password|secret|token|api[_-]?key)\s*=\s*["\047][^"\047]{8,}' 2>/dev/null; then
    echo -e "${RED}❌ Found potential hardcoded secrets!${NC}"
    echo "   Review the matches above. If legitimate, add # nosec comment."
    ERRORS=$((ERRORS + 1))
else
    echo -e "${GREEN}✓ No hardcoded secrets detected${NC}"
fi

# Check 2: No print() statements in crypto/store modules
echo -e "\n${YELLOW}[2/5]${NC} Checking for print() in security-critical modules..."
if git diff --cached --name-only | grep -E '(crypto|store)\.py$' | xargs grep -nE '^\s*print\(' 2>/dev/null; then
    echo -e "${RED}❌ print() statements found in crypto/store modules!${NC}"
    echo "   Use logging instead. print() can leak secrets to terminal scrollback."
    ERRORS=$((ERRORS + 1))
else
    echo -e "${GREEN}✓ No print() in crypto/store modules${NC}"
fi

# Check 3: Verify Input(password=True) for sensitive prompts
echo -e "\n${YELLOW}[3/5]${NC} Checking password input security..."
if git diff --cached --name-only | grep -E '\.py$' | xargs grep -nE 'Input\([^)]*\bvalue\b[^)]*\)' 2>/dev/null | grep -v 'password=True'; then
    echo -e "${YELLOW}⚠ Found Input() widgets handling values without password=True${NC}"
    echo "   If these handle secrets, ensure password=True is set."
    # This is a warning, not a blocker (may be legitimate non-secret inputs)
fi

# Check 4: Type checking
echo -e "\n${YELLOW}[4/5]${NC} Running mypy type checker..."
if ! uv run mypy src/ --no-error-summary 2>&1; then
    echo -e "${RED}❌ Type checking failed!${NC}"
    ERRORS=$((ERRORS + 1))
else
    echo -e "${GREEN}✓ Type checking passed${NC}"
fi

# Check 5: Security-focused tests (crypto and store modules)
echo -e "\n${YELLOW}[5/5]${NC} Running security-critical tests..."
if git diff --cached --name-only | grep -E '(crypto|store)\.py$' >/dev/null; then
    echo "   Changes detected in crypto/store modules, running targeted tests..."
    if ! uv run pytest tests/test_crypto.py tests/test_store.py -v --tb=short 2>&1; then
        echo -e "${RED}❌ Security-critical tests failed!${NC}"
        ERRORS=$((ERRORS + 1))
    else
        echo -e "${GREEN}✓ Security-critical tests passed${NC}"
    fi
else
    echo -e "${GREEN}✓ No changes to crypto/store modules${NC}"
fi

# Summary
echo -e "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
if [ $ERRORS -eq 0 ]; then
    echo -e "${GREEN}✓ All pre-commit checks passed!${NC}"
    exit 0
else
    echo -e "${RED}✗ $ERRORS check(s) failed${NC}"
    echo -e "\nFix the issues above before committing."
    echo -e "To skip these checks (not recommended): git commit --no-verify"
    exit 1
fi
