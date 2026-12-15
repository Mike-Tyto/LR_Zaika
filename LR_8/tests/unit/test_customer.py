import pytest
from bank.models.customer import Customer


def test_customer_accepts_valid_email():
    customer = Customer("c-1", "Иван Иванов", "ivan@example.com")
    assert customer.email == "ivan@example.com"
    assert customer.accounts == []


@pytest.mark.parametrize("email", ["", "plain-address", "a@b", "a b@example.com"])
def test_customer_rejects_invalid_email(email):
    with pytest.raises(ValueError, match="Некорректный email"):
        Customer("c-1", "Иван Иванов", email)


def test_customer_adds_account_once():
    customer = Customer("c-1", "Иван Иванов", "ivan@example.com")
    customer.add_account("a-1")
    customer.add_account("a-1")
    assert customer.accounts == ["a-1"]
