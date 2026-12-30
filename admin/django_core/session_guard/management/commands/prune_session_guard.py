from datetime import timedelta
from django.core.management.base import BaseCommand, CommandError
from django.db.models.functions import Substr
from django.utils.timezone import now
from session_guard.models import Block,Counter,Event,Visit


class Command(BaseCommand):
    help = "Dry run unless --apply. Keep unresolved alerts, blocked sessions and active bans."
    def add_arguments(self, parser):
        parser.add_argument("--days",type=int,default=90)
        parser.add_argument("--apply",action="store_true")

    def handle(self,days,apply,**options):
        if not 1<=days<=3650:
            raise CommandError("Choose 1 to 3650 days.")
        cutoff = now()-timedelta(days=days)
        for query in [Counter.objects.filter(start__lt=now()-timedelta(hours=1)),
                      Block.objects.filter(until__lt=cutoff),
                      Event.objects.filter(created__lt=cutoff).exclude(alert=True,acknowledged=""),
                      Visit.objects.filter(seen__lt=cutoff,event__isnull=True).exclude(
                          key__in=Block.objects.filter(target__startswith="sid:").annotate(
                              digest=Substr("target",5)
                          ).values("digest"))]:
            self.stdout.write(f"{query.model.__name__} {query.count()}")
            if apply:
                query.delete()
