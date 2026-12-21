import hashlib
import hmac
import json
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import EmailVerificationToken
from apps.cart.models import Cart, Coupon, Wishlist
from apps.core.validators import validate_image_file, validate_model_file
from apps.orders.models import Order
from apps.payments.services import verify_razorpay_signature, verify_webhook_signature
from apps.products.models import Category, Product, Review


@override_settings(MONGODB_URI="", MONGODB_ASYNC_LOGGING=False)
class OptivaPlatformTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.staff = User.objects.create_superuser(
            username="staff_admin", email="staff@optiva.tech", password="StrongPassword@123"
        )
        self.customer = User.objects.create_user(
            username="buyer1", email="buyer1@optiva.tech", password="StrongPassword@123",
            first_name="Kiran", last_name="Rao",
        )
        self.category = Category.objects.create(
            name="Spatial Headsets", slug="spatial-headsets", tagline="Next-gen headsets"
        )
        self.product = Product.objects.create(
            category=self.category,
            name="OPTIVA Vision Test Pro",
            sku="OPV-TEST-01",
            tagline="Pure optical precision",
            short_description="Test flagship spatial headset",
            description="Full description for testing",
            price=Decimal("100000.00"),
            compare_at_price=Decimal("120000.00"),
            stock=10,
            is_featured=True,
            is_new_arrival=True,
            archetype="headset",
            specifications={"Display": "Dual 4K Micro-OLED"},
        )
        self.coupon = Coupon.objects.create(
            code="OPTIVA10",
            discount_type="percent",
            discount_value=Decimal("10.00"),
            min_order_amount=Decimal("10000.00"),
            max_discount_amount=Decimal("15000.00"),
            is_active=True,
        )

    def test_public_pages_render_200(self):
        urls = [
            reverse("core:home"),
            reverse("core:explore"),
            reverse("core:technology"),
            reverse("core:innovation"),
            reverse("core:experience"),
            reverse("core:about"),
            reverse("core:contact"),
            reverse("core:privacy"),
            reverse("core:terms"),
            reverse("products:list"),
            reverse("products:categories"),
            reverse("products:compare"),
            reverse("products:detail", kwargs={"slug": self.product.slug}),
            reverse("assistant:home"),
            reverse("accounts:login"),
            reverse("accounts:register"),
            reverse("cart:view"),
            reverse("orders:tracking"),
        ]
        for url in urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Expected 200 for {url}, got {resp.status_code}")

    def test_rbac_protects_admin_and_media_studio(self):
        protected = [
            reverse("analytics:dashboard"),
            reverse("analytics:analytics"),
            reverse("analytics:manage_products"),
            reverse("media_studio:home"),
        ]
        # Anonymous redirects to login
        for url in protected:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302)
            self.assertIn("/accounts/login/", resp["Location"])

        # Customer redirected to home (forbidden)
        self.client.force_login(self.customer)
        for url in protected:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302)
            self.assertEqual(resp["Location"], reverse("core:home"))

        # Staff allowed on all Control Center & Media Studio pages
        self.client.force_login(self.staff)
        staff_pages = protected + [
            reverse("analytics:product_create"),
            reverse("analytics:product_edit", kwargs={"pk": self.product.id}),
            reverse("analytics:manage_categories"),
            reverse("analytics:manage_orders"),
            reverse("analytics:manage_customers"),
            reverse("analytics:manage_payments"),
            reverse("analytics:manage_coupons"),
            reverse("analytics:manage_content"),
            reverse("media_studio:product_media", kwargs={"product_id": self.product.id}),
            reverse("accounts:profile"),
            reverse("accounts:addresses"),
            reverse("orders:history"),
            reverse("cart:wishlist"),
        ]
        for url in staff_pages:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Staff failed to access {url}")

    def test_cart_coupon_and_cod_checkout_flow(self):
        self.client.force_login(self.customer)
        # Add to cart
        resp = self.client.post(
            reverse("cart:add", kwargs={"product_id": self.product.id}),
            {"quantity": 2, "selected_finish": "Titanium Silver"},
        )
        self.assertEqual(resp.status_code, 302)
        cart = Cart.objects.get(user=self.customer)
        self.assertEqual(cart.item_count, 2)
        self.assertEqual(cart.subtotal, Decimal("200000.00"))

        # Apply coupon (10% capped at 15000)
        self.client.post(reverse("cart:apply_coupon"), {"code": "OPTIVA10"})
        cart.refresh_from_db()
        self.assertEqual(cart.discount_amount, Decimal("15000.00"))
        self.assertEqual(cart.grand_total, Decimal("185000.00"))

        # Checkout with COD
        resp = self.client.post(
            reverse("orders:checkout"),
            {
                "full_name": "Kiran Rao",
                "email": "buyer1@optiva.tech",
                "phone": "+91 98765 11111",
                "shipping_line1": "10 MG Road",
                "shipping_city": "Bengaluru",
                "shipping_state": "Karnataka",
                "shipping_postal_code": "560001",
                "shipping_country": "India",
                "payment_method": "cod",
            },
        )
        self.assertEqual(resp.status_code, 302)
        order = Order.objects.get(user=self.customer)
        self.assertEqual(order.status, "confirmed")
        self.assertEqual(order.payment_status, "cod")
        self.assertEqual(order.total_amount, Decimal("185000.00"))

        # Stock decremented
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 8)
        self.assertEqual(self.product.sold_count, 2)

        # Confirmation, tracking & invoice accessible
        self.assertEqual(self.client.get(reverse("orders:confirmation", kwargs={"order_number": order.order_number})).status_code, 200)
        self.assertEqual(self.client.get(f"{reverse('orders:tracking')}?order_number={order.order_number}").status_code, 200)
        self.assertEqual(self.client.get(reverse("orders:invoice", kwargs={"order_number": order.order_number})).status_code, 200)

    def test_wishlist_review_and_email_verification(self):
        self.client.force_login(self.customer)
        # Wishlist toggle
        resp = self.client.post(
            reverse("cart:toggle_wishlist", kwargs={"product_id": self.product.id}),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(Wishlist.objects.filter(user=self.customer, product=self.product).exists())

        # Product review
        self.client.post(
            reverse("products:add_review", kwargs={"slug": self.product.slug}),
            {"rating": 5, "title": "Phenomenal", "comment": "Super crisp optics!"},
        )
        self.assertTrue(Review.objects.filter(product=self.product, user=self.customer).exists())
        self.assertEqual(self.product.average_rating, 5.0)

        # Email verification token
        token = EmailVerificationToken.objects.create(user=self.customer)
        self.client.get(reverse("accounts:verify_email", kwargs={"token": token.token}))
        self.customer.profile.refresh_from_db()
        self.assertTrue(self.customer.profile.email_verified)

    @override_settings(RAZORPAY_KEY_SECRET="test_secret_key", RAZORPAY_WEBHOOK_SECRET="test_webhook_secret")
    def test_razorpay_hmac_and_webhook_verification(self):
        sig = hmac.new(b"test_secret_key", b"order_123|pay_456", hashlib.sha256).hexdigest()
        self.assertTrue(verify_razorpay_signature("order_123", "pay_456", sig))
        self.assertFalse(verify_razorpay_signature("order_123", "pay_456", "tampered"))

        body = json.dumps({"event": "payment.captured", "payload": {"payment": {"entity": {"order_id": "none", "id": "p1"}}}}).encode()
        wh_sig = hmac.new(b"test_webhook_secret", body, hashlib.sha256).hexdigest()
        self.assertTrue(verify_webhook_signature(body, wh_sig))
        self.assertFalse(verify_webhook_signature(body, "bad"))

        resp = self.client.post(reverse("payments:webhook"), data=body, content_type="application/json", HTTP_X_RAZORPAY_SIGNATURE="bad")
        self.assertEqual(resp.status_code, 400)
        resp_ok = self.client.post(reverse("payments:webhook"), data=body, content_type="application/json", HTTP_X_RAZORPAY_SIGNATURE=wh_sig)
        self.assertEqual(resp_ok.status_code, 200)

    def test_rest_api_and_ai_assistant_fallback(self):
        resp_products = self.client.get("/api/products/")
        self.assertEqual(resp_products.status_code, 200)
        self.assertGreaterEqual(resp_products.json()["count"], 1)

        resp_cats = self.client.get("/api/categories/")
        self.assertEqual(resp_cats.status_code, 200)

        resp_cart = self.client.get("/api/cart/summary/")
        self.assertEqual(resp_cart.status_code, 200)

        resp_ai = self.client.post(
            "/api/assistant/chat/",
            data=json.dumps({"message": "Recommend a headset under 150000"}),
            content_type="application/json",
        )
        self.assertEqual(resp_ai.status_code, 200)
        data = resp_ai.json()
        self.assertTrue(data["ok"])
        self.assertIn("OPTIVA Vision Test Pro", data["reply"])
        self.assertGreaterEqual(len(data["suggested_products"]), 1)

    def test_file_upload_security_validators(self):
        bad_img = SimpleUploadedFile("malware.exe", b"mz", content_type="application/octet-stream")
        with self.assertRaises(ValidationError):
            validate_image_file(bad_img)

        bad_model = SimpleUploadedFile("script.js", b"alert(1)", content_type="application/javascript")
        with self.assertRaises(ValidationError):
            validate_model_file(bad_model)

        good_model = SimpleUploadedFile("headset.glb", b"glTF", content_type="model/gltf-binary")
        validate_model_file(good_model)  # Should pass

    def test_optiva_os_companion_app_end_to_end(self):
        # Guest preview renders 200
        self.assertEqual(self.client.get(reverse("optiva_app:home")).status_code, 200)
        self.assertEqual(self.client.get(reverse("optiva_app:cinema")).status_code, 200)
        self.assertEqual(self.client.get(reverse("optiva_app:studio_3d")).status_code, 200)

        # Authenticated access to all app views
        self.client.force_login(self.customer)
        for name in ("home", "devices", "workspace", "cinema", "studio_3d", "cloud", "meetings", "assistant", "settings"):
            resp = self.client.get(reverse(f"optiva_app:{name}"))
            self.assertEqual(resp.status_code, 200, f"OPTIVA App page failed: {name}")

        # Spatial workspace create + move API
        resp_ws = self.client.post(
            reverse("optiva_app:workspace_api"),
            data=json.dumps({"action": "create", "title": "Studio Board", "content": "Test note"}),
            content_type="application/json",
        )
        self.assertEqual(resp_ws.status_code, 200)
        self.assertTrue(resp_ws.json()["ok"])
        win_id = resp_ws.json()["id"]
        resp_mv = self.client.post(
            reverse("optiva_app:workspace_api"),
            data=json.dumps({"action": "move", "id": win_id, "x": 140, "y": 120}),
            content_type="application/json",
        )
        self.assertEqual(resp_mv.status_code, 200)

        # Cloud upload + theme toggle API
        test_doc = SimpleUploadedFile("spec.txt", b"OPTIVA specs", content_type="text/plain")
        resp_up = self.client.post(
            reverse("optiva_app:cloud"),
            {"action": "upload", "title": "Spec Sheet", "folder": "Documents", "file": test_doc},
        )
        self.assertEqual(resp_up.status_code, 302)

        resp_theme = self.client.post(
            reverse("optiva_app:toggle_theme"),
            data=json.dumps({"theme": "light"}),
            content_type="application/json",
        )
        self.assertEqual(resp_theme.status_code, 200)
        self.assertEqual(resp_theme.json()["theme"], "light")
        self.customer.app_preferences.refresh_from_db()
        self.assertEqual(self.customer.app_preferences.theme, "light")

    def test_mobile_rest_api_token_flow(self):
        # 1. Login and obtain token
        r_login = self.client.post(
            "/api/mobile/auth/login/",
            data=json.dumps({"username": "buyer1", "password": "StrongPassword@123"}),
            content_type="application/json",
        )
        self.assertEqual(r_login.status_code, 200)
        token = r_login.json()["token"]
        auth = {"HTTP_AUTHORIZATION": f"Token {token}"}

        # 2. Dashboard, devices, workspace, cinema, products
        self.assertEqual(self.client.get("/api/mobile/dashboard/", **auth).status_code, 200)
        r_dev = self.client.post(
            "/api/mobile/devices/",
            data=json.dumps({"name": "Mobile Vision", "device_type": "headset"}),
            content_type="application/json",
            **auth,
        )
        self.assertEqual(r_dev.status_code, 201)
        self.assertEqual(
            self.client.post(
                "/api/mobile/workspace/",
                data=json.dumps({"title": "Mobile Note", "content": "Synced"}),
                content_type="application/json",
                **auth,
            ).status_code,
            201,
        )
        self.assertEqual(self.client.get("/api/mobile/cinema/").status_code, 200)
        self.assertEqual(self.client.get("/api/mobile/products/").status_code, 200)

        # 3. Mobile cart + checkout + order history
        self.client.post(
            "/api/mobile/cart/",
            data=json.dumps({"action": "add", "product_id": self.product.id, "quantity": 1}),
            content_type="application/json",
            **auth,
        )
        r_co = self.client.post(
            "/api/mobile/checkout/",
            data=json.dumps({"payment_method": "cod"}),
            content_type="application/json",
            **auth,
        )
        self.assertEqual(r_co.status_code, 200)
        self.assertTrue(r_co.json()["order_number"].startswith("OPT-"))
        self.assertEqual(len(self.client.get("/api/mobile/orders/", **auth).json()["orders"]), 1)

        # 4. Theme update & AI chat
        self.assertEqual(
            self.client.patch(
                "/api/mobile/auth/me/",
                data=json.dumps({"theme": "light"}),
                content_type="application/json",
                **auth,
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                "/api/mobile/assistant/chat/",
                data=json.dumps({"message": "Recommend a headset"}),
                content_type="application/json",
            ).status_code,
            200,
        )

    @override_settings(MONGODB_URI="")
    def test_mongodb_unconfigured_and_healthz(self):
        from apps.core.mongodb import check_mongo_health, close_mongo_client, is_mongodb_configured

        close_mongo_client()
        self.assertFalse(is_mongodb_configured())
        h = check_mongo_health()
        self.assertFalse(h["configured"])
        self.assertFalse(h["connected"])

        r = self.client.get("/healthz/")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["database"], "connected")
        self.assertIn("mongodb", data)

    @override_settings(MONGODB_URI="mongodb+srv://<username>:<password>@<cluster-host>/optiva?retryWrites=true&w=majority")
    def test_mongodb_placeholder_uri_rejected_safely(self):
        from apps.core.mongodb import check_mongo_health, is_mongodb_configured

        self.assertFalse(is_mongodb_configured())
        h = check_mongo_health()
        self.assertFalse(h["configured"])
        self.assertFalse(h["connected"])
        self.assertNotIn("<password>", h["message"])

    def test_mongodb_store_crud_and_failure_isolation(self):
        from unittest.mock import patch

        from apps.core import mongo_store
        from apps.core.mongodb import COLL_ACTIVITY_EVENTS

        # 1. Allowlist rejects unknown collections
        with self.assertRaises(ValueError):
            mongo_store.insert_document("unauthorized_collection", {"x": 1})

        # 2. In-memory mock collection verifying insert, read, update, delete + timestamps
        class FakeResult:
            def __init__(self, **kw):
                self.__dict__.update(kw)

        class FakeColl:
            def __init__(self):
                self.rows = []

            def insert_one(self, doc):
                doc = dict(doc)
                doc["_id"] = f"id_{len(self.rows)+1}"
                self.rows.append(doc)
                return FakeResult(inserted_id=doc["_id"])

            def find_one(self, query):
                for r in self.rows:
                    if all(r.get(k) == v for k, v in query.items()):
                        return dict(r)
                return None

            def update_one(self, query, update):
                for r in self.rows:
                    if all(r.get(k) == v for k, v in query.items()):
                        r.update(update.get("$set", {}))
                        return FakeResult(modified_count=1)
                return FakeResult(modified_count=0)

            def delete_one(self, query):
                for idx, r in enumerate(self.rows):
                    if all(r.get(k) == v for k, v in query.items()):
                        self.rows.pop(idx)
                        return FakeResult(deleted_count=1)
                return FakeResult(deleted_count=0)

        fake = FakeColl()
        with patch.object(mongo_store, "get_collection", return_value=fake):
            ins_id = mongo_store.insert_document(
                COLL_ACTIVITY_EVENTS, {"event_type": "test_event", "user_id": 1}
            )
            self.assertEqual(ins_id, "id_1")
            doc = mongo_store.find_one_document(COLL_ACTIVITY_EVENTS, {"event_type": "test_event"})
            self.assertIsNotNone(doc)
            self.assertIn("created_at", doc)
            self.assertIn("updated_at", doc)

            modified = mongo_store.update_document(
                COLL_ACTIVITY_EVENTS, {"event_type": "test_event"}, {"status": "updated"}
            )
            self.assertEqual(modified, 1)
            updated = mongo_store.find_one_document(COLL_ACTIVITY_EVENTS, {"event_type": "test_event"})
            self.assertEqual(updated["status"], "updated")

            deleted = mongo_store.delete_document(COLL_ACTIVITY_EVENTS, {"event_type": "test_event"})
            self.assertEqual(deleted, 1)
            self.assertIsNone(mongo_store.find_one_document(COLL_ACTIVITY_EVENTS, {"event_type": "test_event"}))

        # 3. Failure isolation: driver exception never crashes Django callers
        class BrokenColl:
            def insert_one(self, doc):
                raise RuntimeError("Simulated MongoDB outage")

            def find_one(self, query):
                raise RuntimeError("Simulated MongoDB outage")

        with patch.object(mongo_store, "get_collection", return_value=BrokenColl()):
            self.assertIsNone(mongo_store.insert_document(COLL_ACTIVITY_EVENTS, {"event_type": "x"}))
            self.assertIsNone(mongo_store.find_one_document(COLL_ACTIVITY_EVENTS, {"event_type": "x"}))

    @override_settings(MONGODB_URI="mongodb+srv://user:secret_pw_123@example.mongodb.net/optiva?retryWrites=true&w=majority")
    def test_mongodb_dns_configuration_error_sanitized(self):
        from unittest.mock import patch
        from pymongo.errors import ConfigurationError

        from apps.core.mongodb import check_mongo_health, close_mongo_client

        close_mongo_client()
        with patch(
            "pymongo.MongoClient",
            side_effect=ConfigurationError("The DNS operation timed out: secret_pw_123"),
        ) as mock_client:
            h = check_mongo_health()
        # Should have retried once for transient SRV DNS timeout
        self.assertEqual(mock_client.call_count, 2)
        self.assertTrue(h["configured"])
        self.assertFalse(h["connected"])
        self.assertIn("DNS SRV/TXT", h["message"])
        self.assertNotIn("secret_pw_123", h["message"])
        self.assertNotIn("pymongo[srv]", h["message"])
        close_mongo_client()

    @override_settings(
        MONGODB_URI="mongodb+srv://u:p@example.mongodb.net/optiva",
        MONGODB_ASYNC_LOGGING=False,
    )
    def test_mongo_store_pii_scrubbing_and_dedupe(self):
        from unittest.mock import patch

        from apps.core import mongo_store
        from apps.core.mongodb import (
            COLL_ACTIVITY_EVENTS,
            COLL_AI_CONVERSATIONS,
            COLL_AI_INTERACTIONS,
            COLL_ANALYTICS_EVENTS,
        )

        mongo_store.clear_dedupe_cache()

        # 1. PII / secret scrubbing
        cleaned = mongo_store.sanitize_metadata(
            {
                "source": "web",
                "product_id": 42,
                "password": "should_be_removed",
                "token": "tok_abc",
                "api_key": "key_xyz",
                "email": "user@example.com",
                "phone": "+919999999999",
                "shipping_address": "123 Secret St",
                "card_number": "4111-1111",
                "cvv": "999",
                "razorpay_signature": "sig_123",
                "session_key": "dj_sess_123",
            }
        )
        self.assertEqual(cleaned, {"source": "web", "product_id": 42})

        # 2. In-memory multi-collection store supporting upsert=True + $setOnInsert
        class FakeRes:
            def __init__(self, upserted_id=None, inserted_id=None, modified_count=0):
                self.upserted_id = upserted_id
                self.inserted_id = inserted_id
                self.modified_count = modified_count

        class FakeStoreColl:
            def __init__(self):
                self.rows = []

            def insert_one(self, doc):
                d = dict(doc)
                d["_id"] = f"id_{len(self.rows)+1}"
                self.rows.append(d)
                return FakeRes(inserted_id=d["_id"])

            def find_one(self, query):
                for r in self.rows:
                    if all(r.get(k) == v for k, v in query.items()):
                        return dict(r)
                return None

            def update_one(self, query, update, upsert=False):
                for r in self.rows:
                    if all(r.get(k) == v for k, v in query.items()):
                        if "$set" in update:
                            r.update(update["$set"])
                            return FakeRes(modified_count=1)
                        return FakeRes(modified_count=0)
                if upsert:
                    d = {}
                    d.update(update.get("$setOnInsert", {}))
                    d.update(update.get("$set", {}))
                    d["_id"] = f"id_{len(self.rows)+1}"
                    self.rows.append(d)
                    return FakeRes(upserted_id=d["_id"])
                return FakeRes(modified_count=0)

        stores = {name: FakeStoreColl() for name in mongo_store.ALLOWED_COLLECTIONS}
        with patch.object(mongo_store, "get_collection", side_effect=lambda name: stores[name]):
            # Upsert conversation twice with same session_id -> exactly 1 doc
            c1 = mongo_store.log_ai_conversation("sess-abc", 1, "First title", {"source": "web"})
            c2 = mongo_store.log_ai_conversation("sess-abc", 1, "Updated title", {"source": "web"})
            self.assertEqual(c1, c2)
            self.assertEqual(len(stores[COLL_AI_CONVERSATIONS].rows), 1)
            self.assertEqual(stores[COLL_AI_CONVERSATIONS].rows[0]["title"], "Updated title")

            # Dedupe key prevents duplicate interactions
            i1 = mongo_store.log_ai_interaction("sess-abc", 1, "user", "Hi", dedupe_key="k1")
            i2 = mongo_store.log_ai_interaction("sess-abc", 1, "user", "Hi", dedupe_key="k1")
            self.assertEqual(i1, i2)
            self.assertEqual(len(stores[COLL_AI_INTERACTIONS].rows), 1)

            # In-process TTL dedupe suppresses rapid duplicate activity & analytics events
            a1 = mongo_store.log_user_activity("user_login", 1, {"source": "web", "password": "secret"})
            a2 = mongo_store.log_user_activity("user_login", 1, {"source": "web", "password": "secret"})
            self.assertIsNotNone(a1)
            self.assertIsNone(a2)
            self.assertEqual(len(stores[COLL_ACTIVITY_EVENTS].rows), 1)
            self.assertNotIn("password", stores[COLL_ACTIVITY_EVENTS].rows[0]["metadata"])

            n1 = mongo_store.log_analytics_event("purchase", "/orders/", 1, {"order_number": "OPT-1"}, dedupe_key="purchase:OPT-1")
            n2 = mongo_store.log_analytics_event("purchase", "/payments/", 1, {"order_number": "OPT-1"}, dedupe_key="purchase:OPT-1")
            self.assertEqual(n1, n2)
            self.assertEqual(len(stores[COLL_ANALYTICS_EVENTS].rows), 1)

        mongo_store.clear_dedupe_cache()

    @override_settings(
        MONGODB_URI="mongodb+srv://u:p@example.mongodb.net/optiva",
        MONGODB_ASYNC_LOGGING=False,
    )
    def test_phase2_application_hooks_and_outage_isolation(self):
        from unittest.mock import patch

        from apps.core import mongo_store
        from apps.core.mongodb import (
            COLL_ACTIVITY_EVENTS,
            COLL_AI_CONVERSATIONS,
            COLL_AI_INTERACTIONS,
            COLL_ANALYTICS_EVENTS,
        )

        mongo_store.clear_dedupe_cache()
        captured = {name: [] for name in mongo_store.ALLOWED_COLLECTIONS}

        class CapRes:
            def __init__(self, idx):
                self.inserted_id = idx
                self.upserted_id = idx

        class CapColl:
            def __init__(self, name):
                self.name = name

            def insert_one(self, doc):
                captured[self.name].append(dict(doc))
                return CapRes(f"id_{len(captured[self.name])}")

            def find_one(self, query):
                for r in captured[self.name]:
                    if all(r.get(k) == v for k, v in query.items()):
                        return dict(r)
                return None

            def update_one(self, query, update, upsert=False):
                for r in captured[self.name]:
                    if all(r.get(k) == v for k, v in query.items()):
                        if "$set" in update:
                            r.update(update["$set"])
                        return CapRes(None)
                if upsert:
                    d = {}
                    d.update(update.get("$setOnInsert", {}))
                    d.update(update.get("$set", {}))
                    captured[self.name].append(d)
                    return CapRes(f"id_{len(captured[self.name])}")
                return CapRes(None)

        cap_colls = {name: CapColl(name) for name in mongo_store.ALLOWED_COLLECTIONS}
        with patch.object(mongo_store, "get_collection", side_effect=lambda n: cap_colls[n]):
            # Web AI chat + reset
            r_ai = self.client.post(
                "/api/assistant/chat/",
                data=json.dumps({"message": "Recommend a flagship headset"}),
                content_type="application/json",
            )
            self.assertEqual(r_ai.status_code, 200)
            ai_data = r_ai.json()
            self.assertEqual(
                set(ai_data.keys()),
                {"ok", "conversation_id", "reply", "provider", "suggested_products"},
            )
            r_rst = self.client.post("/api/assistant/reset/")
            self.assertEqual(r_rst.status_code, 200)
            self.assertEqual(r_rst.json(), {"ok": True})

            # Mobile AI chat (exact existing response keys preserved)
            r_mob_ai = self.client.post(
                "/api/mobile/assistant/chat/",
                data=json.dumps({"message": "Compare audio"}),
                content_type="application/json",
            )
            self.assertEqual(r_mob_ai.status_code, 200)
            self.assertEqual(
                set(r_mob_ai.json().keys()),
                {"ok", "reply", "provider", "suggested_products"},
            )

            # Mobile login + product browse + cart + wishlist + COD checkout
            r_login = self.client.post(
                "/api/mobile/auth/login/",
                data=json.dumps({"username": "buyer1", "password": "StrongPassword@123"}),
                content_type="application/json",
            )
            self.assertEqual(r_login.status_code, 200)
            token = r_login.json()["token"]
            auth = {"HTTP_AUTHORIZATION": f"Token {token}"}

            self.client.force_login(self.customer)
            self.assertEqual(self.client.get(reverse("products:list") + "?q=Vision").status_code, 200)
            self.assertEqual(self.client.get(self.product.get_absolute_url()).status_code, 200)
            self.client.post(reverse("cart:add", kwargs={"product_id": self.product.id}), {"quantity": 1})
            self.client.post(reverse("cart:toggle_wishlist", kwargs={"product_id": self.product.id}))
            self.client.post(
                "/api/mobile/cart/",
                data=json.dumps({"action": "add", "product_id": self.product.id, "quantity": 1}),
                content_type="application/json",
                **auth,
            )
            r_co = self.client.post(
                "/api/mobile/checkout/",
                data=json.dumps({"payment_method": "cod"}),
                content_type="application/json",
                **auth,
            )
            self.assertEqual(r_co.status_code, 200)
            self.client.get(reverse("accounts:logout"))

        # Confirm all 4 collections received real app events
        self.assertGreaterEqual(len(captured[COLL_AI_CONVERSATIONS]), 2)
        self.assertGreaterEqual(len(captured[COLL_AI_INTERACTIONS]), 4)
        act_types = {d["event_type"] for d in captured[COLL_ACTIVITY_EVENTS]}
        self.assertTrue({"ai_conversation_reset", "user_login", "add_to_cart", "wishlist_added", "order_placed", "user_logout"}.issubset(act_types))
        an_types = {d["event_type"] for d in captured[COLL_ANALYTICS_EVENTS]}
        self.assertTrue({"ai_query", "page_view", "search", "product_view", "add_to_cart", "purchase"}.issubset(an_types))

        # Verify no passwords, tokens, emails, phones, or session_keys leaked anywhere
        serialized_all = json.dumps(captured, default=str).lower()
        for forbidden in ("strongpassword@123", token.lower(), "buyer1@optiva.tech", "session_key"):
            self.assertNotIn(forbidden, serialized_all)

        # Outage isolation: even when MongoDB raises RuntimeError, app endpoints still succeed
        mongo_store.clear_dedupe_cache()
        class DeadColl:
            def insert_one(self, doc):
                raise RuntimeError("Atlas unreachable")
            def update_one(self, q, u, upsert=False):
                raise RuntimeError("Atlas unreachable")
            def find_one(self, q):
                raise RuntimeError("Atlas unreachable")

        with patch.object(mongo_store, "get_collection", return_value=DeadColl()):
            self.assertEqual(self.client.get(reverse("products:list")).status_code, 200)
            self.assertEqual(
                self.client.post(
                    "/api/assistant/chat/",
                    data=json.dumps({"message": "Still works?"}),
                    content_type="application/json",
                ).status_code,
                200,
            )
            self.assertEqual(
                self.client.post(
                    "/api/mobile/auth/login/",
                    data=json.dumps({"username": "buyer1", "password": "StrongPassword@123"}),
                    content_type="application/json",
                ).status_code,
                200,
            )
        mongo_store.clear_dedupe_cache()
