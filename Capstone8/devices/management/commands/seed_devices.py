from django.core.management.base import BaseCommand

from devices.models import Device


DEVICES = [
    ("RTR-CHN-001", "Chennai Core Router", "Router", "10.8.1.1", "Online", "Chennai"),
    ("RTR-BLR-001", "Bengaluru Edge Router", "Router", "10.8.2.1", "Online", "Bengaluru"),
    ("RTR-HYD-001", "Hyderabad Campus Router", "Router", "10.8.3.1", "Offline", "Hyderabad"),
    ("RTR-CBE-001", "Coimbatore Branch Router", "Router", "10.8.4.1", "Online", "Coimbatore"),
    ("RTR-MUM-001", "Mumbai Gateway Router", "Router", "10.8.5.1", "Online", "Mumbai"),
    ("SWT-CHN-001", "Chennai Distribution Switch", "Switch", "10.8.1.21", "Online", "Chennai"),
    ("SWT-BLR-001", "Bengaluru Access Switch", "Switch", "10.8.2.21", "Online", "Bengaluru"),
    ("SWT-HYD-001", "Hyderabad Core Switch", "Switch", "10.8.3.21", "Online", "Hyderabad"),
    ("SWT-CBE-001", "Coimbatore Floor Switch", "Switch", "10.8.4.21", "Offline", "Coimbatore"),
    ("SWT-MUM-001", "Mumbai Distribution Switch", "Switch", "10.8.5.21", "Online", "Mumbai"),
    ("SRV-CHN-001", "Chennai Application Server", "Server", "10.8.1.101", "Offline", "Chennai"),
    ("SRV-BLR-001", "Bengaluru Database Server", "Server", "10.8.2.101", "Online", "Bengaluru"),
    ("SRV-HYD-001", "Hyderabad Monitoring Server", "Server", "10.8.3.101", "Offline", "Hyderabad"),
    ("SRV-CBE-001", "Coimbatore Backup Server", "Server", "10.8.4.101", "Online", "Coimbatore"),
    ("SRV-MUM-001", "Mumbai File Server", "Server", "10.8.5.101", "Online", "Mumbai"),
]


class Command(BaseCommand):
    help = "Create the 15 Capstone 8 sample devices without changing existing records."

    def handle(self, *args, **options):
        created_count = 0
        existing_count = 0
        for device_id, name, device_type, ip, status, location in DEVICES:
            _, created = Device.objects.get_or_create(
                device_id=device_id,
                defaults={
                    "device_name": name,
                    "device_type": device_type,
                    "ip_address": ip,
                    "status": status,
                    "location": location,
                },
            )
            if created:
                created_count += 1
            else:
                existing_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: {created_count} created, {existing_count} already "
                f"existed, {Device.objects.count()} total devices."
            )
        )
