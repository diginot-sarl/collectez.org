"""Stable support references, not credentials or bearer tokens."""
import secrets

# Crockford Base32: omit I, L, O and U to reduce transcription errors.
ALPHABET="0123456789ABCDEFGHJKMNPQRSTVWXYZ"

def generate_contribution_code():
    chars="".join(secrets.choice(ALPHABET) for _ in range(12))
    return "CLT-"+"-".join(chars[i:i+4] for i in range(0,12,4))
