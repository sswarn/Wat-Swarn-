from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from rolesys.models import UserRole


class Command(BaseCommand):
    help = "Assign a role (COUNCIL or CONTRACTOR) to an existing user."

    def add_arguments(self, parser):
        parser.add_argument("username", type=str, help="Existing user's username")
        parser.add_argument("role", type=str, choices=[UserRole.Role.COUNCIL, UserRole.Role.CONTRACTOR])

    def handle(self, *args, **options):
        username = options["username"]
        role = options["role"]

        User = get_user_model()
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            raise CommandError(f'User "{username}" does not exist.')

        obj, created = UserRole.objects.update_or_create(user=user, defaults={"role": role})
        if created:
            self.stdout.write(self.style.SUCCESS(f"Created role {role} for {username}."))
        else:
            self.stdout.write(self.style.SUCCESS(f"Updated role to {role} for {username}."))
