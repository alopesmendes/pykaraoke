from adapters.outbound.security.password_hasher_impl import PasswordHasherImpl


def test_hash_never_contains_the_password():
    hashed = PasswordHasherImpl().hash("karaoke-night")

    assert "karaoke-night" not in hashed


def test_the_same_password_gives_different_hashes_because_of_the_salt():
    hasher = PasswordHasherImpl()

    assert hasher.hash("karaoke-night") != hasher.hash("karaoke-night")


def test_verify_accepts_the_right_password_and_refuses_another():
    hasher = PasswordHasherImpl()
    hashed = hasher.hash("karaoke-night")

    assert hasher.verify("karaoke-night", hashed)
    assert not hasher.verify("karaoke-nights", hashed)
