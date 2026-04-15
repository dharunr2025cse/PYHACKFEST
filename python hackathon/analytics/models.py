from djongo import models

class PollutionWeatherRecord(models.Model):
    # City and Date
    City = models.CharField(max_length=100)
    Date = models.DateField()
    
    # Air Quality Parameters
    PM2_5 = models.FloatField(db_column='PM2.5', null=True)
    PM10 = models.FloatField(db_column='PM10', null=True)
    NO = models.FloatField(null=True)
    NO2 = models.FloatField(null=True)
    NOx = models.FloatField(null=True)
    NH3 = models.FloatField(null=True)
    CO = models.FloatField(null=True)
    SO2 = models.FloatField(null=True)
    O3 = models.FloatField(null=True)
    Benzene = models.FloatField(null=True)
    Toluene = models.FloatField(null=True)
    Xylene = models.FloatField(null=True)
    AQI = models.FloatField(null=True)
    AQI_Bucket = models.CharField(max_length=100, null=True)
    
    # Weather Parameters
    temperature_celsius = models.FloatField(null=True)
    humidity = models.FloatField(null=True)
    wind_kph = models.FloatField(null=True)
    
    # Processed Features
    Month = models.IntegerField(null=True)
    Year = models.IntegerField(null=True)
    Season = models.CharField(max_length=20, null=True)

    class Meta:
        db_table = 'pollution_weather_records'
        managed = False  # The collection is managed by our seeding script

    def __str__(self):
        return f"{self.City} - {self.Date}"
