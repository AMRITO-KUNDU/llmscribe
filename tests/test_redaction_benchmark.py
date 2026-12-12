"""A labelled corpus for the redaction rules.

Two numbers matter and they pull against each other:

  false negative - a real secret that was not masked. Costs the user their credential.
  false positive - ordinary text that was masked. Costs the user their code, and teaches
                   them to distrust every other result.

The negatives below are the important half. A rule broad enough to catch every AWS key is
also broad enough to eat a commit hash, so the corpus pins down what must survive.

This is a measurement, not a proof. See the README: redaction is defence in depth, not a
substitute for access control.
"""

import pytest

from llmscribe.core.redact import compile_extra_rules, redact_text

# Built at runtime rather than written literally, so the strings are not real credentials
# and do not trip secret scanning on the way into the repository.
AWS_KEY = "AKIA" + "IOSFODNN7EXAMPLE"
GITHUB_PAT = "github_pat_" + "11ABCDEFG0123456789_" + "a" * 40
GITHUB_TOKEN = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6" + "q7R8s9T0"  # 40, the real shape
SLACK = "xoxb-" + "123456789012-1234567890123-" + "abcdefghijklmnop"
STRIPE = "sk_live_" + "51H8xQjZ9mNpQ2rStUvWxYzA"
GOOGLE = "AIza" + "SyA1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q"
OPENAI = "sk-" + "proj-" + "aB3dE5fG7hI9jK1lM3nO5pQ7rS9tU"
JWT = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
    ".eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4ifQ"
    ".dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"
)
PRIVATE_KEY = (
    "-----BEGIN RSA PRIVATE KEY-----\n"
    "MIIEowIBAAKCAQEA1234567890abcdefghijklmnopqrstuvwxyz\n"
    "-----END RSA PRIVATE KEY-----"
)
DB_URL = "postgres://admin:" + "hunter2hunter2" + "@db.internal:5432/prod"
BEARER = "Authorization: Bearer " + "abc123def456ghi789jkl012"
PASSWORD = 'password = "' + "correct-horse-battery" + '"'


# (label, text, must_be_masked)
POSITIVES = [
    ("aws", AWS_KEY, True),
    ("github pat", GITHUB_PAT, True),
    ("github token", GITHUB_TOKEN, True),
    ("slack", SLACK, True),
    ("stripe", STRIPE, True),
    ("google", GOOGLE, True),
    ("openai", OPENAI, True),
    ("jwt", JWT, True),
    ("private key", PRIVATE_KEY, True),
    ("database url", DB_URL, True),
    ("bearer header", BEARER, True),
    ("password assignment", PASSWORD, True),
]

# Ordinary code that must come back untouched. Each of these is something a broad rule
# would plausibly eat.
NEGATIVES = [
    ("commit hash", "commit 9fceb02d0ae598e95dc970b74767f19372d61af8"),
    ("short sha", "sha = 'a1b2c3d'"),
    ("uuid", "id = '3f2504e0-4f89-11d3-9a0c-0305e82c3301'"),
    ("semver", "version = '4.0.0'"),
    ("md5", "digest = '5d41402abc4b2a76b9719d911017c592'"),
    ("base64 png", "data = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='"),
    ("function call", "authenticate(user, password_field)"),
    ("word password", "# the password is hashed with bcrypt"),
    ("url without creds", "https://github.com/AMRITO-KUNDU/llmscribe"),
    ("key name only", "API_KEY = os.environ['API_KEY']"),
    ("short token", "token = 'abc'"),
    ("ip address", "host = '192.168.1.100'"),
    ("email", "author = 'amritokundu719@gmail.com'"),
    ("pytest fixture", "def test_a_stale_revision_is_refused(project):"),
    ("type hint", "def read(self, path: str) -> bytes:"),
]


@pytest.mark.parametrize("label,text,must_mask", POSITIVES, ids=[p[0] for p in POSITIVES])
def test_no_false_negatives(label, text, must_mask):
    """A real secret that survives is the failure that costs a user their credential."""
    masked, kinds = redact_text(text)
    assert masked != text, f"FALSE NEGATIVE: {label} was not masked at all"
    assert kinds, f"FALSE NEGATIVE: {label} masked but reported no kind"


@pytest.mark.parametrize("label,text", NEGATIVES, ids=[n[0] for n in NEGATIVES])
def test_no_false_positives(label, text):
    """Masking ordinary code costs the user their code and their trust in the result."""
    masked, kinds = redact_text(text)
    assert masked == text, f"FALSE POSITIVE: {label} was rewritten to {masked!r} as {kinds}"


def test_the_corpus_is_measured_not_assumed():
    """Report the two rates, so a regression shows up as a number rather than a vibe."""
    fn = [p[0] for p in POSITIVES if redact_text(p[1])[0] == p[1]]
    fp = [n[0] for n in NEGATIVES if redact_text(n[1])[0] != n[1]]
    total = len(POSITIVES) + len(NEGATIVES)
    print(
        f"\n  corpus: {total} cases "
        f"({len(POSITIVES)} secrets, {len(NEGATIVES)} lookalikes)\n"
        f"  false negatives: {len(fn)}/{len(POSITIVES)}\n"
        f"  false positives: {len(fp)}/{len(NEGATIVES)}"
    )
    assert not fn and not fp


def test_a_custom_rule_is_measured_too():
    """The same two questions for a caller's own pattern."""
    rules = compile_extra_rules([("acme_key", r"acme_live_[A-Za-z0-9]{24}")])
    real = "acme_live_" + "a" * 24
    assert redact_text(real, rules)[0] != real, "FALSE NEGATIVE: custom rule missed its token"
    lookalike = "acme_live_short"
    assert redact_text(lookalike, rules)[0] == lookalike, "FALSE POSITIVE: custom rule over-matched"
