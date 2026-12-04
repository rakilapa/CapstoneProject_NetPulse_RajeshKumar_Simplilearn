from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from .admin import DeviceAdmin
from .models import Device


def make_device(**overrides):
    values = {
        "device_id": "RTR-001",
        "device_name": "Chennai Core Router",
        "device_type": Device.DeviceType.ROUTER,
        "ip_address": "10.20.1.1",
        "location": "Chennai",
    }
    values.update(overrides)
    return Device.objects.create(**values)


class DeviceModelAdminTests(TestCase):
    def test_defaults_uniqueness_and_string_representation(self):
        device = make_device()
        self.assertEqual(device.status, Device.Status.ONLINE)
        self.assertEqual(str(device), "RTR-001 - Chennai Core Router")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Device.objects.create(
                    device_id=device.device_id,
                    device_name="Duplicate ID",
                    device_type=Device.DeviceType.ROUTER,
                    ip_address="10.20.1.2",
                    location="Chennai",
                )

    def test_admin_registration_and_configuration(self):
        self.assertIn(Device, admin.site._registry)
        device_admin = admin.site._registry[Device]
        self.assertIsInstance(device_admin, DeviceAdmin)
        self.assertEqual(
            device_admin.list_display,
            (
                "device_id",
                "device_name",
                "device_type",
                "ip_address",
                "status",
                "location",
            ),
        )
        self.assertEqual(device_admin.search_fields, ("device_id", "device_name", "ip_address"))
        self.assertEqual(device_admin.list_filter, ("device_type", "status"))
        self.assertEqual(device_admin.ordering, ("device_id",))

    def test_admin_device_crud_pages(self):
        user = get_user_model().objects.create_user(
            username="admin-test",
            is_staff=True,
            is_superuser=True,
        )
        self.client.force_login(user)
        changelist = self.client.get("/admin/devices/device/")
        add_page = self.client.get("/admin/devices/device/add/")
        self.assertEqual(changelist.status_code, 200)
        self.assertContains(changelist, "Add device")
        self.assertEqual(add_page.status_code, 200)

        response = self.client.post(
            "/admin/devices/device/add/",
            {
                "device_id": "ADM-001",
                "device_name": "Admin Created Router",
                "device_type": Device.DeviceType.ROUTER,
                "ip_address": "10.30.1.1",
                "status": Device.Status.ONLINE,
                "location": "Chennai",
                "_save": "Save",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Device.objects.filter(device_id="ADM-001").exists())


class DashboardInventoryTests(TestCase):
    def test_dashboard_counts_are_database_backed(self):
        make_device()
        make_device(
            device_id="SWT-002",
            device_name="Bengaluru Switch",
            device_type=Device.DeviceType.SWITCH,
            ip_address="10.20.2.1",
            status=Device.Status.OFFLINE,
            location="Bengaluru",
        )
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_devices"], 2)
        self.assertEqual(response.context["online_devices"], 1)
        self.assertEqual(response.context["offline_devices"], 1)
        self.assertEqual(response.context["location_count"], 2)

    def test_inventory_and_admin_add_link(self):
        make_device()
        response = self.client.get("/devices/")
        self.assertContains(response, "Chennai Core Router")
        self.assertContains(response, "/admin/devices/device/add/")
        self.assertContains(response, "Created")

    def test_search_matches_name_id_ip_or_location(self):
        make_device()
        make_device(
            device_id="SRV-003",
            device_name="Bengaluru Application Server",
            device_type=Device.DeviceType.SERVER,
            ip_address="10.20.3.9",
            location="Bengaluru",
        )
        for query, expected_id in (
            ("Core", "RTR-001"),
            ("SRV-003", "SRV-003"),
            ("10.20.3.9", "SRV-003"),
            ("Bengaluru", "SRV-003"),
        ):
            with self.subTest(query=query):
                response = self.client.get("/devices/", {"q": query})
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, expected_id)
                self.assertEqual(len(response.context["devices"]), 1)

    def test_type_status_and_combined_filters(self):
        make_device()
        make_device(
            device_id="SWT-002",
            device_name="Chennai Access Switch",
            device_type=Device.DeviceType.SWITCH,
            ip_address="10.20.1.2",
            status=Device.Status.OFFLINE,
        )
        response = self.client.get(
            "/devices/",
            {"device_type": Device.DeviceType.SWITCH, "status": Device.Status.OFFLINE},
        )
        self.assertEqual(len(response.context["devices"]), 1)
        self.assertEqual(response.context["devices"][0].device_id, "SWT-002")

    def test_empty_state_and_clear_filters(self):
        response = self.client.get("/devices/", {"q": "missing"})
        self.assertContains(response, "No devices match these filters.")
        self.assertContains(response, 'href="/devices/"')
        self.assertContains(self.client.get("/"), "Total devices")


class SeedDevicesCommandTests(TestCase):
    def test_seed_creates_expected_distribution_and_is_idempotent(self):
        output = StringIO()
        call_command("seed_devices", stdout=output)
        self.assertIn("15 created, 0 already existed, 15 total devices", output.getvalue())
        self.assertEqual(Device.objects.count(), 15)
        self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
        self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 4)
        self.assertEqual(
            Device.objects.values("location").distinct().count(),
            5,
        )
        for device_type in Device.DeviceType.values:
            self.assertEqual(Device.objects.filter(device_type=device_type).count(), 5)

        output = StringIO()
        call_command("seed_devices", stdout=output)
        self.assertIn("0 created, 15 already existed, 15 total devices", output.getvalue())
        self.assertEqual(Device.objects.count(), 15)

    def test_seed_preserves_existing_learner_record(self):
        existing = make_device(
            device_id="RTR-CHN-001",
            device_name="Learner's custom router",
            ip_address="10.99.1.9",
            status=Device.Status.OFFLINE,
            location="Learner lab",
        )
        output = StringIO()
        call_command("seed_devices", stdout=output)
        existing.refresh_from_db()
        self.assertEqual(existing.device_name, "Learner's custom router")
        self.assertEqual(existing.ip_address, "10.99.1.9")
        self.assertEqual(existing.status, Device.Status.OFFLINE)
        self.assertEqual(existing.location, "Learner lab")
        self.assertEqual(Device.objects.count(), 15)
        self.assertIn("14 created, 1 already existed, 15 total devices", output.getvalue())
