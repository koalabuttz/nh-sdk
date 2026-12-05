# nhsdk

The typed Python SDK for NH-SDK. See `../CLAUDE.md` for how to play with it and
`../doc/nh-sdk/design.md` for the design.

```sh
pip install -e '.[dev]'
mypy --strict nhsdk tests
pytest tests            # the live tests need `nhsdk build`
```
