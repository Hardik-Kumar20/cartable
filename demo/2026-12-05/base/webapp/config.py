"""Deployment settings."""

# The single reverse proxy in front of the app. It appends the address of
# the client it received the request from to X-Forwarded-For.
TRUSTED_PROXIES = {"10.0.0.2"}
