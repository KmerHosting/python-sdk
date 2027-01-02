import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from pathlib import Path

from kmerhosting import (
    FREE_PLAN_DASHBOARD_ONLY,
    KmerHostingClient,
    KmerHostingError,
    RateLimitError,
    __version__,
    find_operation,
    operations,
    operations_by_tag,
)


ID = "22222222-2222-4222-8222-222222222222"
RECORD_ID = "33333333-3333-4333-8333-333333333333"


class FakeResponse:
    def __init__(self, payload=None):
        self.headers = {}
        self.payload = payload or {"data": {"ok": True}, "request_id": "test"}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self) -> bytes:
        return json.dumps(self.payload).encode()


class ClientTests(unittest.TestCase):
    @patch("kmerhosting.client.urllib.request.urlopen")
    def test_all_public_operations_match_api_contract(self, urlopen):
        urlopen.return_value = FakeResponse()
        client = KmerHostingClient(api_key="kh_live_test", base_url="https://example.test/")
        calls = [
            ("account.get", "GET", "/v1/account", lambda: client.account.get(), None),
            ("account.api_usage", "GET", "/v1/account/api-usage", lambda: client.account.api_usage(), None),
            ("services.list", "GET", "/v1/services", lambda: client.services.list(), None),
            ("services.get", "GET", f"/v1/services/{ID}", lambda: client.services.get(ID), None),
            ("domains.list", "GET", "/v1/domains", lambda: client.domains.list(), None),
            ("domains.get", "GET", f"/v1/domains/{ID}", lambda: client.domains.get(ID), None),
            ("domains.dns.list", "GET", f"/v1/domains/{ID}/dns", lambda: client.domains.dns.list(ID), None),
            ("domains.dns.create", "POST", f"/v1/domains/{ID}/dns", lambda: client.domains.dns.create(ID, {"type": "A"}, "dns-create-1"), {"type": "A"}),
            ("domains.dns.update", "PUT", f"/v1/domains/{ID}/dns/{RECORD_ID}", lambda: client.domains.dns.update(ID, RECORD_ID, {"content": "192.0.2.1"}, "dns-update-1"), {"content": "192.0.2.1"}),
            ("domains.dns.delete", "DELETE", f"/v1/domains/{ID}/dns/{RECORD_ID}", lambda: client.domains.dns.delete(ID, RECORD_ID, "dns-delete-1"), None),
            ("domains.set_auto_renew", "PUT", f"/v1/domains/{ID}/auto-renew", lambda: client.domains.set_auto_renew(ID, True, "domain-renew-1"), {"enabled": True}),
            ("domains.set_nameservers", "PUT", f"/v1/domains/{ID}/nameservers", lambda: client.domains.set_nameservers(ID, ["ns1.example.test", "ns2.example.test"], "domain-ns-1"), {"nameServers": ["ns1.example.test", "ns2.example.test"]}),
            ("email.list_services", "GET", "/v1/email/services", lambda: client.email.list_services(), None),
            ("email.provision", "POST", f"/v1/email/services/{ID}/provision", lambda: client.email.provision(ID, "email-provision-1"), {}),
            ("email.sync_dns", "POST", f"/v1/email/services/{ID}/dns/sync", lambda: client.email.sync_dns(ID, "email-sync-1"), {}),
            ("hosting.list_services", "GET", "/v1/hosting/services", lambda: client.hosting.list_services(), None),
            ("hosting.stats", "GET", f"/v1/hosting/services/{ID}/stats", lambda: client.hosting.stats(ID), None),
            ("hosting.create_panel_access", "POST", f"/v1/hosting/services/{ID}/panel-access", lambda: client.hosting.create_panel_access(ID, "filemanager", "hosting-panel-1"), {"target": "filemanager"}),
            ("lxc.list", "GET", "/v1/lxc/instances", lambda: client.lxc.list(), None),
            ("lxc.get", "GET", f"/v1/lxc/instances/{ID}", lambda: client.lxc.get(ID), None),
            ("lxc.metrics", "GET", f"/v1/lxc/instances/{ID}/metrics", lambda: client.lxc.metrics(ID), None),
            ("lxc.action", "POST", f"/v1/lxc/instances/{ID}/actions", lambda: client.lxc.action(ID, "restart", "lxc-action-1"), {"action": "restart"}),
            ("lxc.snapshots.list", "GET", f"/v1/lxc/instances/{ID}/snapshots", lambda: client.lxc.list_snapshots(ID), None),
            ("lxc.snapshots.mutate", "POST", f"/v1/lxc/instances/{ID}/snapshots", lambda: client.lxc.snapshot(ID, "create", "before-upgrade", "lxc-snapshot-1"), {"action": "create", "name": "before-upgrade"}),
            ("lxc.password", "POST", f"/v1/lxc/instances/{ID}/password", lambda: client.lxc.change_password(ID, "Safe-password-123", "lxc-password-1"), {"password": "Safe-password-123"}),
            ("lxc.reinstall", "POST", f"/v1/lxc/instances/{ID}/reinstall", lambda: client.lxc.reinstall(ID, "ubuntu-24.04", "lxc-reinstall-1"), {"distribution": "ubuntu-24.04"}),
            ("lxc.terminal", "POST", f"/v1/lxc/instances/{ID}/terminal-ticket", lambda: client.lxc.create_terminal_ticket(ID, "lxc-terminal-1"), {}),
            ("lxc.auto-renew", "PUT", f"/v1/lxc/instances/{ID}/auto-renew", lambda: client.lxc.set_auto_renew(ID, True, "lxc-auto-renew-1"), {"enabled": True}),
            ("lxc.billing-period", "PUT", f"/v1/lxc/instances/{ID}/billing-period", lambda: client.lxc.set_billing_period(ID, 3, "lxc-billing-1"), {"billingMonths": 3}),
            ("lxc.usage", "GET", "/v1/lxc/usage", lambda: client.lxc.usage(), None),
            ("kvm.list", "GET", "/v1/kvm/instances", lambda: client.kvm.list(), None),
            ("kvm.get", "GET", f"/v1/kvm/instances/{ID}", lambda: client.kvm.get(ID), None),
            ("kvm.action", "POST", f"/v1/kvm/instances/{ID}/actions", lambda: client.kvm.action(ID, "restart", "kvm-action-1"), {"action": "restart"}),
            ("kvm.set_auto_renew", "PUT", f"/v1/kvm/instances/{ID}/auto-renew", lambda: client.kvm.set_auto_renew(ID, True, "kvm-renew-1"), {"enabled": True}),
            ("kvm.password", "POST", f"/v1/kvm/instances/{ID}/password", lambda: client.kvm.reset_password(ID, "Safe-password-123", "kvm-password-1"), {"password": "Safe-password-123"}),
            ("kvm.renew", "POST", f"/v1/kvm/instances/{ID}/renew", lambda: client.kvm.renew(ID, 3, "kvm-renew-service-1"), {"billingMonths": 3}),
            ("kvm.cancel", "POST", f"/v1/kvm/instances/{ID}/cancel", lambda: client.kvm.cancel(ID, "kvm-cancel-1"), {}),
            ("kvm.keep", "POST", f"/v1/kvm/instances/{ID}/keep-service", lambda: client.kvm.keep_service(ID, "kvm-keep-1"), {}),
            ("kvm.snapshots.list", "GET", f"/v1/kvm/instances/{ID}/snapshots", lambda: client.kvm.snapshots.list(ID), None),
            ("kvm.snapshots.create", "POST", f"/v1/kvm/instances/{ID}/snapshots", lambda: client.kvm.snapshots.create(ID, "test", "snapshot", "snapshot-create-1"), {"name": "test", "description": "snapshot"}),
            ("kvm.snapshots.update", "PATCH", f"/v1/kvm/instances/{ID}/snapshots/{RECORD_ID}", lambda: client.kvm.snapshots.update(ID, RECORD_ID, "renamed", None, "snapshot-update-1"), {"name": "renamed"}),
            ("kvm.snapshots.delete", "DELETE", f"/v1/kvm/instances/{ID}/snapshots/{RECORD_ID}", lambda: client.kvm.snapshots.delete(ID, RECORD_ID, "snapshot-delete-1"), None),
            ("kvm.snapshots.rollback", "POST", f"/v1/kvm/instances/{ID}/snapshots/rollback", lambda: client.kvm.snapshots.rollback(ID, RECORD_ID, "snapshot-rollback-1"), {"snapshotId": RECORD_ID}),
            ("billing.orders.list", "GET", "/v1/billing/orders", lambda: client.billing.orders.list(), None),
            ("billing.orders.pay", "POST", "/v1/billing/orders/pay", lambda: client.billing.orders.pay("pay-token", "order-pay-1"), {"token": "pay-token"}),
            ("billing.recharges.list", "GET", "/v1/billing/recharges", lambda: client.billing.recharges.list(), None),
            ("billing.recharges.create", "POST", "/v1/billing/recharges", lambda: client.billing.recharges.create(10, "notchpay", retry_of=[ID]), {"amountUsd": 10, "gateway": "notchpay", "retryOf": [ID]}),
            ("billing.recharges.status", "GET", "/v1/billing/recharges/INV-1", lambda: client.billing.recharges.status("INV-1"), None),
            ("billing.recharges.abandon", "POST", "/v1/billing/recharges/abandon", lambda: client.billing.recharges.abandon([ID]), {"topupIds": [ID]}),
        ]

        for name, method, path, invoke, expected_body in calls:
            with self.subTest(name=name):
                invoke()
                request = urlopen.call_args.args[0]
                self.assertEqual(request.get_method(), method)
                self.assertEqual(request.full_url, f"https://example.test{path}")
                self.assertEqual(request.get_header("Authorization"), "Bearer kh_live_test")
                self.assertEqual(request.get_header("User-agent"), "kmerhosting-python/0.7.0")
                if method == "GET":
                    self.assertIsNone(request.get_header("Idempotency-key"))
                else:
                    self.assertTrue(request.get_header("Idempotency-key"))
                    if expected_body is not None:
                        self.assertEqual(json.loads(request.data.decode()), expected_body)

        self.assertEqual(urlopen.call_count, 49)

    @patch("kmerhosting.client.urllib.request.urlopen")
    def test_domain_search_uses_public_service_without_api_key(self, urlopen):
        urlopen.return_value = FakeResponse({"results": [{"domainName": "example.com"}, {"domainName": "example.cm"}]})
        client = KmerHostingClient(api_key="kh_live_test", domain_search_url="https://domain.example.test/")
        result = client.domains.search(["example.com", " example.cm "])
        self.assertEqual(len(result["results"]), 2)
        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_method(), "GET")
        self.assertEqual(request.full_url, "https://domain.example.test/api/domain-search?domains=example.com%2Cexample.cm")
        self.assertIsNone(request.get_header("Authorization"))
        with self.assertRaises(ValueError):
            client.domains.search([])
        with self.assertRaises(ValueError):
            client.domains.search([f"d{i}.com" for i in range(21)])

    @patch("kmerhosting.client.urllib.request.urlopen")
    def test_preserves_structured_api_errors(self, urlopen):
        error_body = {"error": {"code": "insufficient_scope", "message": "The scope is missing.", "request_id": "request-1"}}
        error = HTTPError("https://example.test/v1/account", 403, "Forbidden", {"X-Request-Id": "header-request"}, None)
        error.read = lambda: json.dumps(error_body).encode()
        urlopen.side_effect = error
        client = KmerHostingClient(api_key="kh_live_test", base_url="https://example.test")

        with self.assertRaises(KmerHostingError) as raised:
            client.account.get()
        self.assertEqual(raised.exception.status, 403)
        self.assertEqual(raised.exception.code, "insufficient_scope")
        self.assertEqual(raised.exception.request_id, "request-1")
        self.assertEqual(str(raised.exception), "The scope is missing.")

    @patch("kmerhosting.client.urllib.request.urlopen")
    def test_free_plans_stay_in_the_dashboard(self, urlopen):
        payload = {"error": {"code": "free_plan_dashboard_only", "message": "Free plans are managed in the Dashboard."}}
        urlopen.side_effect = _http_error(403, payload=payload)
        client = KmerHostingClient(api_key="kh_live_test", base_url="https://example.test")

        with self.assertRaises(KmerHostingError) as raised:
            client.lxc.set_auto_renew(ID, True)
        self.assertEqual(raised.exception.status, 403)
        self.assertEqual(raised.exception.code, FREE_PLAN_DASHBOARD_ONLY)
        self.assertNotIsInstance(raised.exception, RateLimitError)
        self.assertEqual(urlopen.call_count, 1)

    @patch("kmerhosting.client.urllib.request.urlopen")
    def test_generates_idempotency_key_when_omitted(self, urlopen):
        urlopen.return_value = FakeResponse()
        client = KmerHostingClient(api_key="kh_live_test", base_url="https://example.test")
        client.kvm.action(ID, "restart")
        self.assertRegex(urlopen.call_args.args[0].get_header("Idempotency-key"), r"^[0-9a-f-]{36}$")

    @patch("kmerhosting.client.urllib.request.urlopen")
    def test_normalizes_non_json_api_failures(self, urlopen):
        error = HTTPError("https://example.test/v1/account", 502, "Bad Gateway", {}, None)
        error.read = lambda: b"upstream unavailable"
        urlopen.side_effect = error
        client = KmerHostingClient(api_key="kh_live_test", base_url="https://example.test", max_attempts=1)

        with self.assertRaises(KmerHostingError) as raised:
            client.account.get()
        self.assertEqual(raised.exception.status, 502)
        self.assertEqual(raised.exception.code, "request_failed")


def _http_error(status, headers=None, payload=None):
    error = HTTPError("https://example.test/v1/account", status, "x", headers or {}, None)
    body = json.dumps(payload or {"error": {"code": "rate_limit_exceeded", "message": "slow down", "request_id": "r1"}}).encode()
    error.read = lambda: body
    return error


class RetryTests(unittest.TestCase):
    def make(self, **kwargs):
        self.waits = []
        return KmerHostingClient(api_key="kh_live_test", base_url="https://example.test", sleep=self.waits.append, **kwargs)

    @patch("kmerhosting.client.urllib.request.urlopen")
    def test_retries_429_with_retry_after_and_same_idempotency_key(self, urlopen):
        limited = {"Retry-After": "2", "X-RateLimit-Limit": "60", "X-RateLimit-Remaining": "0"}
        urlopen.side_effect = [_http_error(429, limited), _http_error(429, {"Retry-After": "1"}), FakeResponse()]
        client = self.make()
        client.kvm.action(ID, "restart")
        self.assertEqual(urlopen.call_count, 3)
        keys = {call.args[0].get_header("Idempotency-key") for call in urlopen.call_args_list}
        self.assertEqual(len(keys), 1)
        self.assertGreaterEqual(self.waits[0], 2.0)
        self.assertGreaterEqual(self.waits[1], 1.0)
        self.assertLess(self.waits[1], 2.0)

    @patch("kmerhosting.client.urllib.request.urlopen")
    def test_retries_gateway_errors_with_bounded_backoff(self, urlopen):
        urlopen.side_effect = [_http_error(502, payload={}), _http_error(503, payload={}), FakeResponse()]
        self.make().account.get()
        self.assertEqual(urlopen.call_count, 3)
        self.assertLessEqual(self.waits[0], 0.5)
        self.assertLessEqual(self.waits[1], 1.0)

    @patch("kmerhosting.client.urllib.request.urlopen")
    def test_raises_rate_limit_error_with_retry_after(self, urlopen):
        urlopen.side_effect = lambda *a, **k: (_ for _ in ()).throw(_http_error(429, {"Retry-After": "7", "X-RateLimit-Limit": "60", "X-RateLimit-Remaining": "0"}))
        with self.assertRaises(RateLimitError) as raised:
            self.make().account.get()
        self.assertEqual(urlopen.call_count, 3)
        self.assertEqual(raised.exception.retry_after, 7.0)
        self.assertEqual(raised.exception.limit, 60)
        self.assertEqual(raised.exception.code, "rate_limit_exceeded")
        self.assertIsInstance(raised.exception, KmerHostingError)

    @patch("kmerhosting.client.urllib.request.urlopen")
    def test_operation_quota_is_not_retried_and_carries_retry_after(self, urlopen):
        payload = {"error": {"code": "operation_quota_exceeded", "message": "Daily quota reached.", "request_id": "r2"}}
        urlopen.side_effect = lambda *a, **k: (_ for _ in ()).throw(_http_error(429, {"Retry-After": "3600"}, payload))
        with self.assertRaises(RateLimitError) as raised:
            self.make().call("billing.orders.pay", body={"token": "t"})
        self.assertEqual(urlopen.call_count, 1)
        self.assertEqual(self.waits, [])
        self.assertEqual(raised.exception.code, "operation_quota_exceeded")
        self.assertTrue(raised.exception.quota_exceeded)
        self.assertEqual(raised.exception.retry_after, 3600.0)
        self.assertEqual(raised.exception.request_id, "r2")

    @patch("kmerhosting.client.urllib.request.urlopen")
    def test_does_not_wait_longer_than_retry_max_delay(self, urlopen):
        urlopen.side_effect = lambda *a, **k: (_ for _ in ()).throw(_http_error(429, {"Retry-After": "120"}))
        with self.assertRaises(RateLimitError) as raised:
            self.make().account.get()
        self.assertEqual(urlopen.call_count, 1)
        self.assertEqual(self.waits, [])
        self.assertFalse(raised.exception.quota_exceeded)
        self.assertEqual(raised.exception.retry_after, 120.0)

    @patch("kmerhosting.client.urllib.request.urlopen")
    def test_does_not_retry_other_errors_and_can_be_disabled(self, urlopen):
        urlopen.side_effect = _http_error(403, payload={"error": {"code": "insufficient_scope", "message": "no"}})
        with self.assertRaises(KmerHostingError):
            self.make().account.get()
        self.assertEqual(urlopen.call_count, 1)
        urlopen.reset_mock()
        urlopen.side_effect = lambda *a, **k: (_ for _ in ()).throw(_http_error(429, {"Retry-After": "1"}))
        with self.assertRaises(RateLimitError):
            self.make(max_attempts=1).account.get()
        self.assertEqual(urlopen.call_count, 1)



class OperationTests(unittest.TestCase):
    @patch("kmerhosting.client.urllib.request.urlopen")
    def test_call_runs_any_operation_by_name(self, urlopen):
        urlopen.return_value = FakeResponse()
        client = KmerHostingClient(api_key="kh_live_test", base_url="https://example.test")

        client.call("lxc.instances.read", params={"serviceId": "a b/c"})
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "https://example.test/v1/lxc/instances/a%20b%2Fc")
        self.assertIsNone(request.get_header("Idempotency-key"))

        client.call("billing.orders.list", body={"status": "pending"})
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "https://example.test/v1/billing/orders?status=pending")
        self.assertIsNone(request.data)

        client.call("billing.orders.pay", body={"token": "t"})
        self.assertRegex(urlopen.call_args.args[0].get_header("Idempotency-key"), r"^[0-9a-f-]{36}$")

        with self.assertRaisesRegex(ValueError, "the field token is required"):
            client.call("billing.orders.pay")
        with self.assertRaisesRegex(ValueError, "the path parameter serviceId is missing"):
            client.call("lxc.instances.read")
        with self.assertRaisesRegex(ValueError, "Unknown KmerHosting operation"):
            client.call("no.such.operation")
        self.assertEqual(urlopen.call_count, 3)

    @patch("kmerhosting.client.urllib.request.urlopen")
    def test_public_operations_and_files(self, urlopen):
        response = FakeResponse()
        response.read = lambda: b"%PDF-1.7"
        urlopen.return_value = response
        client = KmerHostingClient(api_key="kh_live_test", base_url="https://example.test")
        client.call("health")
        self.assertIsNone(urlopen.call_args.args[0].get_header("Authorization"))
        pdf = client.call_raw("billing.documents.pdf", params={"documentId": "INV-1"})
        self.assertEqual(pdf.body, b"%PDF-1.7")
        self.assertEqual(urlopen.call_args.args[0].get_header("Authorization"), "Bearer kh_live_test")

    def test_operation_table_matches_the_openapi_copy(self):
        spec = json.loads((Path(__file__).resolve().parents[1] / "openapi" / "openapi.json").read_text())
        in_spec = sorted(
            f"{method.upper()} {path} {op.get('operationId')}"
            for path, methods in spec["paths"].items()
            for method, op in methods.items()
            if method in ("get", "post", "put", "patch", "delete")
        )
        self.assertEqual(sorted(f"{op.method} {op.path} {op.id}" for op in operations()), in_spec)
        self.assertIn("billing.orders.list", [op.name for op in operations_by_tag("billing")])
        self.assertTrue(find_operation("billing.orders.pay").spends_credit)
        self.assertFalse(find_operation("billing.recharges.create").spends_credit)

    def test_operations_kept_in_the_dashboard_are_gone(self):
        self.assertEqual(len(operations()), 240)
        for name in ("referral.attach", "support.tickets.rate", "billing.refunds.create", "partner.activate", "affiliate.payouts.request"):
            with self.subTest(name=name):
                self.assertIsNone(find_operation(name))
        usage = find_operation("lxc.usage")
        self.assertEqual((usage.method, usage.path, usage.scope), ("GET", "/v1/lxc/usage", "lxc:read"))
        self.assertIsNotNone(find_operation("billing.refunds.list"))

    def test_version(self):
        self.assertEqual(__version__, "0.7.0")


if __name__ == "__main__":
    unittest.main()
