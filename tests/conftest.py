import socket

import pytest


@pytest.fixture(autouse=True)
def block_network_access(monkeypatch):
    def deny_network(*args, **kwargs):
        pytest.fail("Unexpected network access during automated tests")

    monkeypatch.setattr(socket.socket, "connect", deny_network)
    monkeypatch.setattr(socket.socket, "connect_ex", deny_network)
    monkeypatch.setattr(socket, "create_connection", deny_network)
    monkeypatch.setattr(socket, "getaddrinfo", deny_network)
