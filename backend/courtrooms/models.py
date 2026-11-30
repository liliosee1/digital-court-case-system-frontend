from django.db import models


class Courtroom(models.Model):
    AVAILABLE = 'Available'
    OCCUPIED = 'Occupied'
    STATUS_CHOICES = [(AVAILABLE, 'Available'), (OCCUPIED, 'Occupied')]

    name = models.CharField(max_length=100)
    location = models.CharField(max_length=200)
    capacity = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=AVAILABLE)

    def __str__(self):
        return self.name
