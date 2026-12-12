"""Stable support references, not credentials or bearer tokens."""
import secrets

# Legacy generator retained solely for the historical 0012 migration.
ALPHABET="0123456789ABCDEFGHJKMNPQRSTVWXYZ"

def generate_contribution_code():
    chars="".join(secrets.choice(ALPHABET) for _ in range(12))
    return "CLT-"+"-".join(chars[i:i+4] for i in range(0,12,4))


def generate_numeric_contribution_code():
    """Exactly ten decimal digits; no leading zero, prefix or separators."""
    return str(1_000_000_000 + secrets.randbelow(9_000_000_000))
