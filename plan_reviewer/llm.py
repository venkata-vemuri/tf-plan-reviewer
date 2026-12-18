"""Model client. The agent only needs something shaped like `client.messages.create(...)`."""


def make_client(api_key: str | None = None):
    import anthropic  # imported here so the tests and the fixed rules need no API key

    return anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
