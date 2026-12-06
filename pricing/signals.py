"""BR4: keep Figure.typical_price current. Signals (not view code) so admin edits and the
admin's bulk delete are covered too."""

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from catalog.models import Figure

from .models import PriceReport
from .services import recalculate_typical_price


@receiver(post_save, sender=PriceReport)
def report_saved(sender, instance, raw=False, **kwargs):
    if raw:  # loaddata: the fixture already has the stored values
        return
    recalculate_typical_price(instance.figure)
    old_figure_id = getattr(instance, "_loaded_figure_id", None)
    if old_figure_id is not None and old_figure_id != instance.figure_id:
        recalculate_typical_price(Figure.objects.get(pk=old_figure_id))
    instance._loaded_figure_id = instance.figure_id


@receiver(post_delete, sender=PriceReport)
def report_deleted(sender, instance, **kwargs):
    recalculate_typical_price(Figure.objects.get(pk=instance.figure_id))
