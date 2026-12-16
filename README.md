<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/KmerHosting/python-sdk/main/.github/assets/logo-inline-white.png">
  <img src="https://raw.githubusercontent.com/KmerHosting/python-sdk/main/.github/assets/logo-inline-blue.png" alt="KmerHosting" height="56">
</picture>

# KmerHosting Python SDK

**Every operation of the KmerHosting API, from Python, with no dependencies.**

[![CI](https://github.com/KmerHosting/python-sdk/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/KmerHosting/python-sdk/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/kmerhosting-sdk.svg?logo=pypi&logoColor=white)](https://pypi.org/project/kmerhosting-sdk/)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab.svg?logo=python&logoColor=white)](https://www.python.org)

[API reference](https://api.kmerhosting.com/docs) · [Changelog](CHANGELOG.md)

</div>

---

The official Python client for the [KmerHosting API](https://api.kmerhosting.com/docs). Everything
a customer can do in the KmerHosting Dashboard for their own account: account, support, billing,
credit recharges and pending orders, Domains, Email Hosting, Shared Hosting, LXC and KVM servers,
the partner, reseller and affiliate programs. Synchronous, standard library only.

## Install

```bash
pip install kmerhosting-sdk
```

## Use

Create an API key in the Dashboard (Settings, API keys) with the scopes you need, then:

```python
from kmerhosting import KmerHostingClient

client = KmerHostingClient()  # reads KMERHOSTING_API_KEY

services = client.services.list()
orders = client.billing.orders.list()
ticket = client.call("support.tickets.create", body={"subject": "DNS", "message": "Hello"})
instance = client.call("lxc.instances.read", params={"serviceId": "8c1f0d4e-..."})
```

- **Typed methods:** `account`, `services`, `domains` (DNS, search), `email`, `hosting`, `lxc`,
  `kvm` and `billing`.
- **Every operation:** `client.call(name, params=, query=, body=)` runs any operation by its name or
  `operationId`; `operations_by_tag("billing")` lists them. The full list, with fields and scopes,
  is in the [API reference](https://api.kmerhosting.com/docs).
- **Files:** `client.call_raw("billing.documents.pdf", params={"documentId": ...}).body` holds the
  bytes as they came.
- **Domain search:** `client.domains.search(["example.com", "example.cm"])` is public, needs no key,
  and takes up to 20 domains, 20 searches a minute per IP.

## Orders and recharges

- **Purchases:** anything paid from the account credit needs the `orders:write` scope, used only from
  the key's allowed IPv4 addresses. `find_operation(name).spends_credit` tells them apart.
- **Pending orders:** a Shared Hosting purchase or a domain registration or transfer made in the
  Dashboard without enough credit waits 14 days. `client.billing.orders.list()` gives each one with
  its payment link; `client.billing.orders.pay(token)` pays it from the credit.
- **Recharges:** `client.billing.recharges.create(10, "notchpay")` returns the payment link.
  `retry_of=[id]` retries failed recharges, `client.billing.recharges.abandon([id])` drops them.

## Errors and retries

- **Errors:** `KmerHostingError` carries `status`, `code` (such as `insufficient_scope` or
  `insufficient_credit`), the message and `request_id`. A missing path parameter or required field
  raises `ValueError` before anything is sent.
- **Retries:** `429`, `502`, `503` and `504` are retried 3 times with backoff, honoring
  `Retry-After`; a change keeps the same `Idempotency-Key`. `RateLimitError` adds `retry_after`.
  `max_attempts=1` turns retries off.
- **Keys:** kept in memory only, never logged.

## Development

```bash
PYTHONPATH=src python -m unittest discover -s tests
python -I scripts/sync-operations.py openapi/openapi.json src/kmerhosting/operations.json
```

The second command regenerates the operation table from the OpenAPI copy; CI checks that it is up
to date.

## License

[Apache License 2.0](LICENSE). KmerHosting trademarks are not granted by the license.
