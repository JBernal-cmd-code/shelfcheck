from django.core.management.base import BaseCommand, CommandError

from pricing import services


class Command(BaseCommand):
    help = "Fetch the live JPY → USD rate from Frankfurter now and save it, even if one is fresh."

    def handle(self, *args, **options):
        try:
            saved = services.refresh_rate()
        except services.FETCH_ERRORS as error:
            raise CommandError(
                f"Couldn't fetch the rate ({error}). The last saved rate is still used; an admin "
                "can add a manual rate in the Django admin."
            ) from error
        self.stdout.write(
            self.style.SUCCESS(
                f"Saved 1 ¥ = ${saved.rate_display} as of {saved.rate_date.isoformat()}."
            )
        )
