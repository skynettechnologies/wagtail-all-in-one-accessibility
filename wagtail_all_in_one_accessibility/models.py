# models.py
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from wagtail.contrib.settings.models import BaseGenericSetting

AIOA_SELECT_CHOICES = [
    ('top_left', 'Top Left'),
    ('top_center', 'Top Center'),
    ('top_right', 'Top Right'),
    ('middle_left', 'Middle Left'),
    ('middle_right', 'Middle Right'),
    ('bottom_left', 'Bottom Left'),
    ('bottom_center', 'Bottom Center'),
    ('bottom_right', 'Bottom Right'),
]

AIOA_SIZE_CHOICES = [
    ('regular', 'Regular Size'),
    ('oversize', 'Oversize'),
]


to_the_right_choice = [('to_the_left','To the left'),
      ('to_the_right','To the right'),
    ]

to_the_bottom_choice = [('to_the_bottom','To the bottom'),
      ('to_the_top','To the top'),
    ]

AIOA_ICON_SIZE_CHOICES = [
    ('aioa-big-icon', ''),
    ('aioa-medium-icon', ''),
    ('aioa-default-icon', ''),
    ('aioa-small-icon', ''),
    ('aioa-extra-small-icon', ''),
]

ICON_CHOICES = [
    (f'aioa-icon-type-{i}', f'https://www.skynettechnologies.com/sites/default/files/aioa-icon-type-{i}.svg')
    for i in range(1, 30)
]

class AllInOneAccessibility(BaseGenericSetting):
    """
    Legacy settings row.

    The widget settings now live at Skynet and are read and saved from the
    "All in One Accessibility" settings page (views.py), so nothing edits this
    model any more. It is only kept so existing installs and their migrations
    keep working.
    """

    domain_url = models.URLField(
        blank=True,
        editable=True,
        verbose_name="Domain URL (auto-filled)",
        help_text="Auto-filled from browser when saving settings."
    )

    aioa_color_code = models.CharField(
        max_length=50,
        blank=True,
        default='',
        verbose_name='Hex Color Code',
        help_text='You can customize the ADA Widget color. For example: #FF5733'
    )

    enable_widget_icon_position = models.BooleanField(
        default=False,
        verbose_name="Enable Precise accessibility widget icon position"
    )
    
    to_the_right_px = models.PositiveSmallIntegerField(
        default=20,
        validators=[MinValueValidator(0), MaxValueValidator(500)],
        verbose_name="Right offset (PX)",
    )

    to_the_right = models.CharField(
        max_length=50,
        default='to_the_left',choices=to_the_right_choice,
        verbose_name="To the left"
    )

    to_the_bottom_px = models.PositiveSmallIntegerField(
        default=20,
        validators=[MinValueValidator(0), MaxValueValidator(500)],
        verbose_name="Bottom offset (PX)",
        
    )

    to_the_bottom = models.CharField(
        max_length=50,
        default='to_the_bottom',choices=to_the_bottom_choice,
        verbose_name="To the bottom"
    )
    
    aioa_place = models.CharField(
        max_length=100,
        choices=AIOA_SELECT_CHOICES,
        default='bottom_right',
        verbose_name='Where would you like to place the accessibility icon on your site'
    )
    
    aioa_size = models.CharField(
        max_length=20,
        choices=AIOA_SIZE_CHOICES,
        default='oversize',
        verbose_name='Select Widget Size'
    )

    aioa_icon_type = models.CharField(
        max_length=50,
        choices=ICON_CHOICES,
        default='aioa-icon-type-1',
        verbose_name='Select icon type'
    )

    enable_icon_custom_size = models.BooleanField(
        default=False,
        verbose_name="Enable Icon Custom Size"
    )

    aioa_size_value = models.PositiveSmallIntegerField(
        default=50,
        validators=[MinValueValidator(24), MaxValueValidator(150)],
        verbose_name="Select exact icon size (PX)",
        help_text="24 - 150px are permitted values"
    )

    
    aioa_icon_size = models.CharField(
        max_length=50,
        choices=AIOA_ICON_SIZE_CHOICES,
        default='aioa-default-icon',
        verbose_name='Select icon size for Desktop',
        help_text='This size preview will change according to the selected icon type.'
    )
  
    
    def __str__(self):
        return "All in One Accessibility"
    
    class Meta:
        verbose_name = "All in One Accessibility"
        verbose_name_plural = "All in One Accessibility"


class AioaDomainRegistration(models.Model):
    """
    One row per domain registered with Skynet's add-user-domain API.
    Registration happens only when an admin opens the settings page (see
    views.py and registration.py); this table records the outcome and the
    EU / non-EU flag that context_processors.admin_AIOA uses to pick the
    widget script.
    """
    domain = models.CharField(max_length=255, unique=True)
    registered = models.BooleanField(default=False)
    attempts = models.PositiveSmallIntegerField(default=0)
    no_required_eu = models.PositiveSmallIntegerField(default=1)
    last_status_code = models.PositiveSmallIntegerField(null=True, blank=True)
    last_attempt_at = models.DateTimeField(null=True, blank=True)
    registered_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.domain

    class Meta:
        verbose_name = "AIOA domain registration"
        verbose_name_plural = "AIOA domain registrations"
