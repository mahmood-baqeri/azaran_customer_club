# Path: applications/role/models.py

from django.db import models

from applications.core.keyValue import Applications



#######################################
#  Actions
#######################################m     مثل (اضافه کردن مدیر ، دیدن مدیر و ...)
class Actions(models.Model):
    model = models.CharField(max_length=50, choices=Applications(), verbose_name="ماژول")
    title = models.CharField(max_length=255, verbose_name="عنوان")
    action = models.CharField(max_length=255, verbose_name="فعالیت")

    def __str__(self):
        return self.title
    
    class Meta:
        db_table = 'role_actions'


#######################################
#  Role
#######################################
class Role(models.Model):
    title = models.CharField(max_length=255, unique=True, verbose_name="عنوان")
    action_ids = models.JSONField()

    def __str__(self):
        return self.title

    class Meta:
        db_table ='role_role'
        verbose_name_plural = "نقش ها"
        verbose_name = "نقش"
