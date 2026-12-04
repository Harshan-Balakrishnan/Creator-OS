from app.security import csrf_matches, hash_password, sha256_hex, verify_password


def test_password_hash_is_not_plaintext_and_verifies() -> None:
    password = "A-strong-password-2026!"
    encoded = hash_password(password)

    assert encoded != password
    assert encoded.startswith("$argon2id$")
    assert verify_password(encoded, password)
    assert not verify_password(encoded, "a-different-password")


def test_password_length_is_enforced() -> None:
    try:
        hash_password("short")
    except ValueError as exc:
        assert "12 and 128" in str(exc)
    else:
        raise AssertionError("Short passwords must be rejected.")


def test_csrf_requires_cookie_header_and_matching_session_hash() -> None:
    token = "a-csrf-token"
    expected_hash = sha256_hex(token)

    assert csrf_matches(token, token, expected_hash)
    assert not csrf_matches(token, "different", expected_hash)
    assert not csrf_matches(None, token, expected_hash)
    assert not csrf_matches(token, token, "0" * 64)
