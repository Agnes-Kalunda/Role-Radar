from django.core.management.base import BaseCommand

from apps.opportunities.services.job_sources import sync_source


class Command(BaseCommand):
    help = "Synchronize job listings from external job sources."

    def add_arguments(self, parser):
        parser.add_argument(
            "--source",
            choices=["remoteok", "arbeitnow", "all"],
            default="all",
            help="Choose which job source to synchronize.",
        )

    def handle(self, *args, **options):

        selected_source = options["source"]

        sources = (
            ["remoteok", "arbeitnow"]
            if selected_source == "all"
            else [selected_source]
        )

        for source in sources:
            self.stdout.write(
                self.style.NOTICE(f"Fetching jobs from {source}...")
            )

            try:
                result = sync_source(source)

                self.stdout.write(
                    self.style.SUCCESS(
                        f"{source}: "
                        f"{result['received']} received, "
                        f"{result['created']} created, "
                        f"{result['updated']} updated, "
                        f"{result['skipped']} skipped."
                    )
                )

            except Exception as error:
                self.stderr.write(
                    self.style.ERROR(
                        f"{source} synchronization failed: {error}"
                    )
                )
